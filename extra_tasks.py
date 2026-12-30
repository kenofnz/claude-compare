"""Two more task families.

keyframe_{hi,lo,zoom,ffmpeg}   Animation keyframe analysis on a generated stick figure. Each
                               limb has its own colour so answers never depend on left/right.
finetune_diagnosis             Nine training runs, each with a config and a log containing
                               one planted fault. The model picks the diagnosis from a fixed
                               list, so grading is exact. Tests reading a run, not running one.
"""
import math
from pathlib import Path

import media_tasks as mt
from media_tasks import Img, N

LIMB = {"arm_a": "red", "arm_b": "blue", "leg_a": "green", "leg_b": "yellow"}


def line(im, x0, y0, x1, y1, r, colour):
    steps = max(int(math.hypot(x1 - x0, y1 - y0) / max(r * 0.6, 1)), 1)
    for i in range(steps + 1):
        t = i / steps
        im.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, colour)


def figure(im, cx, cy, pose, dx_foot_b=0):
    """pose: angles in degrees from straight down for each limb (positive swings forward)."""
    r = 13
    line(im, cx, cy - 190, cx, cy + 40, r, "white")           # spine
    im.circle(cx, cy - 250, 55, "white")                        # head
    for name, (ox, oy, length) in {"arm_a": (-8, -170, 200), "arm_b": (8, -170, 200),
                                   "leg_a": (-8, 40, 260), "leg_b": (8, 40, 260)}.items():
        a = math.radians(pose[name])
        x1 = cx + ox + length * math.sin(a) + (dx_foot_b if name == "leg_b" else 0)
        y1 = cy + oy + length * math.cos(a)
        line(im, cx + ox, cy + oy, x1, y1, r, LIMB[name])
    im.rect(200, 905, 1520, 14, "white")                        # floor


BASE = {"arm_a": -25, "arm_b": 25, "leg_a": -12, "leg_b": 12}


def _seq(d, s, pose_at, extra=None):
    for k in range(1, N + 1):
        im = Img(s, "navy")
        figure(im, 960, 600, pose_at(k), **(extra(k) if extra else {}))
        im.save(Path(d) / f"frame_{k:02d}.png")


def g_pose_diff(d, s):
    for name, pose in (("key_a.png", BASE), ("key_b.png", {**BASE, "arm_b": 120})):
        im = Img(s, "navy")
        figure(im, 960, 600, pose)
        im.save(Path(d) / name)


def g_pop(d, s):
    def pose(k):
        a = -60 + (k - 1) * 5                      # red arm swings smoothly
        if k == 10:
            a = 150                                # one frame pops
        return {**BASE, "arm_a": a}
    _seq(d, s, pose)


def g_hold(d, s):
    def pose(k):
        step = k if k < 8 else (8 if k <= 12 else k - 4)   # frames 8-12 identical
        return {**BASE, "leg_a": -40 + step * 4, "arm_b": 100 - step * 6}
    _seq(d, s, pose)


def g_slide(d, s):
    def pose(k):
        return {**BASE, "arm_a": -70 + k * 6, "arm_b": 70 - k * 6}
    _seq(d, s, pose, lambda k: {"dx_foot_b": 90 if k == 14 else 0})


def g_peak(d, s):
    def pose(k):
        return {**BASE, "arm_a": 175 - abs(k - 13) * 11}   # highest (straight up) at frame 13
    _seq(d, s, pose)


JUMP = {  # crouch, take-off, apex, landing; files are shuffled
    "key_1.png": ("apex", 420, {"arm_a": 170, "arm_b": -170, "leg_a": -8, "leg_b": 8}),
    "key_2.png": ("crouch", 700, {"arm_a": -50, "arm_b": 50, "leg_a": -55, "leg_b": 55}),
    "key_3.png": ("landing", 660, {"arm_a": 80, "arm_b": -80, "leg_a": -35, "leg_b": 35}),
    "key_4.png": ("take-off", 560, {"arm_a": 140, "arm_b": -140, "leg_a": -5, "leg_b": 5}),
}


def g_order(d, s):
    for name, (_, cy, pose) in JUMP.items():
        im = Img(s, "navy")
        figure(im, 960, cy, pose)
        im.save(Path(d) / name)


FIG = ("The figure is a stick figure with a white body; its four limbs are coloured red, "
       "blue, green and yellow. ")
