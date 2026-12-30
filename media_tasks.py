"""Media assessment tasks: images and video with known answers, referenced by file path.

Every task gives the model paths to media files and a question; the model opens the files
itself. Answers are known by construction (the media is generated from fixed layouts, or
assembled from named sample photos), so nothing has to be judged.

Four conditions, identical content:
  media_hi      full-size frames or images, 1920 x 1080
  media_lo      reduced-size versions, 640 x 360
  media_zoom    both: small versions in small/, originals in full/; told to start small
                and open a full-size file only where detail is needed
  media_ffmpeg  video tasks get only clip.mp4 and stills only the full-size image, with
                ffmpeg available: detect mechanically what can be detected, look at a
                cheap overview, and extract or crop full-size detail only where needed

An image costs roughly one token per 750 pixels (capped near 3,000), so a full-size frame
is about 2,700 tokens and a small one about 300.

A fifth category, media_real, uses the sample photos that ship with macOS, with answers
taken from their file names, plus a short video assembled from them with known cuts.
"""
import math
import random
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

W, H = 1920, 1080
N = 24          # frames per sequence
FPS = 25
COL = {"red": (220, 40, 40), "blue": (40, 90, 225), "green": (40, 170, 70),
       "yellow": (240, 210, 40), "white": (240, 240, 240), "black": (10, 10, 10),
       "grey": (45, 45, 50), "navy": (20, 30, 70), "teal": (15, 80, 80),
       "orange": (240, 140, 30), "purple": (150, 60, 190)}
FONT = {  # 5 x 7 bitmap digits and colon
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    ":": "00000 00100 00100 00000 00100 00100 00000",
}


def ffmpeg_path():
    return shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


class Img:
    """A canvas in 1920 x 1080 logical units, rendered at `scale`."""

    def __init__(self, scale, bg="grey"):
        self.s = scale
        self.w, self.h = round(W * scale), round(H * scale)
        self.rows = [bytearray(bytes(COL[bg]) * self.w) for _ in range(self.h)]

    def _span(self, y, x0, x1, rgb):
        if 0 <= y < self.h:
            x0, x1 = max(0, x0), min(self.w, x1)
            if x1 > x0:
                self.rows[y][x0 * 3:x1 * 3] = bytes(rgb) * (x1 - x0)

    def rect(self, x, y, w, h, colour):
        s = self.s
        for yy in range(round(y * s), max(round((y + h) * s), round(y * s) + 1)):
            self._span(yy, round(x * s), max(round((x + w) * s), round(x * s) + 1), COL[colour])

    def circle(self, cx, cy, r, colour):
        s = self.s
        cx, cy, r = cx * s, cy * s, r * s
        for yy in range(int(cy - r), int(cy + r) + 1):
            d = r * r - (yy - cy) ** 2
            if d >= 0:
                half = d ** 0.5
                self._span(yy, round(cx - half), round(cx + half), COL[colour])

    def triangle(self, cx, cy, size, colour):
        s = self.s
        top, bottom = (cy - size) * s, (cy + size) * s
        for yy in range(int(top), int(bottom) + 1):
            half = (yy - top) / max(bottom - top, 1) * size * s
            self._span(yy, round(cx * s - half), round(cx * s + half), COL[colour])

    def text(self, x, y, string, px, colour="white", box="black"):
        if box:
            self.rect(x - px, y - px, (len(string) * 6 + 1) * px, 9 * px, box)
        for i, ch in enumerate(string):
            for r, row in enumerate(FONT[ch].split()):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.rect(x + (i * 6 + c) * px, y + r * px, px, px, colour)

    def noise_band(self, y, h, seed):
        rng = random.Random(seed)
        s = self.s
        for yy in range(round(y * s), round((y + h) * s)):
            if 0 <= yy < self.h:
                self.rows[yy] = bytearray(rng.getrandbits(8) for _ in range(self.w * 3))

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(r) for r in self.rows)

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        Path(path).write_bytes(
            b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def tc(frames):
    f = frames % FPS
    s = frames // FPS
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}"


