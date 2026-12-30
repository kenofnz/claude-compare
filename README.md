# claude-compare

A repeatable test of Claude models and ways of working, and the setup derived from it: which
model, effort and context window to start each kind of session on, and how a session should
work so that usage goes on results instead of retries.

Start with `dist/PLAYBOOK.md`. To install the setup on a machine (macOS or Ubuntu):

```bash
./install.sh
```

## What is here

| Path | What it is |
|---|---|
| `dist/PLAYBOOK.md` | Session settings, starting text for roleplay sessions, and the evidence |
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
