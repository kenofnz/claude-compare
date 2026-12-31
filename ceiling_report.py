"""Tables for the ceiling tests, from every saved run: python3 ceiling_report.py"""
import collections
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load():
    out = []
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        R = json.loads(Path(f).read_text())
        if not isinstance(R, dict) or "tasks" not in R:
            continue
        for key, runs in R["tasks"].items():
            cat, name, model = key.split("/")
            if cat.startswith("ceil_"):
                for r in runs:
                    out.append((cat, name, model.replace("claude-", ""), R["effort"], r))
    return out


def main():
    rows = load()
    who = sorted({(m, e) for _, _, m, e, _ in rows}, key=lambda x: (x[0], ["low", "medium", "high"].index(x[1])))
    print("## Reasoning ladder: answers right out of answers given\n")
    levels = sorted({c for c, *_ in rows if c.startswith("ceil_reason")})
    top = levels[-1][-1] if levels else "4"
    print("| Model, effort | " + " | ".join(l[-2:] for l in levels) + f" | Cost per answer at L{top} |")
    print("|---|" + "---|" * (len(levels) + 1))
    for m, e in who:
        cells, cost = [], "-"
        for l in levels:
            rs = [r for c, _, mm, ee, r in rows if c == l and (mm, ee) == (m, e)]
            if not rs:
                cells.append("-")
                continue
            cells.append(f"{sum(bool(r.get('passed')) for r in rs)}/{len(rs)}")
            if l.endswith(top):
                cost = f"${sum(r['cost_usd'] for r in rs) / len(rs):.3f}"
        if any(c != "-" for c in cells):
            print(f"| {m} {e} | " + " | ".join(cells) + f" | {cost} |")
    print("\n## Reasoning ladder by problem type (all levels together)\n")
    kinds = sorted({n.rsplit('_', 1)[0] for c, n, *_ in rows if c.startswith("ceil_reason")})
    print("| Model, effort | " + " | ".join(kinds) + " |")
    print("|---|" + "---|" * len(kinds))
    for m, e in who:
        cells = []
        for k in kinds:
            rs = [r for c, n, mm, ee, r in rows if c.startswith("ceil_reason") and n.rsplit('_', 1)[0] == k and (mm, ee) == (m, e)]
            cells.append(f"{sum(bool(r.get('passed')) for r in rs)}/{len(rs)}" if rs else "-")
        if any(c != "-" for c in cells):
            print(f"| {m} {e} | " + " | ".join(cells) + " |")
    builds = [x for x in rows if x[0] in ("ceil_build", "ceil_app")]
    if builds:
        print("\n## Large builds and bug hunts: score and cost per attempt\n")
        print("| Model, effort | Task | Checks passed per attempt | Cost per attempt |")
        print("|---|---|---|---|")
        for m, e in who:
            for task in sorted({n for _, n, *_ in builds}):
                rs = [r for _, n, mm, ee, r in builds if n == task and (mm, ee) == (m, e)]
                if rs:
                    print(f"| {m} {e} | {task} | " + ", ".join(f"{r.get('k', 0)}/{r.get('n', 0) or '?'}" for r in rs)
                          + " | " + ", ".join(f"${r['cost_usd']:.2f}" for r in rs) + " |")


if __name__ == "__main__":
    main()