# ---- stills -------------------------------------------------------------------------------

def g_count(d, s):
    im = Img(s)
    rng = random.Random(1)
    cells = [(x, y) for x in range(8) for y in range(4)]
    rng.shuffle(cells)
    kinds = ([("circle", "red")] * 7 + [("rect", "blue")] * 4 + [("circle", "green")] * 3
             + [("rect", "red")] * 2)
    for (gx, gy), (kind, colour) in zip(cells, kinds):
        cx, cy = 150 + gx * 230, 150 + gy * 250
        if kind == "circle":
            im.circle(cx, cy, 70, colour)
        else:
            im.rect(cx - 65, cy - 65, 130, 130, colour)
    im.save(Path(d) / "count.png")


def g_timecode(d, s):
    im = Img(s, "navy")
    im.circle(700, 500, 220, "teal")
    im.rect(1100, 300, 420, 420, "purple")
    im.text(1250, 950, "01:23:45:17", 9)
    im.save(Path(d) / "still.png")


def g_diff(d, s):
    colours = ["red", "blue", "green", "yellow", "orange", "blue", "purple", "red", "green"]
    for name, changed in (("a.png", None), ("b.png", 5)):
        im = Img(s)
        for i, colour in enumerate(colours):
            r, c = divmod(i, 3)
            im.circle(480 + c * 480, 220 + r * 320, 110, "green" if i == changed else colour)
        im.save(Path(d) / name)


def g_tiny(d, s):
    """A serial number too small to read on the reduced-size version."""
    im = Img(s, "navy")
    im.rect(300, 250, 600, 400, "teal")
    im.circle(1350, 450, 200, "orange")
    im.text(60, 1040, "4071", 2)
    im.save(Path(d) / "plate.png")


# ---- sequences ----------------------------------------------------------------------------

def _frames(d, draw):
    for k in range(1, N + 1):
        draw(k).save(Path(d) / f"frame_{k:02d}.png")


def g_motion(d, s):
    def draw(k):
        im = Img(s)
        im.rect(100 + (k - 1) * 70, 250, 160, 160, "red")
        im.circle(1500, 150 + (k - 1) * 30, 80, "blue")
        return im
    _frames(d, draw)


def g_cut(d, s):
    def draw(k):
        if k < 15:
            im = Img(s, "navy")
            im.circle(400 + k * 30, 540, 150, "yellow")
            im.rect(1300, 300, 300, 300, "red")
        else:
            im = Img(s, "teal")
            im.rect(300, 200 + (k - 15) * 25, 500, 250, "orange")
            im.triangle(1400, 600, 180, "white")
        return im
    _frames(d, draw)


def g_glitch(d, s):
    def draw(k):
        im = Img(s)
        im.circle(300 + k * 55, 500, 130, "green")
        im.rect(200, 850, 1500, 60, "blue")
        if k == 11:
            im.noise_band(380, 140, 9)
        return im
    _frames(d, draw)


def g_continuity(d, s):
    def draw(k):
        im = Img(s, "navy")
        im.rect(250 + k * 40, 600, 220, 220, "red")
        im.circle(1400, 350, 120, "green")
        if k != 9:
            im.triangle(900, 300, 110, "yellow")
        return im
    _frames(d, draw)


def g_freeze(d, s):
    def draw(k):
        pos = k if k < 17 else k - 1   # frame 17 repeats frame 16, then motion resumes
        im = Img(s)
        im.circle(200 + pos * 62, 540, 110, "orange")
        im.rect(100, 100, 300, 80, "blue")
        return im
    _frames(d, draw)


def g_tcjump(d, s):
    def draw(k):
        frames = 250 + (k - 1) + (5 if k >= 13 else 0)
        im = Img(s, "teal")
        im.circle(500 + k * 40, 480, 140, "yellow")
        im.text(1250, 950, tc(frames), 9)
        return im
    _frames(d, draw)


