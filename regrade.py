"""Repair runs without calling any model.

  python3 regrade.py                          # grade any ungraded coding_hard runs in results.json
  python3 regrade.py recover <run-folder> <effort>
        # rebuild results.json for a run that crashed before writing it, from the
        # saved raw call JSON, then grade it
"""
import json
import re
import sys
from pathlib import Path

import compare_models as c

RUNS = Path(__file__).resolve().parent / "runs"


def from_raw(data, model):
    u = data.get("usage") or {}
    served = c.served_models(data)
    r = {
        "text": data.get("result") or "",
        "input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                        + (u.get("cache_creation_input_tokens") or 0),
        "output_tokens": u.get("output_tokens") or 0,
        "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0,
        "web_searches": (u.get("server_tool_use") or {}).get("web_search_requests") or 0,
        "turns": data.get("num_turns") or 0,
        "cost_usd": data.get("total_cost_usd") or 0.0,
        "served_by": served,
        "session_id": data.get("session_id"),
        "stop_reason": data.get("subtype") or "unknown",
        "seconds": round((data.get("duration_ms") or 0) / 1000, 2),
    }
    if data.get("is_error"):
        r["stop_reason"], r["error"] = "error", r["text"][:300]
    elif not c.was_served_by(model, served):
        r["stop_reason"], r["error"] = "error", f"answered by {served} instead of {model}"
    return r


def grade(cat, name, r):
    t = c.TASKS[cat][name]
    if r["stop_reason"] == "error":
        r["passed"], r["note"] = False, r.get("error", "error")
    elif cat in ("coding", "coding_hard"):
        r["passed"], r["note"] = c.grade_coding(r["text"], t["tests"], t.get("forbid"))


def recover(folder, effort):
    d = RUNS / folder
    tasks, models = {}, []
    for f in sorted((d / "raw").glob("*.json")):
        m = re.fullmatch(r"([a-z_]+)-([a-z_0-9]+)-(claude-.+)-run(\d+)", f.stem)
        if not m:
            continue
        cat, name, model, _ = m.groups()
        data = json.loads(f.read_text())
        if not isinstance(data, dict):
            continue
        r = from_raw(data, model)
        grade(cat, name, r)
        tasks.setdefault(f"{cat}/{name}/{model}", []).append(r)
        if model not in models:
            models.append(model)
    models.sort(key=lambda x: c.MODELS.index(x) if x in c.MODELS else 99)
    out = {"effort": effort, "runs": max(len(v) for v in tasks.values()), "judge": None,
           "models": models, "preflight": {}, "tasks": tasks, "recovered": True}
    (d / "results.json").write_text(json.dumps(out, indent=2))
    n = sum(len(v) for v in tasks.values())
    print(f"{folder}: recovered {n} runs for {len(models)} models at effort {effort}")


def regrade_all():
    for f in sorted(RUNS.glob("*/results.json")):
        d = json.loads(f.read_text())
        changed = 0
        for key, rs in d.get("tasks", {}).items():
            cat, name, _ = key.split("/")
            for r in rs:
                if cat == "coding_hard" and "passed" not in r:
                    grade(cat, name, r)
                    changed += 1
        if changed:
            f.write_text(json.dumps(d, indent=2))
            print(f"{f.parent.name}: graded {changed} runs")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "recover":
        recover(sys.argv[2], sys.argv[3])
    else:
        regrade_all()
