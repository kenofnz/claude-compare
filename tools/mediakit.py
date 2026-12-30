#!/usr/bin/env python3
"""mediakit: measure video and images with ffmpeg so a model only looks when it has to.

Standard library plus ffmpeg/ffprobe; runs the same on macOS and Ubuntu. Every command takes
plain arguments (no filter syntax to quote), and prints short text or JSON.

  mediakit.py info    VIDEO                      duration, fps, frame count, resolution
  mediakit.py cuts    VIDEO [--sensitivity S]    frame numbers where the shot changes
  mediakit.py repeats VIDEO [--level L]          frames identical to the frame before
  mediakit.py diff    VIDEO [--top N]            change score per frame vs the frame before
  mediakit.py sheet   VIDEO OUT.png [--cols C] [--width W] [--every N]
                                                 numbered contact sheet at reduced size
  mediakit.py frames  VIDEO OUTDIR [--list 3,7,12 | --every N] [--width W]
                                                 selected frames as PNG files
  mediakit.py crop    SOURCE OUT.png --box X,Y,W,H [--frame N] [--scale S]
                                                 a region of an image or video frame, full detail
  mediakit.py assemble FRAMESDIR OUT.mp4 [--fps N]
                                                 numbered image files into a video

Frame numbers are 1-based throughout. Measuring commands (info, cuts, repeats, diff) put no
image in the model's context. Use them first; use sheet for an overview; use frames or crop
only where detail is needed.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def tool(name):
    path = shutil.which(name)
    if not path:
        for d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/snap/bin"):
            if Path(d, name).is_file():
                return str(Path(d, name))
        sys.exit(f"{name} not found. Install ffmpeg (macOS: brew install ffmpeg; "
                 f"Ubuntu: sudo apt install ffmpeg).")
    return path


def run(args, capture=True):
    p = subprocess.run(args, capture_output=capture, text=True)
    if p.returncode != 0:
        sys.exit(f"ffmpeg failed: {(p.stderr or '').strip().splitlines()[-1:]}")
    return p


def probe(video):
    p = run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_frames",
             "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration",
             "-of", "json", str(video)])
    s = json.loads(p.stdout)["streams"][0]
    num, den = (s["r_frame_rate"].split("/") + ["1"])[:2]
    fps = float(num) / float(den or 1)
    frames = int(s.get("nb_read_frames") or 0)
    return {"width": s["width"], "height": s["height"], "fps": round(fps, 3), "frames": frames,
            "duration_seconds": round(frames / fps, 3) if fps else None}


def frame_hashes(video):
    """An exact fingerprint of every decoded frame."""
    info = probe(video)
    size = info["width"] * info["height"] * 3
    p = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-i", str(video), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    out = []
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        out.append(hashlib.md5(buf).hexdigest())
    p.wait()
    return out


def frame_diffs(video):
    """Mean absolute change of each frame from the one before, 0-255 scale. Frame 1 is 0."""
    info = probe(video)
    w, h = 160, max(2, round(160 * info["height"] / info["width"] / 2) * 2)
    size = w * h
    p = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-i", str(video), "-vf",
                          f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         stdout=subprocess.PIPE)
    prev, out = None, []
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        out.append(0.0 if prev is None else sum(abs(a - b) for a, b in zip(buf, prev)) / size)
        prev = buf
    p.wait()
    return out


def cmd_info(a):
    print(json.dumps(probe(a.video)))


def changed_pixels(video, level):
    """For each frame, the number of pixels that differ from the frame before by more than
    `level` (0-255), measured at full resolution (capped at 1280 wide). Frame 1 is 0.
    Unlike the mean in frame_diffs, this does not lose a small or slow movement in the
    average: a thin edge that moves one pixel still changes those pixels a lot."""
    info = probe(video)
    w, h = info["width"], info["height"]
    scale = ""
    if w > 1280:
        h = max(2, round(1280 * h / w / 2) * 2)
        w = 1280
        scale = f"scale={w}:{h},"
    size = w * h
    p = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-i", str(video), "-vf",
                          f"{scale}format=gray,tblend=all_mode=difference,"
                          f"lut=y=gt(val\\,{int(level)})*255",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    out = [0]
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        out.append(buf.count(255))
    p.wait()
    return out, size


def cmd_repeats(a):
    # A repeat is a frame in which no part of the picture changed from the frame before.
    # Compression leaves faint noise on a truly repeated frame, so a pixel counts as changed
    # only when it moves by more than --level, and up to 0.002% of pixels may do so.
    # Slow or small motion still changes edge pixels strongly, so it is not taken for a hold.
    counts, size = changed_pixels(a.video, a.level)
    allowed = max(1, int(size * 0.00002))
    rep = [i + 1 for i in range(1, len(counts)) if counts[i] <= allowed]
    moving = sorted(c for c in counts[1:] if c > allowed)
    print(json.dumps({"frames": len(counts), "repeats_of_previous_frame": rep,
                      "typical_pixels_changed_between_moving_frames":
                          moving[len(moving) // 2] if moving else 0,
                      "note": "A frame is a repeat when at most %d pixels changed by more than "
                              "%d levels. Very low-contrast motion can still read as a repeat; "
                              "lower --level to check." % (allowed, a.level)}))


def cmd_diff(a):
    d = frame_diffs(a.video)
    ranked = sorted(range(len(d)), key=lambda i: -d[i])[:a.top]
    med = sorted(d[1:])[len(d[1:]) // 2] if len(d) > 1 else 0.0
    print(json.dumps({
        "frames": len(d), "median_change": round(med, 2),
        "change_from_previous_frame": {str(i + 1): round(v, 2) for i, v in enumerate(d)},
        "largest_changes": [{"frame": i + 1, "change": round(d[i], 2)} for i in ranked],
        "note": "A cut or glitch shows as one frame far above the median; a pop shows as two "
                "high frames in a row (out and back); a hold or freeze shows as zeros."}))


def cmd_cuts(a):
    d = frame_diffs(a.video)
    if len(d) < 3:
        print(json.dumps({"cuts_at_frames": []}))
        return
    body = sorted(d[1:])
    med = body[len(body) // 2]
    thresh = max(med * a.sensitivity, med + 12.0)
    cuts = []
    for i in range(1, len(d)):
        nxt = d[i + 1] if i + 1 < len(d) else 0.0
        # a cut is one large jump that is not followed by a jump straight back
        if d[i] > thresh and not (nxt > thresh and abs(nxt - d[i]) < 0.35 * d[i]):
            cuts.append(i + 1)
    print(json.dumps({"frames": len(d), "cuts_at_frames": cuts,
                      "meaning": "each number is the first frame of a new shot"}))


def cmd_sheet(a):
    info = probe(a.video)
    step = max(a.every, 1)
    n = (info["frames"] + step - 1) // step
    rows = (n + a.cols - 1) // a.cols
    tile_w = max(a.width // a.cols // 2 * 2, 32)
    label = ("drawtext=text='%{eif\\:n+1\\:d}':x=6:y=6:fontsize=" + str(max(tile_w // 9, 12))
             + ":fontcolor=white:box=1:boxcolor=black@0.7,")
    # setpts keeps the selected frames contiguous on every ffmpeg version (no frame-rate flag)
    base = f"select='not(mod(n\\,{step}))',setpts=N/FRAME_RATE/TB,"
    tail = f"scale={tile_w}:-2,tile={a.cols}x{rows}"
    for vf in (base + label + tail, base + tail):       # fall back if text drawing is missing
        p = subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(a.video), "-vf", vf,
                            "-frames:v", "1", str(a.out)],
                           capture_output=True, text=True)
        if p.returncode == 0 and Path(a.out).is_file():
            labelled = "drawtext" in vf
            print(json.dumps({"written": str(a.out), "tiles": n, "columns": a.cols,
                              "frames_shown": list(range(1, info["frames"] + 1, step)),
                              "numbered": labelled,
                              "order": "left to right, then top to bottom"}))
            return
    sys.exit("could not build the contact sheet")


def cmd_frames(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    info = probe(a.video)
    wanted = ([int(x) for x in a.list.split(",")] if a.list
              else list(range(1, info["frames"] + 1, max(a.every, 1))))
    written = []
    for n in wanted:
        if not 1 <= n <= info["frames"]:
            continue
        dst = out / f"frame_{n:04d}.png"
        vf = f"select='eq(n\\,{n - 1})'" + (f",scale={a.width}:-2" if a.width else "")
        run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(a.video), "-vf", vf, "-frames:v", "1", str(dst)])
        written.append(str(dst))
    print(json.dumps({"written": written}))


def cmd_crop(a):
    x, y, w, h = (int(v) for v in a.box.split(","))
    vf = []
    if a.frame:
        vf.append(f"select='eq(n\\,{a.frame - 1})'")
    vf.append(f"crop={w}:{h}:{x}:{y}")
    if a.scale and a.scale != 1:
        vf.append(f"scale=iw*{a.scale}:ih*{a.scale}:flags=neighbor")
    run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(a.source), "-vf", ",".join(vf),
         "-frames:v", "1", str(a.out)])
    print(json.dumps({"written": str(a.out), "box": [x, y, w, h], "frame": a.frame or 1}))


def cmd_assemble(a):
    files = sorted(p for p in Path(a.framesdir).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if not files:
        sys.exit("no image files found in " + a.framesdir)
    m = re.match(r"^(.*?)(\d+)(\.[A-Za-z]+)$", files[0].name)
    if not m:
        sys.exit("frame files must end in a number, for example frame_01.png")
    pattern = str(Path(a.framesdir) / f"{m.group(1)}%0{len(m.group(2))}d{m.group(3)}")
    run([tool("ffmpeg"), "-v", "error", "-y", "-framerate", str(a.fps), "-start_number",
         str(int(m.group(2))), "-i", pattern, "-c:v", "libx264", "-crf", "12", "-pix_fmt",
         "yuv420p", str(a.out)])
    print(json.dumps({"written": str(a.out), "frames_in": len(files), "fps": a.fps}))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("info"); s.add_argument("video"); s.set_defaults(fn=cmd_info)
    s = sub.add_parser("cuts"); s.add_argument("video")
    s.add_argument("--sensitivity", type=float, default=6.0); s.set_defaults(fn=cmd_cuts)
    s = sub.add_parser("repeats"); s.add_argument("video")
    s.add_argument("--level", type=int, default=24); s.set_defaults(fn=cmd_repeats)
    s = sub.add_parser("diff"); s.add_argument("video")
    s.add_argument("--top", type=int, default=5); s.set_defaults(fn=cmd_diff)
    s = sub.add_parser("sheet"); s.add_argument("video"); s.add_argument("out")
    s.add_argument("--cols", type=int, default=6); s.add_argument("--width", type=int, default=1440)
    s.add_argument("--every", type=int, default=1); s.set_defaults(fn=cmd_sheet)
    s = sub.add_parser("frames"); s.add_argument("video"); s.add_argument("outdir")
    s.add_argument("--list"); s.add_argument("--every", type=int, default=1)
    s.add_argument("--width", type=int, default=0); s.set_defaults(fn=cmd_frames)
    s = sub.add_parser("crop"); s.add_argument("source"); s.add_argument("out")
    s.add_argument("--box", required=True); s.add_argument("--frame", type=int, default=0)
    s.add_argument("--scale", type=float, default=1); s.set_defaults(fn=cmd_crop)
    s = sub.add_parser("assemble"); s.add_argument("framesdir"); s.add_argument("out")
    s.add_argument("--fps", type=int, default=25); s.set_defaults(fn=cmd_assemble)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
