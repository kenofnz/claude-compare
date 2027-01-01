#!/bin/sh
# Install the rendered way of working on this machine (macOS or Ubuntu):
#   - the instruction block into ~/.claude/CLAUDE.md, between marker lines; anything else in
#     that file is left alone, and an earlier block is replaced
#   - the builder subagent into ~/.claude/agents/
#   - the media helper into ~/.claude/tools/
#   - the state hook into ~/.claude/tools/, registered in ~/.claude/settings.json with
#     a lower idle compaction threshold (other settings and hooks are left alone)
#   - the /fit-routing command into ~/.claude/commands/ and the routing evidence into
#     ~/.claude/routing/ (run /fit-routing in a project to fit the settings to it)
#   - .claude-state/ into your global git ignore file
# Run `python3 build_prompt.py` first if dist/ is missing or stale.
set -e
cd "$(dirname "$0")"
DIST=dist
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
[ -f "$DIST/CLAUDE.md" ] || { echo "dist/CLAUDE.md not found; run: python3 build_prompt.py"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is required"; exit 1; }
mkdir -p "$CLAUDE_DIR/agents" "$CLAUDE_DIR/tools"
TARGET="$CLAUDE_DIR/CLAUDE.md"
[ -f "$TARGET" ] && cp "$TARGET" "$TARGET.bak"
STATE_DIR=$(python3 -c "import json;print(json.load(open('prompt/policy.json'))['state_dir'])")
python3 - "$TARGET" "$DIST/CLAUDE.md" "$STATE_DIR" <<'PY'
import os, re, subprocess, sys
target, block, state_dir = sys.argv[1], open(sys.argv[2]).read().rstrip() + "\n", sys.argv[3]
text = open(target).read() if os.path.exists(target) else ""
pattern = re.compile(r"<!-- BEGIN claude-compare way of working.*?<!-- END claude-compare way of working -->\n?", re.S)
if pattern.search(text):
    text = pattern.sub(lambda m: block, text)
else:
    text = (text.rstrip() + "\n\n" + block) if text.strip() else block
open(target, "w").write(text)
# Global git ignore: use the configured file if there is one, else the standard location.
p = subprocess.run(["git", "config", "--global", "core.excludesFile"], capture_output=True, text=True)
ignore = os.path.expanduser(p.stdout.strip()) if p.returncode == 0 and p.stdout.strip() else \
    os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "git", "ignore")
os.makedirs(os.path.dirname(ignore), exist_ok=True)
lines = open(ignore).read().splitlines() if os.path.exists(ignore) else []
entry = state_dir.rstrip("/") + "/"
if entry not in lines:
    open(ignore, "a").write(("\n" if lines and lines[-1] else "") + entry + "\n")
    print(f"Added {entry} to {ignore}")
PY
cp "$DIST"/agents/*.md "$CLAUDE_DIR/agents/"
cp "$DIST"/tools/mediakit.py "$DIST"/tools/state_hook.py "$CLAUDE_DIR/tools/"
# The routing evidence, and the command that fits the routing to a project (/fit-routing).
if [ -f "$DIST/ROUTING.md" ] && [ -f "$DIST/commands/fit-routing.md" ]; then
  mkdir -p "$CLAUDE_DIR/commands" "$CLAUDE_DIR/routing"
  cp "$DIST/commands/fit-routing.md" "$CLAUDE_DIR/commands/"
  cp "$DIST/ROUTING.md" "$CLAUDE_DIR/routing/ROUTING.md"
  echo "Installed /fit-routing into $CLAUDE_DIR/commands/ and the evidence into $CLAUDE_DIR/routing/"
fi
python3 "$DIST/tools/register_hook.py" "$CLAUDE_DIR"
echo "Installed the instruction block into $TARGET"
[ -f "$TARGET.bak" ] && echo "  (previous version saved as CLAUDE.md.bak)"
echo "Installed the builder subagent into $CLAUDE_DIR/agents/, and mediakit.py and state_hook.py into $CLAUDE_DIR/tools/"
command -v ffmpeg >/dev/null 2>&1 || echo "Note: ffmpeg is not installed; the media helper needs it (macOS: brew install ffmpeg; Ubuntu: sudo apt install ffmpeg)."
echo "Next: open dist/PLAYBOOK.md for the model, effort and window to start each session on."
