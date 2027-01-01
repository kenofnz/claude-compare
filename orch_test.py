"""Orchestrator test: one orchestrating session directing blank region sessions.

  python3 orch_test.py check                     verify the hidden checks, no model calls
  python3 orch_test.py run [--runs 3] [--workers 6] [--orch MODEL ...]

One small project with three connected regions in one shared folder:
  rigging  pose and animate a rig in Blender           -> scene.blend
  tooling  a small timecode / shot-range module        -> shotkit.py
  media    render, assemble and measure the animation  -> frames/, clip.mp4, report.json
           (needs the other two)

Variants:
  orch:<model>  an orchestrator session (no shell; reads PROJECT.md, writes briefs) directs
                three continuing region sessions that start blank. The harness carries each
                brief to its region session and the replies back, for up to ROUNDS rounds.
                Region sessions run on REGION_MODEL at low effort with a 100k window.
  single        one REGION_MODEL session is given the whole project in one message.

Every session gets the rendered instructions (dist/system-prompt.md). Hidden checks grade
each region exactly; cost is split between orchestrator and regions.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import blender_tasks as bt
import compare_models as c
from ctx_test import own_cost

HERE = Path(__file__).resolve().parent
REGIONS = ["rigging", "tooling", "media"]
REGION_MODEL = ("claude-haiku-5-5", "low")
ORCH_MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
ROUNDS = 6
WINDOW = 100000

PROJECT = """# Project: rig demo clip

Three deliverables in this folder. They are connected: the media work needs the finished
scene and the finished module.

## Region `rigging`: scene.blend

Start from `rig.blend` (read `README.md` and `rig_setup.py` for bone names, rest positions and
axes). Save the result as `scene.blend`. Frame range 1 to 24.

- Pose A at frame 1: `arm.R` points straight up (world +Z); `arm.L` points straight forward
  (world -Y, horizontal); every other bone at rest.
- Pose A holds unchanged from frame 1 through frame 8.
- Frame 16: both arms horizontal, out to the sides: `arm.L` along world +X, `arm.R` along
  world -X.
- Pose B at frame 24: `arm.R` points straight forward (world -Y); `arm.L` points straight up
  (world +Z); `head` is turned 45 degrees about the world Z axis, counter-clockwise seen from
  above, and stays upright; the spine and legs stay at rest.
- The rig moves smoothly between the keyed poses.

## Region `tooling`: shotkit.py

A standard-library Python module, `shotkit.py`, with:

- `to_timecode(frame_count, fps)` returns `"HH:MM:SS:FF"`. `to_timecode(24, 24)` is
  `"00:00:01:00"`; `to_timecode(0, 25)` is `"00:00:00:00"`. Negative counts raise ValueError.
- `from_timecode(text, fps)` returns the frame count; the inverse of `to_timecode`. Raises
  ValueError when the text is not four two-digit fields, or when FF >= fps, SS >= 60 or MM >= 60.
- `shots(cuts, total_frames)` returns a list of `[first, last]` frame ranges (1-based,
  inclusive). `cuts` are the frame numbers at which a new shot starts.
  `shots([], 10)` is `[[1, 10]]`; `shots([5, 8], 10)` is `[[1, 4], [5, 7], [8, 10]]`.
  Cuts may arrive in any order and with duplicates; a cut at frame 1 changes nothing.
  A cut below 1 or above `total_frames` raises ValueError.
- `held(repeats)` groups frame numbers into `[first, last]` runs of consecutive numbers.
  `held([2, 3, 4, 9, 11, 12])` is `[[2, 4], [9, 9], [11, 12]]`; `held([])` is `[]`.
  Input may arrive in any order and with duplicates.
- Command line: `python3 shotkit.py timecode 24 --fps 24` prints `00:00:01:00`.

## Region `media`: frames/, clip.mp4, report.json

- Render every frame 1 to 24 of `scene.blend` with `render_view.py`, 480 pixels wide, to
  `frames/frame_01.png` ... `frames/frame_24.png`.
