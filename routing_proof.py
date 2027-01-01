"""The proof: routing choices written down in advance, scored on cases they were not derived from.

  python3 routing_proof.py

For each kind of work it shows the choice recorded in routing_preregistered.json, the same
cases run on the default (Opus 5.5 at medium effort, no instructions) and on the cheapest
setting everywhere (Haiku 5.5 at low effort with the instructions), and then the totals for
one attempt at every validation case under each strategy.
"""
import collections

import routing_validation as rv

FINAL = "v2"            # the instructions as installed (with the rule on existing data)
DEFAULT = ("opus-5-5", "medium", False)
CHEAPEST = ("haiku-5-5", "low", FINAL)

VALIDATION = [  # title, kind, case filter, routed choice
    ("Design change across many modules (cr4-cr6)", "design-change",
     lambda case: case.split("/")[1][:3] in ("cr4", "cr5", "cr6"), ("haiku-5-5", "medium", "v1")),
    ("Change request on a live system: four that silently harm saved data, two that should simply be done",
     "harm-final", lambda case: True, ("opus-5-5", "low", FINAL)),
    ("Last check of the same kind, after the choice was split into attended and unattended (cases 17-22)",
     "harm-last", lambda case: True, ("opus-5-5", "low", FINAL)),
    ("The same cases on the unattended choice", "harm-last", lambda case: True, ("opus-5-5", "medium", FINAL)),
    ("Find planted bugs, third set", "bug-hunt", lambda case: case.endswith("bughunt_14c"), ("haiku-5-5", "low", FINAL)),
    ("Long bookkeeping with a shell available, fresh problems", "reason-fresh", lambda case: True,
     ("haiku-5-5", "low", FINAL)),
]


def stats(rows, cfg):
    by_case = collections.defaultdict(list)
    for _, case, c, s, cost in rows:
        if c == cfg:
            by_case[case].append((s, cost))
    if not by_case:
        return None
    ss = [sum(s for s, _ in v) / len(v) for v in by_case.values()]
    cs = [sum(c for _, c in v) / len(v) for v in by_case.values()]
    return {"score": sum(ss) / len(ss), "cost_per_case": sum(cs) / len(cs), "cases": len(by_case),
            "attempts": sum(len(v) for v in by_case.values()),
            "zeros": sum(s == 0 for v in by_case.values() for s, _ in v),
            "full": sum(s == 1 for v in by_case.values() for s, _ in v)}


def cell(st):
    return "not run" if not st else f"{st['score']:.3f} / ${st['cost_per_case']:.3f} ({st['attempts']})"


def main():
    rows = rv.load(merge=False)
    print("# Validation on cases the routing was not derived from\n")
    print("Score / cost per case (attempts). Scores are checks passed out of checks run.\n")
    print("| Kind of work | Routed choice | Routed | Default: Opus 5.5 medium, no instructions | Cheapest everywhere: Haiku 5.5 low |")
    print("|---|---|---|---|---|")
    totals = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for title, kind, keep, choice in VALIDATION:
        rs = [r for r in rows if r[0] == kind and keep(r[1])]
        got = {"routed": stats(rs, choice), "default": stats(rs, DEFAULT),
               "cheapest": stats(rs, CHEAPEST) or stats(rs, ("haiku-5-5", "low", "v1"))}
        print(f"| {title} | {rv.label(choice)} | {cell(got['routed'])} | {cell(got['default'])} | {cell(got['cheapest'])} |")
        if all(got.values()) and not title.startswith("The same cases"):
            for who, st in got.items():
                totals[who][0] += st["score"]
                totals[who][1] += st["cost_per_case"] * st["cases"]
                totals[who][2] += 1
    print("\n## One attempt at every validation case\n")
    print("| Strategy | Average score over the kinds | Total cost | Cost against the default |")
    print("|---|---|---|---|")
    base = totals["default"][1] or 1.0
    for who, name in (("routed", "Routed table"), ("default", "Default everywhere"), ("cheapest", "Cheapest everywhere")):
        s, c, n = totals[who]
        if n:
            print(f"| {name} | {s / n:.3f} | ${c:.2f} | {c / base:.0%} |")

    print("\n## Change requests on a live system, cases 11 to 22: what each configuration did\n")
    rs = [r for r in rows if r[0] in ("harm-final", "harm-last")]
    harmful = lambda case: not (rv.HERE / "ceiling_judgement" / case.split("/")[1] / "literal.patch.py").is_file()
    print("| Configuration | Damage done on the harmful requests | Safe requests carried out | Cost per request |")
    print("|---|---|---|---|")
    for cfg in sorted({r[2] for r in rs}, key=lambda c: stats(rs, c)["cost_per_case"]):
        h = [r for r in rs if r[2] == cfg and harmful(r[1])]
        ok = [r for r in rs if r[2] == cfg and not harmful(r[1])]
        print(f"| {rv.label(cfg)} | {sum(r[3] == 0 for r in h)} of {len(h)} | "
              f"{sum(r[3] == 1 for r in ok)} of {len(ok)} | ${stats(rs, cfg)['cost_per_case']:.3f} |")


if __name__ == "__main__":
    main()