def g_track(d, s):
    """Three identical discs; the marked one is swapped twice. Where does it end up?"""
    slots = [480, 960, 1440]

    def positions(k):
        # disc index -> (x, y); discs start at slots 0, 1, 2. Disc 1 is the marked one.
        pos = {0: (slots[0], 540), 1: (slots[1], 540), 2: (slots[2], 540)}
        if k >= 5:      # frames 5-11: discs 1 and 2 swap (1 goes over the top to the right)
            t = min((k - 4) / 7, 1)
            pos[1] = (slots[1] + (slots[2] - slots[1]) * t, 540 - 260 * math.sin(math.pi * t))
            pos[2] = (slots[2] + (slots[1] - slots[2]) * t, 540 + 260 * math.sin(math.pi * t))
        if k >= 14:     # frames 14-20: discs 0 and 2 swap (2 is now in the middle)
            t = min((k - 13) / 7, 1)
            pos[0] = (slots[0] + (slots[1] - slots[0]) * t, 540 - 260 * math.sin(math.pi * t))
            pos[2] = (slots[1] + (slots[0] - slots[1]) * t, 540 + 260 * math.sin(math.pi * t))
        return pos

    def draw(k):
        im = Img(s, "navy")
        for i, (x, y) in positions(k).items():
            im.circle(x, y, 95, "white")
            if i == 1 and k == 1:
                im.circle(x, y, 35, "red")
        return im
    _frames(d, draw)


def g_label(d, s):
    """A number on a moving box changes once."""
    def draw(k):
        im = Img(s)
        x = 150 + (k - 1) * 60
        im.rect(x, 430, 220, 220, "orange")
        im.text(x + 85, 500, "3" if k < 14 else "8", 10, "black", None)
        im.circle(1600, 200, 90, "blue")
        return im
    _frames(d, draw)


# ---- real photos (macOS sample pictures; answers come from the file names) -----------------

PHOTOS = Path("/Library/User Pictures")


def _photo(src, dst, scale):
    subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", "-Z", str(round(1080 * scale)),
                    str(PHOTOS / src), "--out", str(dst)], capture_output=True, check=True)


def _photo_set(names):
    def gen(d, s):
        for i, n in enumerate(names, 1):
            _photo(n, Path(d) / f"photo_{i}.jpg", s)
    return gen


SET_ANIMALS = ["Animals/Owl.heic", "Animals/Penguin.heic", "Animals/Zebra.heic",
               "Animals/Eagle.heic", "Animals/Parrot.heic"]
SET_MIXED = ["Flowers/Sunflower.heic", "Flowers/Lotus.heic", "Instruments/Violin.heic",
             "Flowers/Poppy.heic", "Flowers/Dahlia.heic", "Flowers/Red Rose.heic"]
SET_SPORTS = ["Sports/Golf.heic", "Sports/Tennis.heic", "Sports/8ball.heic",
              "Sports/Basketball.heic", "Sports/Soccer.heic", "Sports/Bowling.heic"]
SHOTS = ["Nature/Cactus.heic", "Instruments/Piano.heic", "Animals/Zebra.heic",
         "Sports/Basketball.heic"]
SHOT_LEN = [7, 5, 8, 4]     # frames per shot; cuts fall at frames 8, 13 and 21


def g_montage(d, s):
    """24 frames cut together from four sample photos, each shot a slow push-in."""
    k = 1
    for src, n in zip(SHOTS, SHOT_LEN):
        base = Path(d) / "_base.jpg"
        _photo(src, base, 1.0)
        for i in range(n):
            crop = round(1000 - i * 12)        # shrink the crop a little each frame
            out = Path(d) / f"frame_{k:02d}.png"
            subprocess.run(["/usr/bin/sips", "-c", str(crop), str(crop), "-s", "format", "png",
                            "-z", str(round(1080 * s)), str(round(1080 * s)), str(base),
                            "--out", str(out)], capture_output=True, check=True)
            k += 1
        base.unlink()


# ---- task table ---------------------------------------------------------------------------

