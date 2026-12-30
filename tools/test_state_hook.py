"""Acceptance tests for state_hook.py. No model calls: python3 tools/test_state_hook.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOOK = Path(__file__).resolve().parent / "state_hook.py"


def stamp(offset=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=offset)).isoformat().replace("+00:00", "Z")


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.top = Path(self.tmp.name).resolve()
        self.proj = self.top / "my project"
        self.proj.mkdir()
        self.git("init", "-q")
        self.transcript = self.top / "t.jsonl"
        self.transcript.write_text("")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.proj,
                       check=True, capture_output=True)

    def run_hook(self, event, host="local_aaaaaaaa-1", entry="claude-desktop", cwd=None, raw=None, **data):
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        env.update(CLAUDE_CONFIG_DIR=str(self.top / "config"), CLAUDE_CODE_ENTRYPOINT=entry)
        if host:
            env["CLAUDE_CODE_HOST_SESSION_ID"] = host
        payload = {"session_id": "s1", "cwd": str(cwd or self.proj), "hook_event_name": event,
                   "transcript_path": str(self.transcript), **data}
        p = subprocess.run([sys.executable, str(HOOK)], input=raw if raw is not None else json.dumps(payload),
                           env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else {}

    def start(self, source="startup", **kw):
        out = self.run_hook("SessionStart", source=source, **kw)
        return out.get("hookSpecificOutput", {}).get("additionalContext", "")

    def stop(self, **kw):
        kw.setdefault("stop_hook_active", False)
        return self.run_hook("Stop", **kw)

    def state(self, name, text="# Goal\nMARKER-7\n", root=None):
        f = (root or self.proj) / ".claude-state" / f"{name}.md"
        f.parent.mkdir(exist_ok=True)
        f.write_text(text)
        return f

    def log(self, *entries):
        with self.transcript.open("a") as f:
            for e in entries:
                f.write(json.dumps(e) + "\n")

    def tool(self, name, offset=0, **inp):
        return {"type": "assistant", "timestamp": stamp(offset),
                "message": {"id": "m", "content": [{"type": "tool_use", "id": "x", "name": name, "input": inp}]}}

    def prompt(self, text="hi", offset=0, **kw):
        return {"type": "user", "timestamp": stamp(offset), "message": {"role": "user", "content": text}, **kw}

    # Loading
    def test_named_session_loads_its_file_after_clear(self):
        self.state("agent-orch")
        self.assertIn("MARKER-7", self.start("clear", session_title="Agent Orch", session_id="new"))

    def test_unnamed_desktop_session_finds_its_file_after_clear(self):
        ctx = self.start()
        path = Path(ctx.split("`")[1])
        path.parent.mkdir(exist_ok=True)
        path.write_text("MARKER-7")
        self.assertIn("MARKER-7", self.start("clear", session_id="new"))

    def test_unnamed_terminal_session_finds_its_file_after_clear(self):
        path = Path(self.start(host=None, entry="cli").split("`")[1])
        path.parent.mkdir(exist_ok=True)
        path.write_text("MARKER-7")
        self.assertIn("MARKER-7", self.start("clear", host=None, entry="cli", session_id="new"))

    def test_unnamed_sessions_do_not_share_a_file(self):
        self.assertNotEqual(self.start().split("`")[1],
                            self.start(host="local_bbbbbbbb-2", session_id="s2").split("`")[1])

    def test_same_title_in_two_desktop_sessions_does_not_share_a_file(self):
        a = self.start(session_title="Quoting").split("`")[1]
        b = self.start(session_title="Quoting", host="local_bbbbbbbb-2", session_id="s2").split("`")[1]
        self.assertNotEqual(a, b)

    def test_rename_keeps_the_same_file(self):
        self.assertEqual(self.start(session_title="Old").split("`")[1],
                         self.start("clear", session_title="New").split("`")[1])

    def test_worktree_uses_the_main_checkout(self):
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        self.git("worktree", "add", "-q", str(self.top / "wt"), "-b", "b")
        self.state("orch")
        self.assertIn("MARKER-7", self.start(session_title="orch", cwd=self.top / "wt"))

    def test_worktree_session_writes_inside_and_the_file_survives_removal(self):
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        wt = self.top / "wt"
        self.git("worktree", "add", "-q", str(wt), "-b", "b")
        path = Path(self.start(session_title="orch", cwd=wt).split("`")[1])
        self.assertTrue(path.is_relative_to(wt))
        path.parent.mkdir(exist_ok=True)
        path.write_text("MARKER-7")
        self.assertEqual(self.stop(cwd=wt), {})
        self.git("worktree", "remove", "--force", str(wt))
        self.assertEqual((self.proj / ".claude-state" / "orch.md").read_text(), "MARKER-7")

    def test_subfolder_uses_the_project_root(self):
        (self.proj / "sub").mkdir()
        self.state("orch")
        self.assertIn("MARKER-7", self.start(session_title="orch", cwd=self.proj / "sub"))

    def test_folder_without_git_works(self):
        d = self.top / "plain"
        d.mkdir()
        self.state("orch", root=d)
        self.assertIn("MARKER-7", self.start(session_title="orch", cwd=d))

    def test_resume_gives_the_path_but_not_the_contents(self):
        f = self.state("orch")
        ctx = self.start("resume", session_title="orch")
        self.assertIn(str(f), ctx)
        self.assertNotIn("MARKER-7", ctx)

    def test_long_file_stays_under_the_output_cap(self):
        self.state("orch", "x" * 50000)
        ctx = self.start("clear", session_title="orch")
        self.assertLess(len(ctx), 10000)
        self.assertIn("cut", ctx)

    def test_session_already_open_at_install_uses_its_saved_title(self):
        self.log({"type": "custom-title", "customTitle": "Agent Orch"})
        self.stop()
        self.assertIn("agent-orch.md", self.start("clear", session_id="new"))

    # End of turn: only copies, never asks
    def test_end_of_turn_never_asks_for_anything(self):
        self.start(session_title="orch")
        self.log(*[self.tool("Edit", file_path="a")] * 20, *[self.prompt()] * 20)
        self.assertEqual(self.stop(), {})

    # Staying out of the way
    def test_silent_in_scripts_and_subagents(self):
        self.state("orch")
        self.assertEqual(self.start(session_title="orch", entry="sdk-cli"), "")
        self.assertEqual(self.start(session_title="orch", agent_id="a1"), "")

    def test_off_file_disables_it(self):
        self.state("orch")
        (self.proj / ".claude-state" / "OFF").write_text("")
        self.assertEqual(self.start(session_title="orch"), "")

    def test_bad_input_never_breaks_a_session(self):
        self.assertEqual(self.run_hook("Stop", raw="not json"), {})
        self.transcript.write_text("{broken\n[]\n")
        self.assertEqual(self.stop(), {})
        self.transcript.unlink()
        self.assertEqual(self.stop(), {})


class Register(unittest.TestCase):
    def run_it(self, settings):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "settings.json"
            if settings is not None:
                f.write_text(json.dumps(settings))
            out = []
            for _ in range(2):
                subprocess.run([sys.executable, str(HOOK.parent / "register_hook.py"), d], check=True, capture_output=True)
                out.append(json.loads(f.read_text()))
            self.assertEqual(out[0], out[1])
            return out[0]

    def test_new_file(self):
        s = self.run_it(None)
        self.assertEqual(s["env"]["CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS"], "100000")
        self.assertEqual({k: len(v) for k, v in s["hooks"].items()}, {"SessionStart": 1, "Stop": 1})

    def test_existing_settings_hooks_and_threshold_are_kept(self):
        mine = {"hooks": [{"type": "command", "command": "echo mine"}]}
        s = self.run_it({"theme": "auto", "env": {"A": "1", "CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS": "150000"},
                         "hooks": {"Stop": [mine]}})
        self.assertEqual((s["theme"], s["env"]), ("auto", {"A": "1", "CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS": "150000"}))
        self.assertEqual(s["hooks"]["Stop"][0], mine)
        self.assertEqual(len(s["hooks"]["Stop"]), 2)


if __name__ == "__main__":
    unittest.main()
