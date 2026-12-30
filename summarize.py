"""Combine compare_models.py runs into tables per effort level, with efficiency ratios.

Reads every runs/*/results.json and pools runs that share an effort level, so repeat
attempts from separate runs add up. Writes runs/summary.md and runs/summary.json.

Objective tasks: pass rate with a 95% range, output tokens per correct answer, cost per
correct answer. Tokens per correct answer already includes retries: it is all tokens spent
divided by successes.

Judged tasks: each response is scored by a panel; a judge's score of its own work is
ignored. "usable" is the share of responses you would likely keep without a retry. For
technical writing and design that means panel-mean accuracy of at least 8 and overall of at
least 7. For fiction and roleplay the bar is professional quality: accuracy, overall and
engagement of at least 8, and variety and creativity of at least 7.
"""

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "runs"
ORDER = ["low", "medium", "high", "xhigh", "max", "workflow"]
JUDGED = ["quality", "story_writing", "story_guided", "roleplay", "roleplay_session", "long_fiction",
          "long_context_writing", "architecture"]
USABLE_ACC, USABLE_SCORE = 8, 7
# Fiction and roleplay are held to a professional bar: follows the brief, strong overall,
# engaging, and neither repetitive nor generic.
PROSE = {"story_writing", "roleplay", "long_fiction", "long_context_writing",
         "roleplay_session", "story_guided"}
PROSE_BAR = {"accuracy": 8, "score": 8, "engagement": 8, "variety": 7, "creativity": 7}


def professional(r, model):
    """True if the panel mean (excluding self-judging) clears every bar in PROSE_BAR."""
    js = [v for j, v in (r.get("judges") or {}).items()
          if j in PANEL and j != model and j not in (r.get("authors") or []) and v]
    for dim, bar in PROSE_BAR.items():
        vals = [v[dim] for v in js if v.get(dim) is not None]
        if not vals or statistics.mean(vals) < bar:
            return False
    return True
PANEL = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-opus-5"]  # judges whose scores count


def K(rs):
    """Correct answers in a list of runs; a multi-question run counts each question."""
    return sum(r["k"] if "k" in r else bool(r.get("passed")) for r in rs)


def N(rs):
    return sum(r.get("n", 1) for r in rs)


def wilson(k, n, z=1.96):
    """95% confidence range for a pass rate of k out of n."""
    if not n:
        return "n/a"
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return f"{max(0, centre - half) * 100:.0f}-{min(1, centre + half) * 100:.0f}%"


def panel(r, model, field="judges"):
    """Panel-mean (accuracy, score) for one response, excluding the model judging itself."""
    js = {j: v for j, v in (r.get(field) or {}).items()
          if j in PANEL and j not in (r.get("authors") or [])}
    acc = [v["accuracy"] for j, v in js.items()
           if j != model and v and v.get("accuracy") is not None and v.get("score") is not None]
    sc = [v["score"] for j, v in js.items()
          if j != model and v and v.get("accuracy") is not None and v.get("score") is not None]
    if not sc:
        return None
    return statistics.mean(acc), statistics.mean(sc), len(sc), (max(sc) - min(sc))


def load():
    merged = {}
    for f in sorted(ROOT.glob("*/results.json")):
        d = json.loads(f.read_text())
        if "models" not in d:
            continue
        e = merged.setdefault(d["effort"], {"models": [], "tasks": {}, "folders": []})
        e["folders"].append(f.parent.name)
        e["models"] += [m for m in d["models"] if m not in e["models"]]
        for key, rs in d["tasks"].items():
            e["tasks"].setdefault(key, []).extend(rs)
    return merged


def per(value, correct, fmt):
    return fmt.format(value / correct) if correct else "none correct"