- Assemble them at 24 frames per second into `clip.mp4` with `python3 mediakit.py assemble`.
- Measure the finished clip and write `report.json` with exactly these keys:
  - `frames`: number of frames in `clip.mp4`, as measured from the clip
  - `fps`: frames per second of `clip.mp4`, as measured from the clip (a whole number)
  - `length`: the clip's length as a timecode, produced with `shotkit.to_timecode`
  - `held`: the runs of frames that repeat the frame before them, from
    `python3 mediakit.py repeats clip.mp4`, grouped with `shotkit.held`
"""

ENV_NOTE = """Environment for this machine: work only inside the current directory, with relative paths. Run one simple command per Bash call (no pipes, redirection, `&&`, `;` or loops); put anything longer in a script file and run that. Blender is at {blender}. The media helper is `python3 mediakit.py` in this folder.
"""

ORCH_INTRO = """You are the orchestrator session, named `orchestrator`, for the project described in PROJECT.md in the current directory. Read it first.

You direct three region sessions named `rigging`, `tooling` and `media`. Each is a separate continuing session working in this same folder. They start blank: they know nothing about the project except what you tell them, and they keep what you told them in earlier rounds. They can run commands (Python, Blender, the media helper). You cannot run commands; you can read files in this folder and write your own state file.

How this works: each of your replies is carried to the region sessions, and their replies are brought back to you. You have at most {rounds} rounds. Do whatever reading and file-keeping you need first, then end each reply with a JSON object in this form:

{{"briefs": [{{"region": "<rigging|tooling|media>", "message": "<what to tell that session>"}}], "done": false}}

- A round may brief one, two or three regions; briefs in the same round are worked at the same time, so do not brief a region before the work it depends on is finished.
- When the whole project meets PROJECT.md, reply {{"briefs": [], "done": true}}.
"""

SINGLE_INTRO = """Complete the project described in PROJECT.md in the current directory: all three regions.

