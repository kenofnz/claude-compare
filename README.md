# claude-compare

A repeatable test of Claude models and ways of working, and the setup derived from it: which
model, effort and context window to start each kind of session on, and how a session should
work so that usage goes on results instead of retries.

Start with `dist/PLAYBOOK.md`. The evidence behind each routing choice, written so a project can
judge whether it applies to it, is `dist/ROUTING.md`; `dist/FIT-PROJECT.md` is a procedure a
session can follow inside a project to fit the settings to it (installed as `/fit-routing`).
To install the setup on a machine (macOS or Ubuntu):

```bash
./install.sh
```

## What is here

| Path | What it is |
|---|---|
| `dist/PLAYBOOK.md` | Session settings, starting text for roleplay sessions, and the evidence |
| `dist/ROUTING.md` | Which setting for which kind of work, every table behind it, what was written down in advance, what was not tested, and a checklist for a project |
| `dist/FIT-PROJECT.md`, `dist/commands/fit-routing.md` | The procedure a session follows to fit the settings to a project, and the same as a slash command |
| `dist/CLAUDE.md` | The instruction block `install.sh` puts into `~/.claude/CLAUDE.md` |
| `dist/agents/`, `dist/tools/` | The one subagent the results justify, and the media helper and the state hook |
| `dist/system-prompt.md`, `dist/sessions.json` | The same setup for a custom harness |
| `prompt/` | The templates and `policy.json`: edit these to change the way of working |
| `tools/mediakit.py` | Measures video and images with ffmpeg so a model only looks when it must |
| `tools/state_hook.py` | Gives each session its own state file back after `/clear` or compaction; test with `python3 tools/test_state_hook.py` |
| `charts.html`, `charts-setup.html` | Model results, and the recommended setup against alternatives |
| `runs/` | Graded results, summaries and every model response |

## The tests

All tests run through the Claude Code command line (`claude -p`) with your existing sign-in.
Answers are checked by hidden tests, exact answer keys, a reference tool (SQLite, Blender's
scene data) or, for writing, a panel of judge models that never score their own work.

| Script | What it tests |
|---|---|
| `compare_models.py` | One model at one effort on a set of task categories |
| `bench.py` | Everything above for a list of models, then judging, summary and charts |
| `strategies.py` | Whole ways of working: cheap or strong alone, retry-then-escalate, design-first, fiction edit loops |
| `retry_curve.py` | How often a failed build recovers when shown its failing checks |
| `review_detect.py`, `test_writer.py` | Whether a read-through review or model-written tests can tell working code from broken |
| `ctx_test.py` | A long staged build in one continuing session at different auto-compact windows |
| `ceiling_reason.py`, `ceiling_build.py` | Harder tests: a reasoning ladder at six sizes, and two large builds graded against a reference |
| `ceiling_app/`, `ceiling_app_tasks.py`, `make_bughunt.py` | A 3,400-line application used as a fixed existing codebase, and bug hunts in it |
| `ceiling_changes/`, `ceiling_change_tasks.py` | Six design changes across many modules of that application, each with a reference and a hidden suite |
| `ceiling_judgement/`, `ceiling_judgement_tasks.py` | Vague requests, and change requests that silently damage saved data, with guard and intent tests |
| `ceiling_follow_tasks.py` | Unattended checklists with work handed to subagents |
| `routing_validation.py`, `harm_outcomes.py`, `harm_table.py`, `routing_proof.py` | The tables behind the routing rows, and the validation against choices recorded in `routing_preregistered.json` |
| `build_routing_doc.py`, `make_variants.py`, `ceiling_regrade.py` | Render `dist/ROUTING.md` and the fit procedure; build trial versions of the instructions; re-grade saved attempts after a grader is corrected |
| `mixed_test.py` | A connected Blender session checking its work by looking, delegating or measuring |
| `house_style.py` | Whether a written rubric predicts the owner's own accept/reject decisions on fiction |

Task definitions live in `compare_models.py`, `senior_tasks.py`, `complex_tasks.py`,
`long_context.py`, `rp_session.py`, `media_tasks.py`, `extra_tasks.py` and `blender_tasks.py`.
`verify_complex.py` and `python3 blender_tasks.py` check the hidden tests against reference
solutions without calling any model.

## When a new model is released

```bash
python3 bench.py --models <new-model-id>
```

```bash
python3 build_prompt.py
```

```bash
./install.sh
```

Only the new model is run; saved results for older models are reused. If it does not win a
row, the rendered setup is unchanged.

Keep fixed for results to stay comparable: the task files, answer keys and hidden tests, the
manuscript, and the judge models in `rejudge.py`. If a judge changes, re-judge the saved
responses with `python3 rejudge.py`; nothing has to be regenerated.

## Requirements

Python 3.10 or later, the Claude Code CLI signed in, `ffmpeg` for the media tasks and helper,
and Blender for the 3D tasks. No Python packages are needed.

## Limits

- Costs are what Claude Code reports at API list rates. They rank options; they are not a
  measure of a subscription plan's usage window, whose weighting is not published.
- Tasks are generated and well specified. Existing codebases, real footage and very long
  sessions are not covered.
- Most results rest on two to four runs.
- The real-photo media tasks use sample pictures that ship with macOS and are skipped elsewhere.
- Judge models did not predict the owner's fiction preferences well; fiction guidance is
  provisional.