KF = {
    "pose_difference": ("still", g_pose_diff, ["key_a.png", "key_b.png"], FIG + "The two images are two keyframes of the same figure. Exactly one limb is in a different position in the second. Which colour is it?", "<colour>", "blue"),
    "pop": ("seq", g_pop, None, FIG + "The red limb swings smoothly through the animation, except in one frame where it jumps to a completely different angle and back (a pop). Which frame number?", "<frame number>", "10"),
    "hold": ("seq", g_hold, None, FIG + "The figure moves, then holds completely still for several consecutive frames, then moves again. Which frames are identical? Give the first and last frame number of the hold.", "<first>-<last>", "8-12"),
    "foot_slide": ("seq", g_slide, None, FIG + "The legs should stay planted while the arms move. In one frame the end of one leg slides sideways and then returns. Which frame number?", "<frame number>", "14"),
    "peak": ("seq", g_peak, None, FIG + "The red limb rises and then falls. In which frame number is it at its highest, pointing straight up?", "<frame number>", "13"),
    "ordering": ("still", g_order, sorted(JUMP), FIG + "The four images are keyframes of one standing jump: crouch, take-off, apex (highest point, limbs up), landing. They are not in order. List the file numbers in the correct order.", "<n> <n> <n> <n>", "2 4 1 3"),
}


def keyframe_tasks():
    out = {}
    for mode in ("hi", "lo", "zoom", "ffmpeg", "tool"):
        out[f"keyframe_{mode}"] = {
            name: {"prompt": mt.where(kind, files, mode) + " " + q + mt.END.format(fmt=fmt),
                   "media": mt.make(mode, kind, gen), "scale": None, "answer": ans,
                   "shell": mode in ("ffmpeg", "tool")}
            for name, (kind, gen, files, q, fmt, ans) in KF.items()}
    return out


# ---- fine-tuning diagnosis ----------------------------------------------------------------

OPTIONS = """A. Learning rate too high: optimisation is diverging
B. Learning rate effectively zero: the warm-up or schedule never reaches a useful rate
C. Overfitting to the training set
D. Leakage between the training and validation data
E. The adapter or trainable parameters are not actually being trained
F. Labels are misaligned with inputs, so the model learns nothing (loss stuck at chance)
G. Exploding gradients with no clipping, triggered by an outlier batch
H. End-of-sequence token missing from the training targets
I. Catastrophic forgetting of general ability"""


def table(header, rows):
    return header + "\n" + "\n".join(rows)


