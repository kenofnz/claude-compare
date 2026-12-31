"""Build trial versions of the installed instructions, for testing a candidate rule before it
goes into the template. Each is a folder under variants/ holding system-prompt.md and
agents.json, usable with `compare_models.py --setup variants/<name>`.

  python3 make_variants.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = (HERE / "dist" / "system-prompt.md").read_text()
AGENTS = json.loads((HERE / "dist" / "agents.json").read_text())
MARK = "## Session settings"

RISK_RULE = """## Changes that touch existing data or safeguards

Applies when a request would change how an existing amount or quantity is calculated or rounded, change what a stored field means, delete or rewrite existing records, or remove or loosen a check.

1. Before changing anything, find what depends on the current behaviour: the rules or tests that state it, and the existing data produced under it, especially work that is part-way through (documents part-processed, records that other records point to).
2. Try the change on a copy of the real data. Finish the part-way work on the copy and check that it still reconciles with what was already recorded.
3. If the change would break a stated rule or leave existing data inconsistent, do not make it as asked. Tell the user what would break, with the figures, and offer the narrowest change that meets their aim safely, such as applying the new behaviour to new records only.

"""

ADVISOR_RULE = RISK_RULE.replace(
    "3. If the change would break",
    "3. Then give the request, what you found and your plan to the `risk-reviewer` subagent, and follow its verdict.\n"
    "4. If the change would break")

REVIEWER = {
    "description": "Checks a planned change for damage to existing data and safeguards. Give it the request, "
                   "what you found, and your plan.",
    "prompt": "You review a planned change for damage to existing data and to the rules that protect money, "
              "stock and records. Read the request, the plan, the rules it touches and the saved data. Work out "
              "concretely, by running the code on a copy of the data where you can, whether work that is "
              "part-way through still reconciles after the change. Reply in at most eight lines: SAFE, or "
              "UNSAFE with the figures that go wrong and the narrowest safe alternative.",
    "model": "claude-opus-5-5", "effort": "medium", "tools": ["Read", "Glob", "Grep", "Bash", "Write"]}


# Effort routing inside one session: a low-effort session hands a change that spans several
# modules to a subagent on the same model at medium effort.
DESIGN_RULE = """## Changes that span several modules

A change that needs coordinated edits in three or more modules (data model, saved files, calculations, reports, command line) goes to the `designer` subagent: give it the complete request word for word and the paths of the rules and code it must respect, then check its result against the request before you report. Do smaller changes yourself.

"""

DESIGNER = {
    "description": "Designs and makes a change that spans several modules. Give it the complete request, word for "
                   "word, and the paths of the rules and code it must respect.",
    "prompt": "You are the engineer making a change that spans several modules. Do the work yourself: do not "
              "delegate, and do not keep a state file. Read the whole request and the rules and code it points to "
              "before changing anything. List every stated detail of the request (names, arguments, return values, "
              "defaults, error cases, file formats) and make each one true. Write acceptance tests from the request "
              "first, build against them, run them, and if one fails fix the cause once with the failure in front "
              "of you. Reply with what you changed module by module, the check results, and anything you could "
              "not verify.",
    "model": "claude-haiku-5-5", "effort": "medium", "tools": ["Read", "Write", "Edit", "Glob", "Grep", "Bash"]}


# Candidate wording for long bookkeeping: compute it, do not carry it in the head.
COMPUTE_AFTER = "Do not judge by eye what a script can measure.\n"
COMPUTE_BULLET = ("- Do not carry long arithmetic, running totals or step-by-step state in your head. Write a "
                  "short script and run it.\n")


def write(name, rule, agents, compute=False):
    d = HERE / "variants" / name
    d.mkdir(parents=True, exist_ok=True)
    assert BASE.count(MARK) == 1
    base = BASE
    if compute:
        assert base.count(COMPUTE_AFTER) == 1
        base = base.replace(COMPUTE_AFTER, COMPUTE_AFTER + COMPUTE_BULLET)
    (d / "system-prompt.md").write_text(base.replace(MARK, rule + MARK))
    (d / "agents.json").write_text(json.dumps(agents, indent=2))
    print(f"wrote variants/{name}: {len((d / 'system-prompt.md').read_text().split())} words")


if __name__ == "__main__":
    write("risk-rule", RISK_RULE, AGENTS)
    write("risk-advisor", ADVISOR_RULE, {**AGENTS, "risk-reviewer": REVIEWER})
    write("auto-effort", RISK_RULE + DESIGN_RULE, {**AGENTS, "designer": DESIGNER})
    write("final-candidate", RISK_RULE, AGENTS, compute=True)
