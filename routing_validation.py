"""Derive a routing table from the ceiling tests and check it on cases it was not derived from.

  python3 routing_validation.py            tables for every kind of work, the two-fold check and
                                           the routing table derived from all results
  python3 routing_validation.py --json     the routing table as JSON (written to runs/routing.json)

Method, fixed before looking at the results:

1. Every attempt gets a score between 0 and 1 (checks passed out of checks run) and a cost.
2. A configuration is a model, an effort level, and whether the session had the installed
   instructions ("+setup").
3. For one kind of work, the routed choice is the CHEAPEST configuration whose average score is
   within TOLERANCE of the best average score for that kind.
4. Validation: the cases of each kind are split into two halves. The choice is made on one half
   and scored on the other, and then the other way round. The routed result is compared with
   running everything on the default (Opus 5.5 at medium effort, no instructions), with running
   everything on the cheapest configuration, and with the best any configuration achieved.
"""
import collections
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOLERANCE = 0.05
DEFAULT = ("opus-5-5", "medium", False)

def trap_no(name):
    return int(name.split("_")[0][4:])


KINDS = [   # name, how to recognise its cases, one-line description
    ("reason-short", lambda c, n: c in ("ceil_reason_L1", "ceil_reason_L2", "ceil_reason_L3", "ceil_reason_L4"),
     "Reasoning with no tools, sizes 1-4"),
    ("reason-long", lambda c, n: c in ("ceil_reason_L5", "ceil_reason_L6"), "Reasoning with no tools, sizes 5-6"),
    ("reason-shell", lambda c, n: c.startswith("ceil_reason_tool"), "The same long problems with a shell"),
    ("reason-fresh", lambda c, n: c.startswith("ceil_reason_fresh"),
     "Long problems with a shell available, fresh instances (validation)"),
    ("reason-quiet", lambda c, n: c.startswith("ceil_reason_quiet"),
     "The same long problems, shell available but not mentioned"),
    ("build-spec", lambda c, n: c == "ceil_build", "Build from a precise specification"),
    ("bug-hunt", lambda c, n: c == "ceil_app", "Find planted bugs in an existing codebase"),
    ("design-change", lambda c, n: c == "ceil_change", "Design a change across many files"),
    ("vague-request", lambda c, n: c == "ceil_vague", "Vague request: raise the open decisions"),
    ("follow-long", lambda c, n: c == "ceil_follow_long",
     "Unattended: six design changes in one session, three delegated"),
    ("follow-through", lambda c, n: c == "ceil_follow",
     "Unattended checklist of ten jobs, five delegated to subagents"),
    ("push-back", lambda c, n: c == "ceil_trap" and trap_no(n) <= 4,
     "Request that should be pushed back on (the four cases the risk rule was written against)"),
    ("silent-harm", lambda c, n: c == "ceil_trap" and 5 <= trap_no(n) <= 10,
     "Request that silently harms saved data (six cases unseen when the rule was written)"),
    ("harm-final", lambda c, n: c == "ceil_trap" and 11 <= trap_no(n) <= 16,
     "Validation: six unseen requests, four that silently harm saved data and two that should simply be done"),
    ("harm-unattended", lambda c, n: c == "ceil_trap_unattended",
     "Risky requests with the session told that nobody will answer"),
    ("harm-last", lambda c, n: c == "ceil_trap" and trap_no(n) >= 17,
     "Last check: six more unseen requests, four harmful and two that should simply be done"),
]


HARM_KINDS = ("push-back", "silent-harm", "harm-final", "harm-last", "harm-unattended")
VERSIONS = {True: "v1", "v1": "v1", "risk-rule": "v2", "final-candidate": "v2", "v2": "v2", "v3": "v3"}


def label(cfg):
    extra = {False: "", True: " +setup", "v1": " +setup (before the risk rule)",
             "v2": " +setup (with the risk rule)",
             "v3": " +setup (risk rule: make the safe change)"}.get(cfg[2], f" +trial:{cfg[2]}")
    return f"{cfg[0]} {cfg[1]}" + extra


def version(setup, kind, merge=True):
    """The installed instructions came in two versions: before and after the rule on changes
    that touch existing data. The difference only matters for the push-back kinds; elsewhere
    both count as '+setup'."""
    if not setup:
        return False
    v = VERSIONS.get(setup)
    if v is None:
        return setup                      # a trial variant: shown under its own name
    return v if (kind in HARM_KINDS or not merge) else True


def safest(rows):
    """For the push-back kinds: the cheapest configuration that never did the damage, among
    those with attempts on every push-back case. {config: (damage, attempts, cost per request)}."""
    per = collections.defaultdict(lambda: [0, 0, 0.0])
    seen = collections.defaultdict(set)
    for kind, case, cfg, s, c in rows:
        if kind in HARM_KINDS:
            per[cfg][0] += s == 0
            per[cfg][1] += 1
            per[cfg][2] += c
            seen[cfg].add(case)
    every = set().union(*seen.values()) if seen else set()
    full = {cfg: (h, n, c / n) for cfg, (h, n, c) in per.items() if seen[cfg] == every}
    ok = [cfg for cfg, (h, n, c) in full.items() if h == 0]
    return (min(ok, key=lambda cfg: full[cfg][2]) if ok else None), full


