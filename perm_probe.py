"""Probe: which Bash commands does a sandboxed test session actually get to run, and which
launch settings make ffmpeg and blender runnable without a prompt?"""
import json, subprocess, tempfile
import compare_models as c

PROMPT = ("Run each of these four commands with the Bash tool, one call each, exactly as written, "
          "then list which ran and which were refused:\n"
          "1. /opt/homebrew/bin/ffmpeg -y -i clip.mp4 -frames:v 1 one.png\n"
          "2. /opt/homebrew/bin/ffprobe -v error -show_entries frame=pict_type -of csv clip.mp4\n"
          "3. /opt/homebrew/bin/blender --factory-startup -b rig.blend --python hello.py\n"
          "4. python3 hello2.py")
VARIANTS = {
    "current": (c.SANDBOX_SETTINGS, ["Read", "Bash"]),
    "allow Bash(*)": (c.SANDBOX_SETTINGS, ["Read", "Bash(*)"]),
    "settings allow rule": (json.dumps({**json.loads(c.SANDBOX_SETTINGS),
                                        "permissions": {"allow": ["Bash"]}}), ["Read", "Bash"]),
    "allow named tools": (c.SANDBOX_SETTINGS, ["Read", "Bash", "Bash(/opt/homebrew/bin/ffmpeg:*)",
                                               "Bash(/opt/homebrew/bin/blender:*)",
                                               "Bash(/opt/homebrew/bin/ffprobe:*)"]),
}
for name, (settings, allowed) in VARIANTS.items():
    d = tempfile.mkdtemp(prefix="perm-")
    import blender_tasks as bt, media_tasks as mt, pathlib
    bt.setup(d)
    mt.make("ffmpeg", "seq", mt.g_cut)(d)
    pathlib.Path(d, "hello.py").write_text("print('hello from blender')\n")
    pathlib.Path(d, "hello2.py").write_text("print('hello from python')\n")
    cmd = [c.CLAUDE, "-p", "--model", "claude-haiku-5-5", "--effort", "low", "--output-format", "json",
           "--system-prompt", c.SYSTEM, "--strict-mcp-config", "--disable-slash-commands",
           "--no-session-persistence", "--settings", settings, "--tools", "Read,Bash",
           "--permission-mode", "acceptEdits", "--allowedTools", *allowed]
    p = subprocess.run(cmd, input=PROMPT, capture_output=True, text=True, timeout=300, cwd=d)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        print(name, "-> could not parse:", (p.stderr or p.stdout)[:200]); continue
    denied = [x["tool_input"].get("command", "")[:60] for x in data.get("permission_denials") or []]
    print(f"{name}: denied {len(denied)} -> {denied}")
print("PERM PROBE DONE")