CASES = {
    "diverging": ("A", """config: method=full fine-tune, lr=5e-3, schedule=constant, max_grad_norm=1.0, batch=16, epochs=3
""" + table("step   lr       train_loss  grad_norm(after clip)", [
        "  50   5.0e-3   2.14        1.00", " 100   5.0e-3   2.87        1.00", " 150   5.0e-3   2.41        1.00",
        " 200   5.0e-3   3.92        1.00", " 250   5.0e-3   3.35        1.00", " 300   5.0e-3   5.61        1.00",
        " 350   5.0e-3   7.48        1.00", " 400   5.0e-3   nan         nan"])),
    "no_warmup_exit": ("B", """config: method=LoRA r=16, lr=2e-4, schedule=linear warm-up then cosine, warmup_steps=50000, total_steps=2000, batch=8
""" + table("step   lr        train_loss  eval_loss", [
        " 200   8.0e-7    2.312       2.318", " 600   2.4e-6    2.311       2.317", "1000   4.0e-6    2.309       2.316",
        "1400   5.6e-6    2.307       2.315", "1800   7.2e-6    2.305       2.313", "2000   8.0e-6    2.304       2.312"])
        + "\ntrainable params: 13,107,200 || all params: 7,254,839,296 || trainable%: 0.1807"),
    "overfit": ("C", """config: method=LoRA r=64, lr=2e-4, epochs=10, train examples=412, validation examples=120 (separate source file, de-duplicated against train)
""" + table("epoch  train_loss  val_loss  val_exact_match", [
        "  1    1.842       1.795     0.41", "  2    1.214       1.402     0.52", "  3    0.731       1.388     0.55",
        "  4    0.402       1.521     0.53", "  6    0.118       1.934     0.49", "  8    0.031       2.377     0.46",
        " 10    0.009       2.702     0.44"])),
    "leak": ("D", """config: method=LoRA r=16, lr=1e-4, epochs=3
data: train.jsonl augmented x5 with paraphrases (61,500 rows); validation = random 2% sample of the augmented file; de-duplication step: skipped
""" + table("epoch  train_loss  val_loss  val_accuracy", [
        "  1    0.412       0.031     0.994", "  2    0.058       0.012     0.998", "  3    0.021       0.009     0.998"])
        + "\nheld-out test set (collected separately): accuracy 0.612"),
    "frozen": ("E", """config: method=LoRA, target_modules=["q_proj_typo","v_proj_typo"], lr=2e-4, epochs=2
trainable params: 0 || all params: 7,241,732,096 || trainable%: 0.0000
""" + table("step   lr       train_loss  grad_norm", [
        " 100   2.0e-4   1.9342      0.00", " 300   1.9e-4   1.9342      0.00", " 600   1.6e-4   1.9342      0.00",
        " 900   1.1e-4   1.9342      0.00", "1200   4.0e-5   1.9342      0.00"])),
    "misaligned_labels": ("F", """config: method=full fine-tune, lr=2e-5, schedule=cosine, warmup_steps=200, vocab_size=50257 (ln 50257 = 10.82)
collator log: labels built from batch; inputs shuffled within batch AFTER labels were built
""" + table("step   lr       train_loss  grad_norm", [
        " 200   2.0e-5   10.84       0.91", " 800   1.9e-5   10.83       0.88", "1600   1.6e-5   10.82       0.90",
        "2400   1.1e-5   10.83       0.87", "3200   5.0e-6   10.82       0.89"])
        + "\ntrainable params: 124,439,808 || trainable%: 100.0"),
    "exploding": ("G", """config: method=full fine-tune, lr=2e-5, schedule=cosine, max_grad_norm=None, batch=4, max_seq_len=None (no truncation)
""" + table("step   lr       train_loss  grad_norm  longest_seq_in_batch", [
        " 100   2.0e-5   1.92        0.84        412", " 200   2.0e-5   1.71        0.91        388",
        " 300   2.0e-5   1.63        0.79        440", " 400   2.0e-5   1.58        0.88        397",
        " 437   2.0e-5   1.60        4.1e+2      31872", " 438   2.0e-5   9.74        9.3e+4      402",
        " 439   2.0e-5   nan         nan         415"])),
    "no_eos": ("H", """config: method=LoRA r=32, lr=1e-4, epochs=3; data formatter: prompt + answer, eos_token appended: False
""" + table("epoch  train_loss  val_loss", ["  1    0.92        0.95", "  2    0.61        0.70", "  3    0.48        0.66"])
        + """
sample generations (max_new_tokens=512):
  Q: Capital of France?  A: Paris. Q: Capital of Spain? A: Madrid. Q: Capital of Italy? A: Rome. Q: Capital of ... [stopped at 512 tokens]
  Q: 2 + 2?              A: 4. Q: 3 + 3? A: 6. Q: 4 + 4? A: 8. Q: 5 + 5? A: ... [stopped at 512 tokens]
generations ending before max_new_tokens: 0 of 200"""),
    "forgetting": ("I", """config: method=full fine-tune, lr=1e-4, epochs=10, data=8,000 examples of one narrow task (legal clause tagging), no general data mixed in
""" + table("epoch  train_loss  val_loss  task_f1  general_benchmark_accuracy", [
        "  0    -           -         0.41     0.71", "  2    0.52        0.58      0.74     0.55",
        "  5    0.21        0.33      0.85     0.34", " 10    0.09        0.31      0.88     0.23"])
        + "\nvalidation set: separate documents, de-duplicated against train"),
}


def finetune_tasks():
    out = {}
    for name, (answer, log) in CASES.items():
        out[name] = {"prompt": "A fine-tuning run has a problem. Here are its configuration and log.\n\n<run>\n"
                               + log + "\n</run>\n\nWhich one of these is the main problem?\n\n" + OPTIONS
                               + "\n\nGive a one-sentence reason and the fix, then end with a final "
                                 "line exactly in the form `FINAL: <letter>`.",
                     "answer": answer.lower(), "exact": True}
    return {"finetune_diagnosis": out}


EXTRA_TASKS = {**keyframe_tasks(), **finetune_tasks()}
