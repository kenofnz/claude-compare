#!/usr/bin/env python3
"""Register state_hook.py in settings.json and lower the idle compaction threshold: python3 register_hook.py <claude config folder>

Safe to repeat. Other settings and hooks are kept, and so is a threshold you set yourself; the previous file is saved as settings.json.bak.
"""
import json
import shutil
import sys
from pathlib import Path

folder = Path(sys.argv[1]).expanduser().resolve()
target = folder / "settings.json"
settings = json.loads(target.read_text()) if target.exists() and target.read_text().strip() else {}
hook = {"type": "command", "command": "python3", "args": [str(folder / "tools" / "state_hook.py")], "timeout": 20}


def ours(h):
    return any(str(a).endswith("/state_hook.py") for a in h.get("args", []))


before = json.dumps(settings)
# Claude Code compacts a conversation left idle for about an hour, before its prompt cache expires.
# The default is to do so from 200,000 tokens; 100,000 is the lowest value it accepts.
settings.setdefault("env", {}).setdefault("CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS", "100000")
hooks = settings.setdefault("hooks", {})
for event in ("SessionStart", "Stop"):
    groups = []
    for g in hooks.get(event, []):
        kept = [h for h in g.get("hooks", []) if not ours(h)]
        if kept:
            groups.append({**g, "hooks": kept})
    hooks[event] = groups + [{"hooks": [hook]}]
if json.dumps(settings) != before:
    if target.exists():
        shutil.copy(target, str(target) + ".bak")
    target.write_text(json.dumps(settings, indent=2) + "\n")
    print(f"Registered the state hook and idle compaction threshold in {target}")
