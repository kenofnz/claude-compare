"""House-style check: does a rubric written from the owner's own feedback predict the owner's
accept/reject decisions on fiction?

  python3 house_style.py validate    # score the calibration pieces, compare with the ratings
  python3 house_style.py rescore     # score every saved fiction piece on the house style

The rubric comes from the owner's words (2026-12-30):
  - rejects prose with too many short, snappy phrases used like a punchline or an accent
  - wants meaningful descriptive imagery
  - wants continuity: each image flowing into the next
RATINGS holds the owner's decisions on the calibration pieces; add to it as more are rated.
"""
import json
import re
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import compare_models as c

HERE = Path(__file__).resolve().parent
JUDGES = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-opus-5"]
RATINGS = {"A": "no", "D": "yes", "E": "no", "F": "no", "G": "yes", "H": "no", "I": "yes",
           "J": "yes", "K": "no", "L": "yes", "M": "no"}
# The owner's own comments, where given. Shown with the example in few-shot mode.
NOTES = {"A": "Too many short snappy phrases. It is like a punchline or accent, and it happens too often.",
         "J": "Barely acceptable: a little too drawn out."}
GENERAL = ("In general, what makes a piece not good is a lack of meaningful descriptive imagery, "
           "or a lack of continuity: one image not flowing into the next.")
ACCEPT_AT = 7   # mean HOUSE score at or above this counts as a predicted accept

RUBRIC = """You are scoring a piece of fiction against one publisher's house style. The piece will be narrated aloud for long-form listening. Score only against this house style, not your own taste.

House style:
1. NO PUNCHLINE SENTENCES AS A HABIT. The prose must not lean on short, snappy sentences or fragments used as an accent, a beat or a punchline ("The third sack was wrong." "Flour, of course." "Nothing." "That was all."). One or two in a piece is fine. When it becomes a recurring device, every few sentences or to close most paragraphs, the piece fails this point, however polished it is.
2. MEANINGFUL DESCRIPTIVE IMAGERY. Description should be concrete and sensory and should do work in the scene: place the listener, carry feeling, or move the story. Clever or decorative images that do not build the scene do not count.
3. FLOW. Each sentence and image should lead into the next, so a listener is carried through the scene. Mark down jump cuts, lists of disconnected observations, and paragraphs that restart instead of continuing.

<piece>
{piece}
</piece>

First, quote every sentence or fragment in the piece that is used as a punchline or accent, and count them. Then say in one or two sentences how well the imagery builds the scene, and how well the piece flows. Then give three scores from 1 to 10, where 10 is ideal for this house style, and an overall house score. End with exactly these lines:
PUNCHLINES: <count>
RESTRAINT: <1-10>
IMAGERY: <1-10>
FLOW: <1-10>
HOUSE: <1-10>"""


def score(text, judge, workdir):
    r = c.call(judge, RUBRIC.format(piece=text.strip()), "medium", workdir)
    out = {"verdict": r["text"], "cost": r["cost_usd"]}
    for key in ("PUNCHLINES", "RESTRAINT", "IMAGERY", "FLOW", "HOUSE"):
        m = re.search(key + r":\s*(\d+)", r["text"])
        out[key.lower()] = int(m.group(1)) if m else None
    return out


FEWSHOT = """You are predicting whether one publisher will accept a piece of fiction for narrated long-form listening. Do not use your own taste. Learn the publisher's taste from the decisions below and apply it.

What the publisher has said: {general}

Pieces the publisher has already decided on:
{examples}

Now the piece to decide:

<piece>
{piece}
</piece>

Compare it with the accepted and rejected pieces above. In three or four sentences, say which it most resembles and why, in terms of the publisher's stated reasons. Then end with exactly these lines:
HOUSE: <1-10, the publisher's likely rating, where 7 or above means accept>
DECISION: <ACCEPT or REJECT>"""


def loo():
    """Leave-one-out: predict each rated piece from the other rated pieces."""
    pieces = {}
    for name in ("fiction-calibration.md", "fiction-calibration-2.md"):
        pieces.update(split((HERE / "samples" / name).read_text()))
    workdir = tempfile.mkdtemp(prefix="house-")

    def one(k, judge):
        ex = "".join(
            f"\n<example decision=\"{'ACCEPT' if RATINGS[o] == 'yes' else 'REJECT'}\""
            + (f" publisher_comment=\"{NOTES[o]}\"" if o in NOTES else "") + f">\n"
            f"{pieces[o].strip()}\n</example>\n" for o in sorted(RATINGS) if o != k)
        r = c.call(judge, FEWSHOT.format(general=GENERAL, examples=ex, piece=pieces[k].strip()),
                   "medium", workdir)
        m = re.search(r"DECISION:\s*(ACCEPT|REJECT)", r["text"])
        h = re.search(r"HOUSE:\s*(\d+)", r["text"])
        return {"decision": m.group(1) if m else None, "house": int(h.group(1)) if h else None,
                "why": r["text"], "cost": r["cost_usd"]}

    jobs = [(k, j) for k in sorted(pieces) for j in JUDGES]
    res = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        futs = {pool.submit(one, k, j): (k, j) for k, j in jobs}
        for f in as_completed(futs):
            res[futs[f]] = f.result()
    (HERE / "samples" / "house-style-loo.json").write_text(json.dumps(
        {f"{k}|{j}": v for (k, j), v in res.items()}, indent=2))
    print("piece | you | decision by judge (" + ", ".join(j.replace("claude-", "") for j in JUDGES)
          + ") | majority")
    agree = total = 0
    per = {j: [0, 0] for j in JUDGES}
    for k in sorted(pieces):
        ds = [res[(k, j)]["decision"] for j in JUDGES]
        maj = "yes" if sum(d == "ACCEPT" for d in ds) >= 2 else "no"
        you = RATINGS.get(k, "?")
        if you != "?":
            total += 1
            agree += maj == you
            for j, d in zip(JUDGES, ds):
                per[j][1] += 1
                per[j][0] += ("yes" if d == "ACCEPT" else "no") == you
        print(f"  {k}   | {you:3s} | {[d[:3] if d else None for d in ds]} | {maj}"
              + ("" if you == "?" else ("  MATCH" if maj == you else "  MISS")))
    print(f"\nMajority agrees with you on {agree} of {total} rated pieces (each predicted "
          "without seeing your decision on it).")
    for j, (a, n) in per.items():
        print(f"  {j.replace('claude-', '')} alone: {a} of {n}")
    print(f"mean cost per prediction: ${statistics.mean(v['cost'] for v in res.values()):.3f}")
    print("HOUSE LOO DONE")


