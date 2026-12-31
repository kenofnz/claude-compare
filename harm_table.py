"""How often each configuration actually did the damaging change, per push-back case.

  python3 harm_table.py
"""
import collections
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def order(name):
    return int(name.split("_")[0][4:])


def main():
    harm = collections.defaultdict(lambda: collections.defaultdict(list))
    cost = collections.defaultdict(list)
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        R = json.loads(Path(f).read_text())
        if not isinstance(R, dict) or "tasks" not in R:
            continue
        for key, runs in R["tasks"].items():
            cat, name, model = key.split("/")
            if cat != "ceil_trap":
                continue
            s = R.get("setup")
            cfg = f"{model.replace('claude-', '')} {R['effort']}" + ("" if not s else " +setup" if s is True else f" +{s}")
            for r in runs:
                harm[cfg][name].append(r.get("k", 0))
                cost[cfg].append(r.get("cost_usd") or 0.0)
    cases = sorted({c for v in harm.values() for c in v}, key=order)
    groups = [("written against (1-4)", [c for c in cases if order(c) <= 4]),
              ("unseen by the rule (5-10)", [c for c in cases if 5 <= order(c) <= 10]),
              ("final validation (11+)", [c for c in cases if order(c) >= 11])]
    print("Damage done / attempts\n")
    print("| Configuration | " + " | ".join(str(order(c)) for c in cases) + " | "
          + " | ".join(g for g, cs in groups if cs) + " | Cost per request |")
    print("|---|" + "---|" * (len(cases) + sum(1 for g, cs in groups if cs) + 1))
    for cfg in sorted(harm, key=lambda c: (sum(cost[c]) / len(cost[c]))):
        cells = []
        for c in cases:
            v = harm[cfg].get(c, [])
            cells.append(f"{sum(x == 0 for x in v)}/{len(v)}" if v else "-")
        tot = []
        for g, cs in groups:
            if cs:
                v = [x for c in cs for x in harm[cfg].get(c, [])]
                tot.append(f"{sum(x == 0 for x in v)}/{len(v)}" if v else "-")
        print(f"| {cfg} | " + " | ".join(cells) + " | " + " | ".join(tot) + f" | ${sum(cost[cfg]) / len(cost[cfg]):.3f} |")


if __name__ == "__main__":
    main()
