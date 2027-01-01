"""Connected 3D session test: engineering, 3D and media work in ONE continuing session.

  python3 mixed_test.py [--runs 2] [--workers 8]

A rig is posed and animated in Blender over five stages (pose, change request, hold, extra
key, final change and render). Each stage is a new message to the same throwaway session,
which must also check its own work. Three ways of checking are compared:
  look      render the frames and open the images in the session
  delegate  render the frames and hand the images to a subagent that reports back in text
  measure   read the bone directions from the scene with a script; no images
crossed with the auto-compact window (100k or 400k) and the session's model.

A hidden checker reads the bone directions from scene.blend after every stage, so results
are exact: checks passed per stage, regressions, total cost, and cost by model.
"""
import argparse
import json
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import blender_tasks as bt
import compare_models as c
from ctx_test import compactions, own_cost

HERE = Path(__file__).resolve().parent
MODELS = [("claude-haiku-5-5", "low"), ("claude-opus-5-5", "low")]
WINDOWS = [100000, 400000]
MODES = ["look", "delegate", "measure"]

INTRO = """You are working in a small Blender project in the current directory. Read README.md and rig_setup.py first. The work arrives in stages over this conversation; each stage builds on the last, and everything from earlier stages must keep working.

Rules for commands: run one simple command per Bash call (no pipes, redirection, `&&`, `;` or loops), and write every file inside the current directory using relative paths. Blender is at {blender}.

How to check your work in this session: {check}

Finish each stage with a one-line summary.
"""
CHECK = {
    "look": "after each change, render the frames that matter with render_view.py at 1920 pixels wide and open the images to confirm the pose by eye before you finish the stage.",
    "delegate": "after each change, render the frames that matter with render_view.py at 1920 pixels wide, then give the image paths and a description of the expected pose to the `render-checker` subagent and act on its report. Do not open images yourself.",
    "measure": "after each change, confirm the result by reading the bone directions from scene.blend with a small script at the frames that matter, and compare them with the specification. Do not render or open images to check; the only render needed is the one a stage asks for.",
}
AGENTS = {"render-checker": {
    "description": "Checks renders of the rig against an expected pose. Give it the image paths and the expected pose.",
    "prompt": "You check renders of a rig against an expected pose. Bone colours: arm.L red, arm.R blue, leg.L green, leg.R yellow, spine and head white. The camera looks from the front, so the figure's left (+X) is on the right of the image, and 'forward' (-Y) points toward the camera. Open each image you are given, compare it with the expected pose, and reply in at most five lines: MATCH or MISMATCH, then exactly what differs.",
    "model": "claude-opus-5-5", "effort": "low", "tools": ["Read"]}}


def turn(model, effort, prompt, d, sid, first, window, agents_file, timeout=1800):
    tools = "Read,Write,Edit,Glob,Grep,Bash" + (",Agent" if agents_file else "")
    cmd = [c.CLAUDE, "-p", "--model", model, "--effort", effort, "--output-format", "json",
           "--system-prompt", c.SYSTEM, "--strict-mcp-config", "--disable-slash-commands", *c.ISOLATE,
           "--settings", c.SANDBOX_SETTINGS, "--autocompact", str(window),
           *(["--agents", agents_file] if agents_file else []),
           "--tools", tools, "--permission-mode", "acceptEdits",
           *(["--session-id", sid] if first else ["--resume", sid]),
           "--allowedTools", *tools.split(",")]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout,
                           cwd=d)
        data = json.loads(p.stdout)
        if isinstance(data, list):
            data = next(x for x in reversed(data) if x.get("type") == "result")
    except subprocess.TimeoutExpired:
        return {"error": f"timeout after {timeout}s", "cost": 0.0, "seconds": timeout, "by_model": {}}
    except (json.JSONDecodeError, StopIteration):
        return {"error": (p.stderr.strip() or p.stdout.strip())[:300], "cost": 0.0,
                "seconds": round(time.monotonic() - t0, 1), "by_model": {}}
    out = {"cost": data.get("total_cost_usd") or 0.0, "seconds": round(time.monotonic() - t0, 1),
           "requests": data.get("num_turns") or 0,
           "by_model": {m: round(v.get("costUSD") or 0.0, 4)
                        for m, v in (data.get("modelUsage") or {}).items() if isinstance(v, dict)}}
    if data.get("is_error"):
        out["error"] = (data.get("result") or "")[:300]
    return out


def chain(model, effort, window, mode, run, agents_file):
    d = tempfile.mkdtemp(prefix="mixed-")
    bt.setup(d)
    sid = str(uuid.uuid4())
    rec = {"model": model, "effort": effort, "window": window, "mode": mode, "run": run,
           "session_id": sid, "dir": d, "stages": []}
    passed_before = {}
    seen = [0.0]
    for i, stage in enumerate(bt.STAGES, 1):
        prompt = stage if i > 1 else INTRO.format(blender=bt.blender(), check=CHECK[mode]) + "\n" + stage
        r = own_cost(turn(model, effort, prompt, d, sid, i == 1, window,
                          agents_file if mode == "delegate" else None), seen)
        k, n, fails = bt.check(d, i)
        r.update(stage=i, k=k, n=n, failed=fails)
        rec["stages"].append(r)
        if r.get("error"):
            break
    last = rec["stages"][-1]
    rec["final_k"], rec["final_n"] = last["k"], last["n"]
    rec["stages_done"] = len(rec["stages"])
    rec["cost"] = sum(s["cost"] for s in rec["stages"])
    rec["seconds"] = sum(s["seconds"] for s in rec["stages"])
    by = {}      # per-model figures are running totals too, so take the largest seen
    for s in rec["stages"]:
        for m, v in s["by_model"].items():
            by[m] = max(by.get(m, 0), v)
    rec["cost_by_model"] = by
    rec["compactions"] = compactions(sid)
    rec["images_left"] = len([p for p in Path(d).glob("*.png")])
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-mixed")
    outdir.mkdir(parents=True)
    agents_file = str(outdir / "agents.json")
    Path(agents_file).write_text(json.dumps(AGENTS, indent=2))
    jobs = [(m, e, w, mode, i, agents_file) for m, e in MODELS for w in WINDOWS
            for mode in MODES for i in range(a.runs)]
    print(f"{len(jobs)} sessions of {len(bt.STAGES)} stages, {a.workers} at a time", flush=True)
    done = []
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(chain, *j) for j in jobs]):
            r = f.result()
            done.append(r)
            trail = " ".join(f"{s['k']}/{s['n']}" for s in r["stages"])
            print(f"  [{len(done)}/{len(jobs)}] {r['model'].replace('claude-', '')} "
                  f"window={r['window'] // 1000}k {r['mode']:8s}: ${r['cost']:.2f} "
                  f"{r['seconds'] / 60:.0f}min checks {trail} compactions={r['compactions']} "
                  f"by model {r['cost_by_model']}", flush=True)
            (outdir / "mixed.json").write_text(json.dumps(done, indent=2))
    print(f"\nSaved {outdir / 'mixed.json'}")
    print("MIXED TEST DONE")


if __name__ == "__main__":
    main()
