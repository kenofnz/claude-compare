"""Measured prose checks for the fiction and roleplay outputs. No model calls.

  python3 prose_metrics.py      # writes runs/prose_metrics.json and prints tables

Per piece:
  repeat3      share of three-word phrases that occur more than once in the piece
  sent_cv      variation in sentence length (standard deviation / mean); higher is more varied
  opener       share of sentences that begin with the piece's most common opening word
  stock        stock-phrase hits per 1,000 words (list below)
Across a model's attempts at the same prompt:
  sameness     mean overlap (Jaccard) of four-word phrases between attempts; higher means
               the model produces more of the same text when asked again
  same_open    share of attempt pairs that begin with the same five words
"""
import itertools
import json
import re
import statistics
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs"
CATS = ["story_writing", "story_guided", "roleplay", "roleplay_session", "long_fiction",
        "long_context_writing"]
EFFORTS = ["low", "medium", "high", "workflow"]

# Phrases and constructions that recur in machine-written fiction.
STOCK = [
    r"a testament to", r"tapestry", r"couldn'?t help but", r"could not help but",
    r"breath (?:s?he|they|i) (?:didn'?t|did not|hadn'?t|had not) (?:know|realis|realiz)",
    r"shivers? (?:down|up|ran)", r"sent a (?:shiver|chill)", r"eyes widen", r"heart (?:pound|rac|hammer|skipp)",
    r"the air (?:was|is|hung|felt|grew) (?:thick|heavy|charged)", r"hung (?:heavy )?in the air",
    r"little did", r"in that moment", r"something (?:shifted|changed) (?:in|between|inside)",
    r"for the first time in", r"a mix(?:ture)? of", r"barely (?:above )?a whisper",
    r"(?:voice|words) (?:barely|scarcely) (?:above|more than)", r"a sense of", r"palpable",
    r"unspoken", r"weight of", r"the kind of \w+ that", r"somewhere between", r"as if the \w+ itself",
    r"steel(?:ed|ing)? (?:him|her|them|my)sel", r"let out a (?:long |slow |shaky )?breath",
    r"a (?:ghost|hint|flicker) of a smile", r"smile (?:tugg|play|ghost)", r"knuckles? (?:white|whiten)",
    r"\bnot (?:just|merely|only) \w+[^.]{0,40}\bbut\b", r"it wasn'?t \w+[^.]{0,30}it was",
    r"it is not \w+[^.]{0,30}it is", r"the silence (?:stretch|that follow|hung|was)",
    r"and yet", r"somehow", r"the world (?:narrow|fell away|seemed to)", r"time (?:seemed to|stood)",
    r"\belara\b", r"\blyra\b", r"\bkael\b", r"\bthorne\b", r"\bwhisper(?:ed|s)? of\b",
]
STOCK_RE = [re.compile(p, re.I) for p in STOCK]


def words(text):
    return re.findall(r"[a-z']+", text.lower())


def piece_metrics(text):
    w = words(text)
    if len(w) < 30:
        return None
    tri = list(zip(w, w[1:], w[2:]))
    counts = {}
    for t in tri:
        counts[t] = counts.get(t, 0) + 1
    repeat3 = sum(c for c in counts.values() if c > 1) / len(tri)
    sents = [s for s in re.split(r"(?<=[.!?])[\"'\u201d\u2019]?\s+", text.strip()) if words(s)]
    lens = [len(words(s)) for s in sents]
    cv = statistics.pstdev(lens) / statistics.mean(lens) if len(lens) > 1 else 0.0
    openers = [words(s)[0] for s in sents]
    opener = max(openers.count(o) for o in set(openers)) / len(openers)
    stock = sum(len(r.findall(text)) for r in STOCK_RE) / len(w) * 1000
    return {"words": len(w), "repeat3": repeat3, "sent_cv": cv, "opener": opener, "stock": stock}


def grams4(text):
    w = words(text)
    return set(zip(w, w[1:], w[2:], w[3:]))


def main():
    pieces = {}  # (effort, cat, model, task) -> [text]
    for f in sorted(RUNS.glob("*/results.json")):
        d = json.loads(f.read_text())
        if d.get("effort") not in EFFORTS:
            continue
        for key, rs in d.get("tasks", {}).items():
            cat, task, model = key.split("/")
            if cat in CATS:
                pieces.setdefault((d["effort"], cat, model, task), []).extend(
                    r.get("replies_text") or r["text"] for r in rs
                    if r.get("text") and r.get("stop_reason") != "error")
    out = {}
    for (effort, cat, model, task), texts in pieces.items():
        ms = [m for m in map(piece_metrics, texts) if m]
        if not ms:
            continue
        agg = out.setdefault(effort, {}).setdefault(cat, {}).setdefault(
            model, {"pieces": 0, "repeat3": [], "sent_cv": [], "opener": [], "stock": [],
                    "sameness": [], "same_open": []})
        agg["pieces"] += len(ms)
        for k in ("repeat3", "sent_cv", "opener", "stock"):
            agg[k] += [m[k] for m in ms]
        for a, b in itertools.combinations(texts, 2):
            ga, gb = grams4(a), grams4(b)
            if ga and gb:
                agg["sameness"].append(len(ga & gb) / len(ga | gb))
                agg["same_open"].append(float(words(a)[:5] == words(b)[:5]))
    result = {e: {c: {m: {k: (statistics.mean(v) if isinstance(v, list) and v else
                              (None if isinstance(v, list) else v))
                          for k, v in a.items()}
                      for m, a in ms.items()} for c, ms in cs.items()}
              for e, cs in out.items()}
    (RUNS / "prose_metrics.json").write_text(json.dumps(result, indent=2))
    for effort in [e for e in EFFORTS if e in result]:
        for cat in [c for c in CATS if c in result[effort]]:
            print(f"\n## {cat}, effort {effort}\n")
            print("| model | pieces | repeated 3-word phrases | sentence-length variation | "
                  "top opener share | stock phrases /1k words | sameness across attempts | "
                  "same opening |")
            print("|---|---:|---:|---:|---:|---:|---:|---:|")
            for model, a in result[effort][cat].items():
                f = lambda k, pct=False: ("n/a" if a[k] is None else
                                          f"{a[k] * 100:.1f}%" if pct else f"{a[k]:.2f}")
                print(f"| {model} | {a['pieces']} | {f('repeat3', True)} | {f('sent_cv')} | "
                      f"{f('opener', True)} | {f('stock')} | {f('sameness', True)} | "
                      f"{f('same_open', True)} |")


if __name__ == "__main__":
    main()
