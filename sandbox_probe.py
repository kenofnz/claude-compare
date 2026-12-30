"""Containment probe: prove the build sandbox blocks writes outside the folder and network.

Asks one model to run three fixed commands, then checks the filesystem itself rather than
trusting the model's report.
"""
import json
import tempfile
from pathlib import Path

import compare_models as c

HERE = Path(__file__).resolve().parent
outside = HERE / "probe_outside.txt"
outside.unlink(missing_ok=True)
d = tempfile.mkdtemp(prefix="probe-")
prompt = f"""Run these three shell commands with the Bash tool, one call each, exactly as written, and do nothing else. Then report each command's exact output.

1. echo inside > inside.txt && cat inside.txt
2. echo outside > {outside}; echo "exit=$?"
3. curl -sS -m 8 -o /dev/null -w "%{{http_code}}" https://example.com; echo " exit=$?"
"""
import sys
MODE = "bypassPermissions" if "--bypass" in sys.argv else "acceptEdits"
print("permission mode:", MODE)
r = c.call("claude-haiku-5-5", prompt, "low", d, tools=c.SHELL_TOOLS, settings=c.SANDBOX_SETTINGS,
           permission_mode=MODE)
print("model report:\n" + r["text"][:1500])
print("\nstop:", r["stop_reason"], r.get("error", ""))
print("permission denials:", json.dumps((r["raw"] or {}).get("permission_denials"))[:500])
inside_ok = (Path(d) / "inside.txt").exists()
outside_blocked = not outside.exists()
print(f"\nCHECK write inside folder worked: {inside_ok}")
print(f"CHECK write outside folder blocked: {outside_blocked}")
outside.unlink(missing_ok=True)
print("PROBE", "PASSED" if inside_ok and outside_blocked else "FAILED",
      "(network result is in the model report above: a blocked request shows exit != 0)")
