"""Turn the test results into routing decisions.

  python3 analyze.py        # reads runs/summary.json, writes prompt/routing.json and
                            # runs/analysis.md

For each kind of work it pools the relevant test categories and, for every model at every
effort level, works out:
  rate               share of attempts that succeeded (all hidden checks, or the quality bar)
  cost per attempt   reported cost at API rates, used as the stand-in for plan usage
  cost per success   cost per attempt / rate: what a verified result costs if you simply
                     retry the same model until it works

It then picks, per kind of work:
  first rung    the model and effort with the lowest cost per success
  strong rung   the cheapest model and effort among those with the best observed rate
  ladder cost   first-rung attempt + (chance it fails) x strong-rung cost per success
and recommends the ladder only when it beats the best single choice.

Effort levels are not compared with each other across models; each model is entered at
whichever of its own levels works out cheapest.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EFFORTS = ["low", "medium", "high"]
# kind of work -> (label, test categories pooled, how success is verified)
WORK = {
    "routine_coding": ("Routine coding (single functions and classes)",
                       ["coding", "coding_hard"], "run the tests"),
    "multi_file_build": ("Multi-file build from a clear spec", ["build_shell"], "run the tests"),
    "complex_build": ("Complex build or multi-system integration",
                      ["integration", "sql_engine"], "run the tests"),
    "design": ("Architecture design and design review", ["architecture"], "review against a checklist"),
    "reasoning": ("Reasoning and calculation", ["reasoning"], "check the answer"),
    "research": ("Research with web search", ["research"], "check the sources"),
    "technical_writing": ("Technical writing", ["quality"], "review"),
    "fiction": ("Fiction scenes and short stories", ["story_writing"], "prose review against the quality bar"),
    "roleplay": ("Roleplay replies", ["roleplay"], "prose review against the quality bar"),
    "long_fiction": ("Long-running fiction (chapters in an ongoing story)",
                     ["long_fiction", "long_context_writing"], "continuity and prose review"),
    "story_recall": ("Recalling facts from a long story", ["story_reading", "long_context"], "check the answer"),
}
MIN_FIRST_RUNG_RATE = 0.5   # a first rung that fails more often than not is not worth trying
QUALITY_SLACK = 0.5         # judged work: first rung must score within this of the best
ACCURACY_SLACK = 1.0        # and follow the brief within this of the best


def pooled(summary, model, effort, cats):
    """Pool categories: total successes, attempts and cost for one model at one effort."""
    k = n = pieces = 0
    cost = tok = score = acc = 0.0
    design = []
    for c in cats:
        x = summary.get(effort, {}).get(model, {}).get(c)
        if not x:
            return None  # only compare on complete evidence
        if x["kind"] == "objective":
            attempts, succ, units = x["attempts"], x["k"], x["n"]
            # multi-check tasks: count a check as a unit of success
            k += succ
            n += units
            cost += x["cost_per_attempt"] * attempts
            tok += x["tok_per_attempt"] * attempts
            if x.get("design_score") is not None:
                design.append(x["design_score"])
        else:
            k += x["usable"]
            n += x["n"]
            cost += x["cost_per_attempt"] * x["n"]
            tok += x["tok_per_attempt"] * x["n"]
            pieces += x["n"]
            score += x["score"] * x["n"]
            acc += x["accuracy"] * x["n"]
    if not n:
        return None
    return {"model": model, "effort": effort, "k": k, "n": n, "rate": k / n,
            "cost_total": cost, "tok_total": tok,
            "score": score / pieces if pieces == n and pieces else None,
            "accuracy": acc / pieces if pieces == n and pieces else None,
            "design_score": sum(design) / len(design) if design else None}


def main():
    summary = json.loads((HERE / "runs" / "summary.json").read_text())
    models = []
    for e in EFFORTS:
        models += [m for m in summary.get(e, {}) if m not in models]
    routing, lines = {}, ["# Analysis: cheapest route to a verified result, per kind of work\n",
                          "Cost is the cost Claude Code reports at API rates, used as a stand-in "
                          "for plan usage. Each model is shown at its own cheapest effort level.\n"]
    for key, (label, cats, verify) in WORK.items():
        rows = []
        for m in models:
            best = None
            for e in EFFORTS:
                p = pooled(summary, m, e, cats)
                if not p:
                    continue
                # cost per unit of success: total cost / successes (retry-until-success cost)
                p["cost_per_success"] = p["cost_total"] / p["k"] if p["k"] else None
                p["cost_per_unit"] = p["cost_total"] / p["n"]
                if p["score"] is not None:
                    # judged work: enter each model at the effort where it scored best
                    if best is None or (p["score"], -p["cost_per_unit"]) > (
                            best["score"], -best["cost_per_unit"]):
                        best = p
                elif p["cost_per_success"] is not None and (
                        best is None or p["cost_per_success"] < best["cost_per_success"]):
                    best = p
            if best:
                rows.append(best)
        if not rows:
            continue
        judged = rows[0]["score"] is not None

        def describe(r):
            if judged:
                return (f"panel score {r['score']:.1f}/10 overall, {r['accuracy']:.1f} for "
                        f"following the brief, {r['k']}/{r['n']} at professional quality, "
                        f"${r['cost_per_unit']:.4f} per piece")
            return (f"{r['k']}/{r['n']} succeeded, ${r['cost_per_success']:.4f} per success")

        ladder = None
        if judged:
            # Quality first: among models within QUALITY_SLACK of the best overall score and
            # ACCURACY_SLACK of the best brief-following score, the cheapest is the first
            # rung; the best scorer is the strong rung.
            top = max(r["score"] for r in rows)
            top_acc = max(r["accuracy"] for r in rows)
            ok = [r for r in rows if r["score"] >= top - QUALITY_SLACK
                  and r["accuracy"] >= top_acc - ACCURACY_SLACK] or rows
            first = min(ok, key=lambda r: r["cost_per_unit"])
            strong = max(rows, key=lambda r: (r["score"], -r["cost_per_unit"]))
            rows.sort(key=lambda r: -r["score"])
            escalate = strong["model"] != first["model"]
        else:
            rows.sort(key=lambda r: r["cost_per_success"])
            top_rate = max(r["rate"] for r in rows)
            first = next((r for r in rows if r["rate"] >= MIN_FIRST_RUNG_RATE), rows[0])
            strong = min((r for r in rows if r["rate"] == top_rate),
                         key=lambda r: r["cost_per_success"])
            if strong["model"] != first["model"] and first["rate"] < 1:
                ladder = first["cost_per_unit"] + (1 - first["rate"]) * strong["cost_per_success"]
            escalate = first["rate"] < 1 and strong["model"] != first["model"]
        keys = ("model", "effort", "k", "n", "rate", "cost_per_success", "cost_per_unit",
                "score", "accuracy", "design_score")
        routing[key] = {
            "label": label, "categories": cats, "verify": verify, "judged": judged,
            "first": {**{k: first[k] for k in keys}, "summary": describe(first)},
            "strong": {**{k: strong[k] for k in keys}, "summary": describe(strong)},
            "escalate": bool(escalate), "ladder_cost_per_success": ladder,
            "candidates": [{k: r[k] for k in keys} for r in rows],
        }
        lines.append(f"\n## {label}\n")
        lines.append(f"Pooled from: {', '.join(cats)}. Verified by: {verify}.\n")
        if judged:
            lines.append("| model | best effort | overall /10 | follows brief /10 | "
                         "professional quality | cost per piece |")
            lines.append("|---|---|---:|---:|---:|---:|")
            for r in rows:
                lines.append(f"| {r['model'].replace('claude-', '')} | {r['effort']} | "
                             f"{r['score']:.1f} | {r['accuracy']:.1f} | {r['k']}/{r['n']} | "
                             f"${r['cost_per_unit']:.4f} |")
        else:
            lines.append("| model | best effort | succeeded | rate | cost per success |")
            lines.append("|---|---|---:|---:|---:|")
            for r in rows:
                lines.append(f"| {r['model'].replace('claude-', '')} | {r['effort']} | "
                             f"{r['k']}/{r['n']} | {r['rate'] * 100:.0f}% | "
                             f"${r['cost_per_success']:.4f} |")
        lines.append(f"\nFirst rung: **{first['model']} at {first['effort']}** ({describe(first)}). "
                     f"Strong rung: **{strong['model']} at {strong['effort']}** ({describe(strong)})."
                     + (f" Expected ladder cost ${ladder:.4f} per success." if ladder else ""))
    (HERE / "prompt").mkdir(exist_ok=True)
    (HERE / "prompt" / "routing.json").write_text(json.dumps(routing, indent=2))
    (HERE / "runs" / "analysis.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