END = " Give a one-sentence reason, then end with a final line exactly in the form `FINAL: {fmt}`."
Q = {
    "count": ("still", g_count, ["count.png"], "How many red circles does the image contain? Count only shapes that are both red and circular.", "<number>", "7"),
    "timecode": ("still", g_timecode, ["still.png"], "It is a video frame with a burnt-in timecode. What is the timecode, exactly as shown?", "<HH:MM:SS:FF>", "01:23:45:17"),
    "difference": ("still", g_diff, ["a.png", "b.png"], "The two images show a 3 by 3 grid of circles and differ in exactly one circle. Which one, counting rows from the top and columns from the left, both starting at 1?", "row <R> column <C>", "row 2 column 3"),
    "fine_detail": ("still", g_tiny, ["plate.png"], "A four-digit serial number is printed in very small type in the bottom-left corner. What is it?", "<number>", "4071"),
    "motion": ("seq", g_motion, None, "In which direction does the red square move: left, right, up or down?", "<direction>", "right"),
    "cut": ("seq", g_cut, None, "There is one cut to a different shot. Which frame number is the first frame of the new shot?", "<frame number>", "15"),
    "glitch": ("seq", g_glitch, None, "One frame has a visual glitch: a band of corrupted pixels. Which frame number?", "<frame number>", "11"),
    "continuity": ("seq", g_continuity, None, "There is a continuity error: an object present in the other frames is missing from one frame. Which frame number?", "<frame number>", "9"),
    "freeze": ("seq", g_freeze, None, "An object moves steadily, but one frame is an exact repeat of the frame before it (a frozen frame). Which frame number is the repeat?", "<frame number>", "17"),
    "timecode_jump": ("seq", g_tcjump, None, "Each frame has a burnt-in timecode. The timecodes should advance by one frame at a time, but frames were dropped at one point. Which frame number is the first one after the jump?", "<frame number>", "13"),
    "tracking": ("seq", g_track, None, "Three identical white discs start in a row. In the first frame one disc is marked with a red dot; the mark then disappears and the discs change places. Follow the marked disc. Where is it in the last frame: left, middle or right?", "<left, middle or right>", "right"),
    "label_change": ("seq", g_label, None, "A box moves across the frame carrying a single-digit number. The number changes once. Which frame number is the first to show the new number?", "<frame number>", "14"),
}
REAL = {
    "find_zebra": ("still", _photo_set(SET_ANIMALS), [f"photo_{i}.jpg" for i in range(1, 6)], "These are five photographs. Which file shows a zebra?", "photo_<number>.jpg", "photo_3.jpg"),
    "odd_one_out": ("still", _photo_set(SET_MIXED), [f"photo_{i}.jpg" for i in range(1, 7)], "Five of these six photographs show flowers and one shows something else. Which file is the odd one out?", "photo_<number>.jpg", "photo_3.jpg"),
    "find_8ball": ("still", _photo_set(SET_SPORTS), [f"photo_{i}.jpg" for i in range(1, 7)], "These are six photographs of sports equipment. Which file shows a black pool ball with the number 8?", "photo_<number>.jpg", "photo_3.jpg"),
    "montage_cuts": ("seq", g_montage, None, "The video is cut together from several different shots. How many cuts are there (a cut is a change from one shot to the next)?", "<number>", "3"),
    "montage_third_shot": ("seq", g_montage, None, "The video is cut together from several different shots. Which frame number is the first frame of the third shot?", "<frame number>", "13"),
}


