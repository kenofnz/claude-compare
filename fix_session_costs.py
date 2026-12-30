"""One-off correction for results saved before 2026-12-30 19:00.

`claude -p --resume` reports the session's running total as total_cost_usd. The
continuing-session tests (ctx_test, mixed_test, orch_test) added those running totals
together, which overstated every cost. This rewrites the saved results so that each
stage holds its own cost and each session's total is what the session really cost.
Files already corrected (stages carry `session_total`) are left alone.

  python3 fix_session_costs.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fix_stages(stages):
    seen = 0.0
    for s in stages:
        total = s.get("cost") or 0.0
        s["session_total"] = total
        s["cost"] = max(0.0, total - seen) if total else 0.0
        seen = max(seen, total)
    return seen


for f in sorted((HERE / "runs").glob("*-context/context.json")) + sorted((HERE / "runs").glob("*-mixed/mixed.json")):
    d = json.loads(f.read_text())
    n = 0
    for r in d:
        if any("session_total" in s for s in r["stages"]):
            continue
        r["cost_before_correction"] = r["cost"]
        r["cost"] = fix_stages(r["stages"])
        if "cost_by_model" in r:
            by = {}
            for s in r["stages"]:
                for m, v in (s.get("by_model") or {}).items():
                    by[m] = max(by.get(m, 0), v)
            r["cost_by_model"] = by
        n += 1
    f.write_text(json.dumps(d, indent=2))
    print(f"{f.relative_to(HERE)}: corrected {n} of {len(d)} sessions")

# Orchestrator runs: region costs can be recovered (largest running total per region); the
# orchestrator's own per-round figures were not kept, so its cost is marked as an upper bound.
for f in sorted((HERE / "runs").glob("*-orch/orch.json")):
    if f.parent.name > "20261230-19":      # runs made after the tests were fixed are already right
        continue
    d = json.loads(f.read_text())
    n = 0
    for r in d:
        if r.get("variant") == "single" or "cost_before_correction" in r or not r.get("rounds"):
            continue
        if any("session_total" in v for e in r["rounds"] for v in e.get("replies", {}).values()):
            continue
        r["cost_before_correction"] = r["cost"]
        for reg in r["region_cost"]:
            r["region_cost"][reg] = max([e["replies"][reg]["cost"] for e in r["rounds"]
                                         if reg in e.get("replies", {})] or [0.0])
        r["orch_cost_is_upper_bound"] = True
        r["cost"] = r["orch_cost"] + sum(r["region_cost"].values())
        n += 1
    f.write_text(json.dumps(d, indent=2))
    print(f"{f.relative_to(HERE)}: corrected {n} of {len(d)} projects (orchestrator cost is an upper bound)")