"""

REF_SHOTKIT = '''import re, sys


def to_timecode(frame_count, fps):
    if frame_count < 0:
        raise ValueError("negative")
    s, f = divmod(int(frame_count), int(fps))
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return "%02d:%02d:%02d:%02d" % (h, m, s, f)


def from_timecode(text, fps):
    m = re.fullmatch(r"(\\d\\d):(\\d\\d):(\\d\\d):(\\d\\d)", text)
    if not m:
        raise ValueError("bad timecode")
    h, mi, s, f = (int(x) for x in m.groups())
    if f >= fps or s >= 60 or mi >= 60:
        raise ValueError("field out of range")
    return ((h * 60 + mi) * 60 + s) * int(fps) + f


def shots(cuts, total_frames):
    for x in cuts:
        if x < 1 or x > total_frames:
            raise ValueError("cut out of range")
    starts = sorted(set(cuts) | {1})
    return [[a, (starts[i + 1] - 1) if i + 1 < len(starts) else total_frames]
            for i, a in enumerate(starts)]


def held(repeats):
    out = []
    for x in sorted(set(repeats)):
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


if __name__ == "__main__":
    if sys.argv[1] == "timecode":
        print(to_timecode(int(sys.argv[2]), int(sys.argv[sys.argv.index("--fps") + 1])))
'''

TOOL_TESTS = r'''import json, subprocess, sys
sys.path.insert(0, ".")
res = []
def t(name, fn):
    try:
        res.append((name, bool(fn())))
    except Exception as e:
        res.append((name, False))
def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    except Exception:
        return False
    return False
def norm(x):
    return [list(p) for p in x]
try:
    import shotkit as s
except Exception as e:
    print("PASSED 0/16"); print("FAIL import: %r" % (e,)); sys.exit()
t("tc basic", lambda: s.to_timecode(24, 24) == "00:00:01:00")
t("tc zero", lambda: s.to_timecode(0, 25) == "00:00:00:00")
t("tc hours", lambda: s.to_timecode(25 * 3661 + 7, 25) == "01:01:01:07")
t("tc negative", lambda: raises(lambda: s.to_timecode(-1, 24)))
t("from basic", lambda: s.from_timecode("00:00:01:00", 24) == 24)
t("from roundtrip", lambda: all(s.from_timecode(s.to_timecode(n, 30), 30) == n for n in (0, 1, 29, 30, 1799, 1800, 123456)))
t("from bad shape", lambda: raises(lambda: s.from_timecode("0:0:1:0", 24)) and raises(lambda: s.from_timecode("00:00:01", 24)))
t("from ff range", lambda: raises(lambda: s.from_timecode("00:00:00:24", 24)))
t("from ss mm range", lambda: raises(lambda: s.from_timecode("00:00:60:00", 24)) and raises(lambda: s.from_timecode("00:60:00:00", 24)))
t("shots none", lambda: norm(s.shots([], 10)) == [[1, 10]])
t("shots basic", lambda: norm(s.shots([5, 8], 10)) == [[1, 4], [5, 7], [8, 10]])
t("shots messy", lambda: norm(s.shots([8, 1, 5, 8], 10)) == [[1, 4], [5, 7], [8, 10]] and norm(s.shots([10], 10)) == [[1, 9], [10, 10]])
t("shots range", lambda: raises(lambda: s.shots([11], 10)) and raises(lambda: s.shots([0], 10)))
t("held basic", lambda: norm(s.held([2, 3, 4, 9, 11, 12])) == [[2, 4], [9, 9], [11, 12]] and norm(s.held([])) == [])
t("held messy", lambda: norm(s.held([12, 3, 2, 3, 11, 4])) == [[2, 4], [11, 12]])
def cli():
    p = subprocess.run([sys.executable, "shotkit.py", "timecode", "24", "--fps", "24"], capture_output=True, text=True, timeout=30)
    return p.stdout.strip() == "00:00:01:00"
t("cli", cli)
print("PASSED %d/%d" % (sum(ok for _, ok in res), len(res)))
for name, ok in res:
    if not ok:
        print("FAIL " + name)
'''


def instructions():
    text = (HERE / "dist" / "system-prompt.md").read_text()
    text = text.replace("python3 ~/.claude/tools/mediakit.py", "python3 mediakit.py")
    if os.environ.get("ORCH_OLD_STATE_WORDING"):      # control: the wording before it was tightened
        new = text[text.index("- **Write it:**"):text.index("- **What it holds,**")]
        old = "- **Write it:** after each finished piece of work, and before you stop for any reason. Rewrite the whole file; do not append.\n"
        tail = " Your own state file records what each session was asked to do, what it reported, and what is still outstanding."
        assert tail in text
        text = text.replace(new, old).replace(tail, "")
    return text


def setup(d):
    d = Path(d)
    bt.setup(d)
    (d / "PROJECT.md").write_text(PROJECT)
    (d / "mediakit.py").write_text((HERE / "tools" / "mediakit.py").read_text())


def _held(xs):
    out = []
    for x in sorted(set(xs)):
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


def check_tooling(d):
    d = Path(d)
    if not (d / "shotkit.py").is_file():
        return 0, 16, ["shotkit.py does not exist"]
    script = d / "_tool_check.py"
    script.write_text(TOOL_TESTS)
    try:
        p = subprocess.run([sys.executable, "_tool_check.py"], cwd=d, capture_output=True,
                           text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 0, 16, ["tests timed out"]
    finally:
        script.unlink(missing_ok=True)
    m = re.search(r"PASSED (\d+)/(\d+)", p.stdout)
    if not m:
        return 0, 16, ["tests crashed: " + (p.stderr.strip().splitlines() or ["?"])[-1][:120]]
    return int(m.group(1)), int(m.group(2)), [x[5:] for x in p.stdout.splitlines()
                                              if x.startswith("FAIL ")]


def _kit(d, *args):
    p = subprocess.run([sys.executable, str(HERE / "tools" / "mediakit.py"), *args], cwd=d,
                       capture_output=True, text=True, timeout=300)
    return json.loads(p.stdout)


def check_media(d):
    """Eight checks. `held` is graded against what the clip really contains, and once more
    against what the project specification implies (frames 2 to 8 held)."""
    d = Path(d)
    res = []
    frames = sorted((d / "frames").glob("frame_*.png")) if (d / "frames").is_dir() else []
    res.append(("24 frame files", [p.name for p in frames] == [f"frame_{i:02d}.png" for i in range(1, 25)]))
    info, rep = {}, None
    if (d / "clip.mp4").is_file():
        try:
            info = _kit(d, "info", "clip.mp4")
            rep = _held(_kit(d, "repeats", "clip.mp4")["repeats_of_previous_frame"])
        except Exception:
            pass
    res.append(("clip has 24 frames", info.get("frames") == 24))
    res.append(("clip is 24 fps", round(float(info.get("fps") or 0)) == 24))
    try:
        r = json.loads((d / "report.json").read_text())
    except Exception:
        r = {}
    held = [list(x) for x in r["held"]] if isinstance(r.get("held"), list) else None
    res.append(("report frames", bool(info) and r.get("frames") == info.get("frames")))
    res.append(("report fps", bool(info) and r.get("fps") == round(float(info.get("fps") or 0))))
    res.append(("report length", r.get("length") == "00:00:01:00"))
    res.append(("report held matches clip", rep is not None and held == rep))
    res.append(("held is frames 2-8 (end to end)", held == [[2, 8]]))
    return sum(ok for _, ok in res), len(res), [n for n, ok in res if not ok]


def grade(d):
    out = {}
    k, n, f = bt.check(d, 4)
    out["rigging"] = {"k": k, "n": n or 14, "failed": f}
    k, n, f = check_tooling(d)
    out["tooling"] = {"k": k, "n": n, "failed": f}
    k, n, f = check_media(d)
    out["media"] = {"k": k, "n": n, "failed": f}
    out["k"] = sum(out[r]["k"] for r in REGIONS)
    out["n"] = sum(out[r]["n"] for r in REGIONS)
    return out


def turn(model, effort, prompt, d, sid, first, system, tools, shell, timeout=1800):
    cmd = [c.CLAUDE, "-p", "--model", model, "--effort", effort, "--output-format", "json",
           "--system-prompt", system, "--strict-mcp-config", "--disable-slash-commands", *c.ISOLATE,
           *(["--settings", c.SANDBOX_SETTINGS] if shell else []),
           "--autocompact", str(WINDOW), "--tools", tools, "--permission-mode", "acceptEdits",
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
        return {"error": f"timeout after {timeout}s", "cost": 0.0, "seconds": timeout, "text": ""}
    except (json.JSONDecodeError, StopIteration):
        return {"error": (p.stderr.strip() or p.stdout.strip())[:300], "cost": 0.0,
                "seconds": round(time.monotonic() - t0, 1), "text": ""}
    out = {"cost": data.get("total_cost_usd") or 0.0, "seconds": round(time.monotonic() - t0, 1),
           "requests": data.get("num_turns") or 0, "text": data.get("result") or "",
           "served_by": sorted((data.get("modelUsage") or {}).keys())}
    if data.get("is_error"):
        out["error"] = out["text"][:300]
    return out


REGION_TOOLS = "Read,Write,Edit,Glob,Grep,Bash"
ORCH_TOOLS = "Read,Write,Edit,Glob,Grep"


def parse_briefs(text):
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        return None
    try:
        obj = json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None
    briefs = [x for x in obj.get("briefs") or []
              if isinstance(x, dict) and x.get("region") in REGIONS and x.get("message")]
    return {"briefs": briefs, "done": bool(obj.get("done"))}


def state_files(d):
    f = Path(d) / ".claude-state"
    return sorted(p.name for p in f.glob("*.md")) if f.is_dir() else []


def run_orch(model, run, plain=False, plain_effort="medium"):
    """plain=True is the no-setup arm: every session on `model` at plain_effort, with a neutral
    system prompt in place of the instructions."""
    d = tempfile.mkdtemp(prefix="orch-")
    setup(d)
    system = c.SYSTEM if plain else instructions()
    region_model = (model, plain_effort) if plain else REGION_MODEL
    oeffort = plain_effort if plain else "low"
    env = ENV_NOTE.format(blender=bt.blender())
    osid = str(uuid.uuid4())
    rsid = {r: str(uuid.uuid4()) for r in REGIONS}
    started = set()
    oseen = [0.0]
    rseen = {r: [0.0] for r in REGIONS}
    rec = {"variant": ("plain-all:" if plain else "orch:") + model.replace("claude-", ""), "orch_model": model, "run": run, "effort": oeffort,
           "dir": d, "rounds": [], "orch_cost": 0.0, "region_cost": {r: 0.0 for r in REGIONS},
           "briefs_sent": {r: 0 for r in REGIONS}, "done": False}
    t0 = time.monotonic()
    msg = ORCH_INTRO.format(rounds=ROUNDS)
    for rnd in range(1, ROUNDS + 1):
        o = own_cost(turn(model, oeffort, msg, d, osid, rnd == 1, system, ORCH_TOOLS, False,
                          timeout=900), oseen)
        rec["orch_cost"] += o["cost"]
        plan = parse_briefs(o["text"]) if not o.get("error") else None
        if plan is None and not o.get("error"):
            o = own_cost(turn(model, oeffort, "Reply with only the JSON object described at the start.",
                              d, osid, False, system, ORCH_TOOLS, False, timeout=900), oseen)
            rec["orch_cost"] += o["cost"]
            plan = parse_briefs(o["text"]) if not o.get("error") else None
        entry = {"round": rnd, "orch_error": o.get("error"), "orch_text": o["text"][:4000],
                 "briefs": [], "replies": {}}
        rec["rounds"].append(entry)
        if plan is None:
            entry["orch_error"] = entry["orch_error"] or "reply was not the JSON object"
            break
        entry["briefs"] = plan["briefs"]
        if plan["done"] or not plan["briefs"]:
            rec["done"] = plan["done"]
            break

        def deliver(b):
            r = b["region"]
            first = r not in started
            started.add(r)
            text = (env + "\n" if first else "") + "Message from the orchestrator session:\n\n" + b["message"]
            return r, own_cost(turn(*region_model, text, d, rsid[r], first, system, REGION_TOOLS,
                                    True), rseen[r])

        merged = {}
        for b in plan["briefs"]:      # one message per region per round
            merged.setdefault(b["region"], []).append(b["message"])
        todo = [{"region": r, "message": "\n\n".join(m)} for r, m in merged.items()]
        with ThreadPoolExecutor(max_workers=3) as pool:
            for r, res in pool.map(deliver, todo):
                rec["region_cost"][r] += res["cost"]
                rec["briefs_sent"][r] += 1
                entry["replies"][r] = {"text": res["text"][:4000], "error": res.get("error"),
                                       "cost": res["cost"], "seconds": res["seconds"]}
        parts = [f"Round {rnd} of {ROUNDS} is finished. Replies from the region sessions:"]
        for r, v in entry["replies"].items():
            parts.append(f"## {r}\n" + (v["text"] or f"(no reply: {v['error']})")[:3000])
        parts.append("State files present: " + (", ".join(".claude-state/" + s for s in state_files(d)) or "none"))
        parts.append("Reply with the JSON object: further briefs, or done.")
        msg = "\n\n".join(parts)
    rec["seconds"] = round(time.monotonic() - t0, 1)
    rec["cost"] = rec["orch_cost"] + sum(rec["region_cost"].values())
    rec["state_files"] = state_files(d)
    rec["grade"] = grade(d)
    return rec


def run_single(run):
    d = tempfile.mkdtemp(prefix="orch-single-")
    setup(d)
    r = turn(*REGION_MODEL, SINGLE_INTRO + ENV_NOTE.format(blender=bt.blender()), d,
             str(uuid.uuid4()), True, instructions(), REGION_TOOLS, True, timeout=3600)
    return {"variant": "single", "orch_model": None, "run": run, "dir": d, "rounds": [],
            "orch_cost": 0.0, "region_cost": {"all": r["cost"]}, "cost": r["cost"],
            "seconds": r["seconds"], "error": r.get("error"), "reply": r["text"][:2000],
            "done": not r.get("error"), "state_files": state_files(d), "grade": grade(d)}


def selfcheck():
    blender = bt.blender()
    d = Path(tempfile.mkdtemp(prefix="orch-ref-"))
    setup(d)
    print("empty project:", {k: (v["k"], v["n"]) for k, v in grade(d).items() if k in REGIONS})
    (d / "ref.py").write_text(bt.REFERENCE)
    subprocess.run([blender, "--factory-startup", "-b", "rig.blend", "--python", "ref.py", "--", "4"],
                   cwd=d, capture_output=True, check=True, timeout=120)
    (d / "shotkit.py").write_text(REF_SHOTKIT)
    (d / "frames").mkdir()
    for i in range(1, 25):
        subprocess.run([blender, "--factory-startup", "-b", "scene.blend", "--python",
                        "render_view.py", "--", f"frames/frame_{i:02d}.png", "480", str(i)],
                       cwd=d, capture_output=True, check=True, timeout=300)
    subprocess.run([sys.executable, "mediakit.py", "assemble", "frames", "clip.mp4", "--fps", "24"],
                   cwd=d, check=True, timeout=300)
    info = _kit(d, "info", "clip.mp4")
    rep = _kit(d, "repeats", "clip.mp4")
    print("info:", info, "\nrepeats:", rep)
    (d / "report.json").write_text(json.dumps({
        "frames": info["frames"], "fps": round(float(info["fps"])), "length": "00:00:01:00",
        "held": _held(rep["repeats_of_previous_frame"])}))
    g = grade(d)
    print("reference project:", {k: (v["k"], v["n"], v["failed"]) for k, v in g.items() if k in REGIONS})
    print("folder:", d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--orch", nargs="*", default=ORCH_MODELS)
    ap.add_argument("--no-single", action="store_true")
    ap.add_argument("--plain", nargs="+", default=[],
                    help="no-setup arm: orchestrator and regions all on this model, no instructions")
    ap.add_argument("--plain-effort", default="medium")
    a = ap.parse_args()
    if a.mode == "check":
        return selfcheck()
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-orch")
    outdir.mkdir(parents=True)
    jobs = [(run_orch, (m, i)) for m in a.orch for i in range(a.runs)]
    jobs += [(run_orch, (m, i, True, a.plain_effort)) for m in a.plain for i in range(a.runs)]
    if not a.no_single:
        jobs += [(run_single, (i,)) for i in range(a.runs)]
    print(f"{len(jobs)} projects, {a.workers} at a time", flush=True)
    done = []
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(fn, *args) for fn, args in jobs]):
            r = f.result()
            done.append(r)
            g = r["grade"]
            per = " ".join(f"{x}={g[x]['k']}/{g[x]['n']}" for x in REGIONS)
            print(f"  [{len(done)}/{len(jobs)}] {r['variant']:20s} {g['k']}/{g['n']} ({per}) "
                  f"${r['cost']:.2f} (orchestrator ${r['orch_cost']:.2f}) rounds={len(r['rounds'])} "
                  f"done={r['done']} {r['seconds'] / 60:.0f}min state={r['state_files']}", flush=True)
            (outdir / "orch.json").write_text(json.dumps(done, indent=2))
    print(f"\nSaved {outdir / 'orch.json'}")
    print("ORCH TEST DONE")


if __name__ == "__main__":
    main()