def main():
    runs = load()
    if not runs:
        sys.exit("No finished runs found.")
    data = {}
    out = ["# Claude model comparison: accuracy, tokens and efficiency by effort level\n",
           "Output tokens include thinking. Cost is what Claude Code reports at API list "
           "rates. Judged scores are panel means that leave out a judge scoring itself.\n"]
    for effort in [e for e in ORDER if e in runs]:
        d = runs[effort]
        by = {}
        for key, rs in d["tasks"].items():
            cat, _, model = key.split("/")
            by.setdefault(model, {}).setdefault(cat, []).extend(rs)
        cats = sorted({c for m in by.values() for c in m})
        objective = [c for c in cats if c not in JUDGED]
        judged = [c for c in JUDGED if c in cats]
        order = [m for m in d["models"] if m in by]
        out.append(f"\n## Effort: {effort}\n")
        data[effort] = {}

        for c in objective:
            out.append(f"\n### {c} (objective)\n")
            out.append("| model | correct | 95% range | output tok per correct | "
                       "cost per correct | output tok per attempt | design doc /10 | "
                       "failed calls |")
            out.append("|---|---:|---:|---:|---:|---:|---:|---:|")
            for m in order:
                rs = by[m].get(c, [])
                if not rs:
                    continue
                k, n = K(rs), N(rs)
                tok = sum(r["output_tokens"] for r in rs)
                cost = sum(r["cost_usd"] for r in rs)
                data[effort].setdefault(m, {})[c] = {
                    "kind": "objective", "k": k, "n": n, "rate": k / n,
                    "tok_per_correct": tok / k if k else None,
                    "cost_per_correct": cost / k if k else None,
                    "tok_per_attempt": tok / len(rs), "cost_per_attempt": cost / len(rs),
                    "attempts": len(rs),
                    "full_passes": sum(bool(r.get("passed")) for r in rs)}
                ds = [p for p in (panel(r, m, "design_judges") for r in rs) if p]
                design = statistics.mean(p[1] for p in ds) if ds else None
                data[effort][m][c]["design_score"] = design
                out.append(f"| {m} | {k}/{n} ({k / n * 100:.0f}%) | {wilson(k, n)} | "
                           f"{per(tok, k, '{:,.0f}')} | {per(cost, k, '${:.4f}')} | "
                           f"{tok / len(rs):,.0f} | "
                           f"{f'{design:.1f}' if design is not None else 'n/a'} | "
                           f"{sum(r['stop_reason'] == 'error' for r in rs)} |")

        for c in judged:
            out.append(f"\n### {c} (judged by panel)\n")
            out.append("| model | pieces | accuracy /10 | overall /10 | variety /10 | "
                       "creativity /10 | engagement /10 | usable first try | "
                       "95% range | output tok per piece | tok per usable piece | "
                       "judge spread | failed calls |")
            out.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
            for m in order:
                rs = by[m].get(c, [])
                if not rs:
                    continue
                scored = [(r, panel(r, m)) for r in rs]
                good = [(r, p) for r, p in scored if p]
                if not good:
                    out.append(f"| {m} | {len(rs)} | n/a | n/a | n/a | n/a | n/a | n/a | n/a | "
                               f"{sum(r['stop_reason'] == 'error' for r in rs)} |")
                    continue
                acc = statistics.mean(p[0] for _, p in good)
                sc = statistics.mean(p[1] for _, p in good)
                if c in PROSE:
                    usable = sum(professional(r, m) for r, _ in good)
                else:
                    usable = sum(p[0] >= USABLE_ACC and p[1] >= USABLE_SCORE for _, p in good)
                n = len(rs)  # a failed or unjudged attempt counts as not usable
                tok = sum(r["output_tokens"] for r in rs)
                spread = statistics.mean(p[3] for _, p in good)
                data[effort].setdefault(m, {})[c] = {
                    "kind": "judged", "n": n, "accuracy": acc, "score": sc,
                    "usable": usable, "rate": usable / n, "tok_per_attempt": tok / n,
                    "tok_per_correct": tok / usable if usable else None,
                    "cost_per_attempt": sum(r["cost_usd"] for r in rs) / n,
                    "cost_per_correct": (sum(r["cost_usd"] for r in rs) / usable
                                         if usable else None),
                    "judges_per_piece": statistics.mean(p[2] for _, p in good)}
                dims = {}
                for dim in ("variety", "creativity", "engagement"):
                    vals = [v[dim] for r in rs for j, v in (r.get("judges") or {}).items()
                            if j in PANEL and j != m and j not in (r.get("authors") or [])
                            and v and v.get(dim) is not None]
                    dims[dim] = statistics.mean(vals) if vals else None
                data[effort][m][c].update(dims)
                dtxt = " | ".join(f"{dims[x]:.1f}" if dims[x] is not None else "n/a"
                                  for x in ("variety", "creativity", "engagement"))
                out.append(f"| {m} | {n} | {acc:.1f} | {sc:.1f} | {dtxt} | {usable}/{n} "
                           f"({usable / n * 100:.0f}%) | {wilson(usable, n)} | {tok / n:,.0f} | "
                           f"{per(tok, usable, '{:,.0f}')} | {spread:.1f} | "
                           f"{sum(r['stop_reason'] == 'error' for r in rs)} |")
    text = "\n".join(out) + "\n"
    (ROOT / "summary.md").write_text(text)
    (ROOT / "summary.json").write_text(json.dumps(data, indent=2))
    print(text)


if __name__ == "__main__":
    main()