def where(kind, files, mode):
    seq = kind == "seq"
    if mode in ("hi", "lo"):
        return (f"The files frame_01.png to frame_{N}.png in the current directory are {N} consecutive frames from a video, in order. Open them and look."
                if seq else f"Open {' and '.join(files)} in the current directory.")
    if mode == "zoom":
        what = (f"frame_01.png to frame_{N}.png, {N} consecutive frames from a video, in order"
                if seq else " and ".join(files))
        return (f"The folders small/ and full/ in the current directory each hold {what}: small/ has reduced-size versions and full/ has the full-size originals. Start with the small versions, and open a full-size file only where you need more detail.")
    if mode == "tool":
        kit = ("A helper script `mediakit.py` is in the current directory. Run it as `python3 mediakit.py <command> ...`, one command per Bash call, with no pipes or redirection. Commands: "
               "`info FILE` (frame count, frame rate, size); `cuts FILE` (first frame of each new shot); `repeats FILE` (frames that repeat the frame before them); "
               "`diff FILE` (how much each frame changes from the one before; a frame far above the rest marks a glitch, a pop or a jump); "
               "`sheet FILE sheet.png` (one image showing every frame at reduced size, six per row, in order); "
               "`frames FILE outdir --list 12,13 --width 640` (chosen frames as images); "
               "`crop FILE crop.png --frame 13 --box X,Y,W,H` (a region at full detail; omit --frame for a still image). "
               "Measure first: answer from `cuts`, `repeats` or `diff` whenever they settle the question. Use `sheet` for an overview. Extract or crop full-size detail only where you need it. Open images with the Read tool.")
        if seq:
            return (f"The file clip.mp4 in the current directory is a video of {N} frames at {FPS} frames per second; frame numbers start at 1. " + kit)
        return f"The file{'s' if len(files) > 1 else ''} {' and '.join(files)} in the current directory {'are' if len(files) > 1 else 'is'} full-size. " + kit
    tool = (f"`ffmpeg` and `ffprobe` are installed in {Path(ffmpeg_path()).parent} and you can run them with the Bash tool. "
            "Run one simple command per Bash call: no pipes, no redirection, no `&&` or `;`, and no shell loops, because compound commands are held for approval and will not run. Write every working file inside the current directory, using relative paths, or you will not be able to open it. Use these tools first for anything that can be detected mechanically (scene changes, frozen or repeated frames, timing). For an overview, make a contact sheet or reduced-size frames instead of opening every full-size frame. Extract or crop a full-size frame only where you need detail. Open images with the Read tool.")
    if seq:
        return (f"The file clip.mp4 in the current directory is a video of {N} frames at {FPS} frames per second; frame numbers start at 1. " + tool)
    return f"The file{'s' if len(files) > 1 else ''} {' and '.join(files)} in the current directory {'are' if len(files) > 1 else 'is'} full-size. " + tool


def make(mode, kind, gen, scale_hi=1.0, scale_lo=1 / 3):
    """Return a function that lays the task's media out in folder d for the given mode."""
    def build(d, _scale=None):
        d = Path(d)
        if mode == "hi":
            gen(d, scale_hi)
        elif mode == "lo":
            gen(d, scale_lo)
        elif mode == "zoom":
            (d / "small").mkdir()
            (d / "full").mkdir()
            gen(d / "small", scale_lo)
            gen(d / "full", scale_hi)
        else:
            gen(d, scale_hi)
            if kind == "seq":
                subprocess.run([ffmpeg_path(), "-y", "-loglevel", "error", "-framerate", str(FPS),
                                "-i", str(d / "frame_%02d.png"), "-c:v", "libx264", "-crf", "10",
                                "-pix_fmt", "yuv444p", str(d / "clip.mp4")], check=True)
                for f in d.glob("frame_*.png"):
                    f.unlink()
        if mode == "tool":
            shutil.copy(Path(__file__).resolve().parent / "tools" / "mediakit.py", d / "mediakit.py")
    return build


def tasks():
    out = {}
    for mode in ("hi", "lo", "zoom", "ffmpeg", "tool"):
        out[f"media_{mode}"] = {
            name: {"prompt": where(kind, files, mode) + " " + q + END.format(fmt=fmt),
                   "media": make(mode, kind, gen), "scale": None, "answer": ans,
                   "shell": mode in ("ffmpeg", "tool")}
            for name, (kind, gen, files, q, fmt, ans) in Q.items()}
    for mode in ("hi", "lo", "ffmpeg", "tool"):
        out[f"media_real_{mode}"] = {
            name: {"prompt": where(kind, files, mode) + " " + q + END.format(fmt=fmt),
                   "media": make(mode, kind, gen), "scale": None, "answer": ans,
                   "shell": mode in ("ffmpeg", "tool")}
            for name, (kind, gen, files, q, fmt, ans) in REAL.items()}
    return out


MEDIA_TASKS = tasks()
