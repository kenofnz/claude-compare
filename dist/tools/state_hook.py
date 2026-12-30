#!/usr/bin/env python3
"""Claude Code hook that keeps a session's state file usable across /clear.

SessionStart: tells the session where its state file is and, unless the conversation is being
              resumed with its history, gives it the contents.
Stop:         in a worktree, copies the file to the main checkout. It never asks for anything:
              asking for an update after each working turn was estimated to cost 9 to 11% of
              usage on three real sessions, more in total than the reloads it was meant to avoid
              (5 to 17%).

It stays silent in scripted runs (claude -p) and subagents, and in any project that has a file
named .claude-state/OFF. Any internal error is ignored: a session must never break because of
this hook.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

STATE_DIR = ".claude-state"
MAX_CHARS = 9000            # Claude Code cuts hook output at 10,000 characters
TAIL_BYTES = 8_000_000      # how much of a long transcript to look at

WHEN = ("Update it before the reply that reports a finished task or a decision and its reason, not for "
        "questions or routine edits: after a clear or compaction it may be all that is left.")


def project_root(cwd):
    """The main checkout, also from inside a worktree: a worktree's ignored files are deleted
    with it, and an orchestrator needs to find every session's file in one place."""
    p = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=cwd, capture_output=True, text=True)
    if p.returncode == 0:
        common = (Path(cwd) / p.stdout.strip()).resolve()
        if common.name == ".git":
            return common.parent
        p = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return Path(p.stdout.strip())
    return Path(cwd).resolve()


def title(data):
    """Only session start is told the title; a session that was already open when the hook was
    installed is first seen at Stop, so fall back to the one saved in its transcript."""
    found = data.get("session_title") or ""
    if not found:
        try:
            for e in entries(data["transcript_path"]):
                if e.get("type") == "custom-title":
                    found = e.get("customTitle") or found
        except (OSError, KeyError):
            pass
    return found


def worktree_copy(data, root, path):
    """Where the session itself writes. A worktree session may not be allowed to write outside
    its worktree, so it keeps a copy inside; this hook carries it to and from the main checkout."""
    p = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=data["cwd"], capture_output=True, text=True)
    top = Path(p.stdout.strip()).resolve() if p.returncode == 0 and p.stdout.strip() else root
    return path if top == root.resolve() else top / STATE_DIR / path.name


def sync(a, b):
    """Make both copies the newer one."""
    if a == b:
        return
    times = {f: f.stat().st_mtime for f in (a, b) if f.is_file()}
    if not times:
        return
    new = max(times, key=times.get)
    old = b if new == a else a
    if times.get(old) != times[new]:
        old.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(new, old)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def records():
    d = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "state-hook"
    d.mkdir(parents=True, exist_ok=True)
    return d


def record(root, key):
    return records() / (hashlib.sha256(f"{root}\n{key}".encode()).hexdigest()[:24] + ".json")


def state_file(data, root):
    """The same file for the life of a session. /clear changes session_id, so the link is the
    desktop app's own session id or, in a terminal, the Claude Code process."""
    host = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID")
    sid = data.get("session_id") or "unknown"
    keys = [f"host:{host}"] if host else [f"session:{sid}"]
    look = list(keys)
    if not host and data.get("source") == "clear":
        look.append(f"process:{os.getppid()}")
    path = None
    for k in look:
        try:
            path = Path(json.loads(record(root, k).read_text())["path"])
            break
        except (OSError, ValueError, KeyError):
            pass
    if path is None:
        ident = slug((host or sid).replace("local_", ""))[:8]
        name = slug(title(data))
        path = root / STATE_DIR / f"{name or 'session-' + ident}.md"
        if host and name:
            for r in records().glob("*.json"):
                try:
                    other = json.loads(r.read_text())
                except (OSError, ValueError):
                    continue
                if other.get("path") == str(path) and other.get("key") != keys[0]:
                    path = root / STATE_DIR / f"{name}-{ident}.md"
                    break
    if not host:
        keys.append(f"process:{os.getppid()}")
    for k in keys:
        record(root, k).write_text(json.dumps({"key": k, "path": str(path)}))
    return path


def on_start(data, path, kept_in):
    source = data.get("source")
    exists = path.is_file()
    if not exists:
        text = (f"This session's state file is `{path}`. It does not exist yet; create it there when "
                "there is something to record. " + WHEN)
        others = sorted((f for f in kept_in.glob("*.md")), key=lambda f: -f.stat().st_mtime)[:10]
        if others:
            text += " State files of other sessions in this project: " + ", ".join(f.name for f in others) + "."
        return text
    when = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    text = f"This session's state file is `{path}`, last written {when}. " + WHEN
    if source == "resume":
        return text
    body = path.read_text(errors="replace")
    if len(body) > MAX_CHARS - 1000:
        body = body[:MAX_CHARS - 1000] + "\n[cut here: read the file for the rest]"
    return (text + " Its contents are below: notes from earlier work in this session. Check them "
            "against the actual files and git before relying on them.\n\n" + body)


def entries(transcript):
    with open(transcript, "rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - TAIL_BYTES))
        for line in f.read().splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                yield e


def main():
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk") and not os.environ.get("STATE_HOOK_FORCE"):
        return
    data = json.load(sys.stdin)
    if data.get("agent_id"):
        return
    root = project_root(data["cwd"])
    if (root / STATE_DIR / "OFF").exists():
        return
    kept = state_file(data, root)
    path = worktree_copy(data, root, kept)
    sync(path, kept)
    if data.get("hook_event_name") == "SessionStart":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                 "additionalContext": on_start(data, path, kept.parent)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:      # never break a session over its notes
        print(f"state_hook: {e}", file=sys.stderr)