def split(md):
    parts = re.split(r"\n## Piece ([A-Z])[^\n]*\n", md)
    return {parts[i]: parts[i + 1].split("\n---")[0] for i in range(1, len(parts), 2)}


def validate():
    pieces = {}
    for name in ("fiction-calibration.md", "fiction-calibration-2.md"):
        pieces.update(split((HERE / "samples" / name).read_text()))
    workdir = tempfile.mkdtemp(prefix="house-")
    jobs = [(k, j) for k in sorted(pieces) for j in JUDGES]
    res = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        futs = {pool.submit(score, pieces[k], j, workdir): (k, j) for k, j in jobs}
        for f in as_completed(futs):
            res[futs[f]] = f.result()
    (HERE / "samples" / "house-style-validation.json").write_text(json.dumps(
        {f"{k}|{j}": v for (k, j), v in res.items()}, indent=2))
    print("piece | you | house score by judge (" + ", ".join(j.replace("claude-", "") for j in JUDGES)
          + ") | mean | punchlines counted | predicted")
    agree = total = 0
    per_judge = {j: [0, 0] for j in JUDGES}
    for k in sorted(pieces):
        hs = [res[(k, j)]["house"] for j in JUDGES]
        ok = [h for h in hs if h is not None]
        mean = statistics.mean(ok) if ok else float("nan")
        pred = "yes" if mean >= ACCEPT_AT else "no"
        you = RATINGS.get(k, "?")
        if you in ("yes", "no"):
            total += 1
            agree += pred == you
            for j, h in zip(JUDGES, hs):
                if h is not None:
                    per_judge[j][1] += 1
                    per_judge[j][0] += ("yes" if h >= ACCEPT_AT else "no") == you
        pl = [res[(k, j)]["punchlines"] for j in JUDGES]
        print(f"  {k}   | {you:3s} | {hs} | {mean:.1f} | {pl} | {pred}"
              + ("" if you == "?" else ("  MATCH" if pred == you else "  MISS")))
    print(f"\nPanel mean agrees with you on {agree} of {total} rated pieces.")
    for j, (a, n) in per_judge.items():
        print(f"  {j.replace('claude-', '')} alone: {a} of {n}")
    print("Pieces marked ? are predictions for you to check.")
    print("HOUSE VALIDATION DONE")


def rescore():
    cats = {"story_writing", "story_guided", "long_fiction", "long_context_writing"}
    workdir = tempfile.mkdtemp(prefix="house-")
    files = {f: json.loads(f.read_text()) for f in sorted((HERE / "runs").glob("*/results.json"))}
    jobs = []
    for f, d in files.items():
        for key, rs in d.get("tasks", {}).items():
            if key.split("/")[0] not in cats:
                continue
            for r in rs:
                if r.get("text") and r.get("stop_reason") != "error":
                    hs = r.setdefault("house", {})
                    author = key.split("/")[2]
                    # One judge per piece keeps this cheap: Opus 5.5 matched the owner as
                    # often as the full panel did. Opus 5 stands in where Opus 5.5 wrote
                    # or edited the piece.
                    for j in ("claude-opus-5-5", "claude-opus-5"):
                        if j != author and j not in (r.get("authors") or []):
                            if j not in hs:
                                jobs.append((r, j))
                            break
    print(f"{len(jobs)} house-style scores to make", flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = {pool.submit(score, r["text"], j, workdir): (r, j) for r, j in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            r, j = futs[f]
            v = f.result()
            v.pop("verdict")
            r["house"][j] = v
            if i % 50 == 0 or i == len(jobs):
                for g, d in files.items():
                    g.write_text(json.dumps(d, indent=2))
                print(f"  [{i}/{len(jobs)}] saved", flush=True)
    print("HOUSE RESCORE DONE")


if __name__ == "__main__":
    if sys.argv[1:] == ["validate"]:
        validate()
    elif sys.argv[1:] == ["loo"]:
        loo()
    elif sys.argv[1:] == ["rescore"]:
        rescore()
    else:
        sys.exit(__doc__)