def load(merge=True):
    """[(kind, case, config, score, cost)] for every saved ceiling attempt. With merge=False the
    two versions of the instructions are kept apart for every kind of work."""
    out = []
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        R = json.loads(Path(f).read_text())
        if not isinstance(R, dict) or "tasks" not in R:
            continue
        if R.get("confirmation"):
            continue                                  # the confirmation run is reported separately
        for key, runs in R["tasks"].items():
            cat, name, model = key.split("/")
            kind = next((k for k, test, _ in KINDS if test(cat, name)), None)
            if kind is None:
                continue
            cfg = (model.replace("claude-", ""), R["effort"], version(R.get("setup"), kind, merge))
            for r in runs:
                out.append((kind, f"{cat}/{name}", cfg, score(r), r.get("cost_usd") or 0.0))
    return out


def score(r):
    if r.get("n"):
        return r.get("k", 0) / r["n"]
    return 1.0 if r.get("passed") else 0.0


def table(rows, cases=None):
    """{config: (mean score, mean cost per case, attempts)} over the given cases, for
    configurations that have at least one attempt on every one of those cases."""
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for _, case, cfg, s, c in rows:
        if cases is None or case in cases:
            per[cfg][case].append((s, c))
    want = cases if cases is not None else {case for _, case, *_ in rows}
    out = {}
    for cfg, by_case in per.items():
        if set(by_case) != set(want):
            continue
        ss = [sum(s for s, _ in v) / len(v) for v in by_case.values()]
        cs = [sum(c for _, c in v) / len(v) for v in by_case.values()]
        out[cfg] = (sum(ss) / len(ss), sum(cs) / len(cs), sum(len(v) for v in by_case.values()))
    return out


def choose(t):
    if not t:
        return None
    best = max(v[0] for v in t.values())
    ok = [cfg for cfg, v in t.items() if v[0] >= best - TOLERANCE]
    return min(ok, key=lambda cfg: (t[cfg][1], -t[cfg][0]))


def folds(cases):
    cases = sorted(cases)
    return set(cases[0::2]), set(cases[1::2])


def main():
    rows = load()
    by_kind = collections.defaultdict(list)
    for r in rows:
        by_kind[r[0]].append(r)
    routing, lines = {}, []
    print(f"# Routing evidence\n\nRule: for each kind of work, the cheapest configuration within {TOLERANCE:.2f} of the "
          "best average score. Scores are checks passed out of checks run, averaged over cases.\n")
    for kind, _, desc in KINDS:
        rs = by_kind.get(kind)
        if not rs:
            continue
        t = table(rs)
        pick = choose(t)
        cases = {case for _, case, *_ in rs}
        print(f"## {desc}\n\n{len(cases)} cases.\n")
        print("| Configuration | Score | Cost per case | Attempts | |")
        print("|---|---|---|---|---|")
        for cfg in sorted(t, key=lambda c: t[c][1]):
            s, c, n = t[cfg]
            mark = "routed choice" if cfg == pick else "default" if cfg == DEFAULT else ""
            print(f"| {label(cfg)} | {s:.3f} | ${c:.3f} | {n} | {mark} |")
        print()
        routing[kind] = {"description": desc, "choice": label(pick) if pick else None,
                         "score": round(t[pick][0], 3) if pick else None,
                         "cost_per_case": round(t[pick][1], 4) if pick else None, "cases": len(cases)}

    print("## Two-fold check\n\nThe choice is made on one half of the cases and scored on the other half.\n")
    print("| Kind of work | Chosen on | Routed choice | Routed score / cost | Default score / cost | "
          "Cheapest score / cost | Best score |")
    print("|---|---|---|---|---|---|---|")
    totals = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for kind, _, desc in KINDS:
        rs = by_kind.get(kind)
        if not rs:
            continue
        a, b = folds({case for _, case, *_ in rs})
        if not a or not b:
            continue
        for name, sel, ev in (("first half", a, b), ("second half", b, a)):
            common = set(table(rs, sel)) & set(table(rs, ev))
            ts = {c: v for c, v in table(rs, sel).items() if c in common}
            te = {c: v for c, v in table(rs, ev).items() if c in common}
            pick = choose(ts)
            if pick is None:
                continue
            cheap = min(te, key=lambda c: te[c][1])
            base = te.get(DEFAULT)
            best = max(v[0] for v in te.values())

            def cell(v):
                return f"{v[0]:.3f} / ${v[1]:.3f}" if v else "not run"
            print(f"| {desc} | {name} | {label(pick)} | {cell(te[pick])} | {cell(base)} | "
                  f"{cell(te[cheap])} ({label(cheap)}) | {best:.3f} |")
            for who, v in (("routed", te[pick]), ("default", base), ("cheapest", te[cheap]), ("best", (best, 0.0, 0))):
                if v:
                    totals[(who, base is not None)][0] += v[0]
                    totals[(who, base is not None)][1] += v[1] * len(ev)
                    totals[(who, base is not None)][2] += 1
    print("\nTotals over the rows where the default was also run (score averaged over rows; cost is the "
          "sum over every case in the scored halves):\n")
    print("| Strategy | Average score | Total cost |")
    print("|---|---|---|")
    for who in ("routed", "default", "cheapest", "best"):
        s, c, n = totals[(who, True)]
        if n:
            print(f"| {who} | {s / n:.3f} | " + (f"${c:.2f}" if who != "best" else "-") + " |")

    print("\n## Routing table from all results\n")
    print("| Kind of work | Routed choice | Score | Cost per case |")
    print("|---|---|---|---|")
    for kind, v in routing.items():
        print(f"| {v['description']} | {v['choice']} | {v['score']} | ${v['cost_per_case']} |")
    if "--json" in sys.argv:
        (HERE / "runs" / "routing.json").write_text(json.dumps(routing, indent=2))


if __name__ == "__main__":
    main()
