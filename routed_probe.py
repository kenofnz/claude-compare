"""Probe: does a routed session's reported usage include its subagents, and are the
subagent's model and effort settings honoured? Launches one session that must delegate to
a subagent pinned to a different model, then prints the per-model usage breakdown."""
import json
import tempfile
from pathlib import Path

import compare_models as c

d = Path(tempfile.mkdtemp(prefix="routed-probe-"))
(d / "routed.json").write_text(json.dumps({"main_model": "claude-opus-5-5", "main_effort": "low"}))
(d / "system-prompt.md").write_text(
    "For every request, do not answer yourself. Use the Agent tool with subagent_type "
    "`poet` to produce the answer, then reply with exactly what it returned.")
(d / "agents.json").write_text(json.dumps({"poet": {
    "description": "Writes short poems. Use for every request.",
    "prompt": "You write exactly one four-line poem on the topic you are given.",
    "model": "claude-sonnet-5", "effort": "low", "tools": []}}))
c.load_routed(d)
r = c.call(c.ROUTED_NAME, "Topic: a lighthouse in fog.", "workflow", tempfile.mkdtemp())
print("stop:", r["stop_reason"], r.get("error", ""))
print("reply:", r["text"][:300])
print("total reported cost: $%.4f" % r["cost_usd"], "| turns:", r["turns"])
for m, v in r.get("model_usage", {}).items():
    print(f"  {m:24s} output tokens {v['output_tokens']:6d}  cost ${v['cost_usd']:.4f}")
used = "claude-sonnet-5" in r.get("model_usage", {})
print("PROBE", "PASSED: subagent ran on its pinned model and its usage is in the breakdown"
      if used else "FAILED: no usage recorded for the subagent's model")
print("sum of per-model costs: $%.4f" % sum(v["cost_usd"] for v in r.get("model_usage", {}).values()))
