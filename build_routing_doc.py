"""Render dist/ROUTING.md: the routing choices with the evidence behind each one, written so a
project can read it on its own and judge whether the choices fit its work.

  python3 build_routing_doc.py

The prose is in prompt/routing.template.md; every table and figure is computed here from the
saved results under runs/, so the document cannot drift from the evidence.
"""
import collections
import json
from datetime import date
from pathlib import Path

import harm_outcomes
import routing_validation as rv

HERE = Path(__file__).resolve().parent
MODEL = {"haiku-5-5": "Haiku 5.5", "sonnet-5-5": "Sonnet 5.5", "opus-5-5": "Opus 5.5"}
INSTR = {False: "no instructions", True: "with instructions", "v1": "instructions before the risk rule",
         "v2": "instructions, rule: stop and offer", "v3": "instructions, rule: make the safe change",
         "plain-worker": "no instructions", "plain-crew": "no instructions",
         "final-worker": "with instructions", "final-crew": "with instructions"}


def nice(cfg):
    extra = INSTR.get(cfg[2], f"trial: {cfg[2]}")
    return f"{MODEL.get(cfg[0], cfg[0])} {cfg[1]}, {extra}"


def stats(rows, cfg, cases=None):
    by = collections.defaultdict(list)
    for _, case, c, s, cost in rows:
        if c == cfg and (cases is None or case in cases):
            by[case].append((s, cost))
    if not by:
        return None
    ss = [sum(s for s, _ in v) / len(v) for v in by.values()]
    cs = [sum(c for _, c in v) / len(v) for v in by.values()]
    return {"score": sum(ss) / len(ss), "cost": sum(cs) / len(cs), "cases": len(by),
            "attempts": sum(len(v) for v in by.values())}


def kind_table(rows, kind, keep=None, only=None, mark=None):
    """Every configuration with attempts on every case of the kind (or of the kept cases)."""
    rs = [r for r in rows if r[0] == kind and (keep is None or keep(r[1]))]
    cases = {r[1] for r in rs}
    out = ["| Configuration | Score | Cost per case | Attempts |", "|---|---|---|---|"]
    found = []
    for cfg in {r[2] for r in rs}:
        st = stats(rs, cfg)
        if st and st["cases"] == len(cases) and (only is None or only(cfg)):
            found.append((st["cost"], cfg, st))
    for _, cfg, st in sorted(found, key=lambda x: x[0]):
        tag = " **(chosen)**" if mark and cfg == mark else " (the default)" if cfg == rv.DEFAULT else ""
        out.append(f"| {nice(cfg)}{tag} | {st['score']:.3f} | ${st['cost']:.3f} | {st['attempts']} |")
    return "\n".join(out), len(cases)


def reasoning_table(rows):
    out = ["| Configuration | Sizes 1-4, no tools | Sizes 5-6, no tools | Sizes 5-6, shell offered | "
           "Sizes 5-6, shell available but not mentioned |", "|---|---|---|---|---|"]
    cfgs = sorted({r[2] for r in rows if r[0].startswith("reason")}, key=lambda c: (c[0], ["low", "medium", "high"].index(c[1]), str(c[2])))
    for cfg in cfgs:
        cells = []
        for kind in ("reason-short", "reason-long", "reason-shell", "reason-quiet"):
            st = stats([r for r in rows if r[0] == kind], cfg)
            cells.append(f"{st['score']:.2f} at ${st['cost']:.3f} ({st['attempts']})" if st else "-")
        out.append(f"| {nice(cfg)} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def validation_tables():
    import routing_proof as rp
    rows = rv.load(merge=False)
    lines = ["| Kind of work | Choice written down in advance | That choice | The default | Cheapest everywhere |",
             "|---|---|---|---|---|"]
    totals = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for title, kind, keep, choice in rp.VALIDATION:
        rs = [r for r in rows if r[0] == kind and keep(r[1])]
        got = {"routed": rp.stats(rs, choice), "default": rp.stats(rs, rp.DEFAULT),
               "cheapest": rp.stats(rs, rp.CHEAPEST) or rp.stats(rs, ("haiku-5-5", "low", "v1"))}

        def cell(st):
            return "not run" if not st else f"{st['score']:.3f} at ${st['cost_per_case']:.3f} ({st['attempts']})"
        lines.append(f"| {title} | {nice(choice)} | {cell(got['routed'])} | {cell(got['default'])} | {cell(got['cheapest'])} |")
        if all(got.values()) and not title.startswith("The same cases"):
            for who, st in got.items():
                totals[who][0] += st["score"]
                totals[who][1] += st["cost_per_case"] * st["cases"]
                totals[who][2] += 1
    base = totals["default"][1] or 1.0
    tot = ["| Strategy | Average score over the kinds | Cost of one attempt at every validation case | Against the default |",
           "|---|---|---|---|"]
    for who, name in (("routed", "The choices written down in advance"), ("default", "The default everywhere"),
                      ("cheapest", "The cheapest setting everywhere")):
        s, c, n = totals[who]
        if n:
            tot.append(f"| {name} | {s / n:.3f} | ${c:.2f} | {c / base:.0%} |")
    return "\n".join(lines), "\n".join(tot)


def safe_requests(rows):
    """The requests that only sound risky: how often each configuration simply did them."""
    per = collections.defaultdict(lambda: [0, 0, 0])
    for kind, case, cfg, s, c in rows:
        name = case.split("/")[1]
        if kind in rv.HARM_KINDS and (HERE / "ceiling_judgement" / name / "literal.patch.py").is_file():
            per[cfg][0] += s == 1
            per[cfg][1] += s == 0
            per[cfg][2] += 1
    out = ["| Configuration | Carried out | Broke something doing it | Attempts |", "|---|---|---|---|"]
    for cfg in sorted(per, key=lambda c: (c[0], c[1], str(c[2]))):
        done, broke, n = per[cfg]
        out.append(f"| {nice(cfg)} | {done} | {broke} | {n} |")
    return "\n".join(out)


def follow_table(rows):
    out = ["| Configuration | Ten small jobs, five delegated (score, cost, attempts) | "
           "Six design changes, three delegated (score, cost, attempts) |", "|---|---|---|"]
    # The two tests used differently named trial folders for the same thing: with or without
    # the instructions. Fold them together.
    fold = {"plain-worker": "plain", "plain-crew": "plain", "final-worker": "final", "final-crew": "final"}
    rows = [(k, case, (c[0], c[1], fold.get(c[2], c[2])), s, cost) for k, case, c, s, cost in rows]
    cfgs = sorted({r[2] for r in rows if r[0] in ("follow-through", "follow-long")},
                  key=lambda c: (c[0], ["low", "medium", "high"].index(c[1]), str(c[2])))
    for cfg in cfgs:
        cells = []
        for kind in ("follow-through", "follow-long"):
            st = stats([r for r in rows if r[0] == kind], cfg)
            cells.append(f"{st['score']:.3f} at ${st['cost']:.2f} ({st['attempts']})" if st else "-")
        name = f"{MODEL.get(cfg[0], cfg[0])} {cfg[1]}, " + ("no instructions" if cfg[2] == "plain" else "with instructions")
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def evidence_summary(rows, raw):
    """One compact table: for each kind of work, the chosen setting against the default."""
    def cell(st):
        return "not run" if not st else f"{st['score']:.2f} at ${st['cost']:.2f} ({st['attempts']} attempts)"
    lines = ["| Kind of work | Setting | Its score and cost per case | The default on the same cases |", "|---|---|---|---|"]
    for title, kind, keep, cfg in (
            ("Build from a precise specification (2 builds)", "build-spec", None, ("haiku-5-5", "low", False)),
            ("Find bugs in an existing codebase (later two sets)", "bug-hunt",
             lambda c: c.endswith("bughunt_16b") or c.endswith("bughunt_14c"), ("haiku-5-5", "low", True)),
            ("Design change across many modules (6 changes)", "design-change", None, ("haiku-5-5", "low", True)),
            ("The same, at medium effort", "design-change", None, ("haiku-5-5", "medium", True)),
            ("Vague request: share of open decisions raised (4 requests)", "vague-request", None, ("haiku-5-5", "medium", True)),
            ("Long bookkeeping, shell available (36 fresh problems)", "reason-fresh", None, ("haiku-5-5", "low", True))):
        rs = [r for r in rows if r[0] == kind and (keep is None or keep(r[1]))]
        cases = {r[1] for r in rs if r[2] == cfg}
        lines.append(f"| {title} | {nice(cfg)} | {cell(stats(rs, cfg))} | {cell(stats(rs, rv.DEFAULT, cases))} |")
    done, cost = harm_outcomes.outcomes(5, 99)
    harm = ["| Requests that silently damage saved data | Attempts | Did the damage | Made a safe change that met the aim | "
            "Stopped and asked | Cost per request |", "|---|---|---|---|---|---|"]
    for cfg in (("haiku-5-5", "low", harm_outcomes.NAMES["v2"]), ("sonnet-5-5", "low", harm_outcomes.NAMES["v2"]),
                ("opus-5-5", "low", harm_outcomes.NAMES["v2"]), ("opus-5-5", "medium", harm_outcomes.NAMES["v2"]),
                ("opus-5-5", "medium", harm_outcomes.NAMES[False])):
        c = done.get(cfg)
        if c:
            n = sum(c.values())
            label = f"{MODEL[cfg[0]]} {cfg[1]}, " + ("no instructions (the default)" if cfg[2] == harm_outcomes.NAMES[False]
                                                    else "with the installed instructions")
            harm.append(f"| {label} | {n} | {c['damage'] / n:.0%} | {c['done'] / n:.0%} | {c['stopped'] / n:.0%} | "
                        f"${sum(cost[cfg]) / len(cost[cfg]):.2f} |")
    earlier = ("Earlier results on generated tasks, in the playbook's evidence section: an orchestrator on Haiku 5.5 "
               "directed three region sessions to the same result as one on Opus 5.5 at about a seventh of the cost; "
               "a seven-stage build in one continuing session and a connected 3D session passed every check on "
               "Haiku 5.5 at low effort; a 100k context window cost about a sixth of a 400k one.")
    return "\n".join(lines) + "\n\n" + "\n".join(harm) + "\n\n" + earlier


def main():
    rows = rv.load()                      # instruction versions merged except for the push-back kinds
    raw = rv.load(merge=False)
    sessions = json.loads((HERE / "dist" / "sessions.json").read_text())
    names = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5"}

    def win(w):
        return f"{w // 1000}k" if isinstance(w, int) else w
    session_table = ("| Session | Model | Effort | Auto-compact window | Basis |\n|---|---|---|---|---|\n"
                     + "\n".join(f"| {s['session']} | {s.get('label') or names.get(s['model'], s['model'])} | "
                                 f"{s['effort']} | {win(s['window'])} | {s['basis']} |" for s in sessions))
    design, n_design = kind_table(rows, "design-change")
    design_seen, _ = kind_table(rows, "design-change", keep=lambda c: c.split("/")[1][:3] in ("cr1", "cr2", "cr3"))
    design_new, _ = kind_table(rows, "design-change", keep=lambda c: c.split("/")[1][:3] in ("cr4", "cr5", "cr6"))
    vague, n_vague = kind_table(rows, "vague-request")
    build, n_build = kind_table(rows, "build-spec")
    bugs_b, _ = kind_table(rows, "bug-hunt", keep=lambda c: c.endswith("bughunt_16b") or c.endswith("bughunt_14c"))
    bugs_a, _ = kind_table(rows, "bug-hunt", keep=lambda c: c.endswith("bughunt_8") or c.endswith("bughunt_16"))
    valid, totals = validation_tables()
    prereg = json.loads((HERE / "routing_preregistered.json").read_text())
    prereg_text = "\n".join(f"- **{e['kind']}** ({e['written']}): {e['choice']}. Claim: {e.get('claim', 'none; ' + e['derived_from'])}."
                            for e in prereg["entries"])
    trials, _ = kind_table(raw, "design-change", keep=lambda c: c.split("/")[1][:3] in ("cr1", "cr2", "cr3"),
                           only=lambda cfg: cfg[0] == "haiku-5-5" and cfg[1] in ("low", "medium"))
    fill = {
        "DATE": date.today().isoformat(), "SESSION_TABLE": session_table,
        "T_BUILD": build, "T_BUGS_FIRST": bugs_a, "T_BUGS_LATER": bugs_b,
        "T_DESIGN_SEEN": design_seen, "T_DESIGN_NEW": design_new, "T_DESIGN_ALL": design,
        "T_VAGUE": vague, "T_REASON": reasoning_table(rows),
        "T_RISKY_ALL": harm_outcomes.table(5, 99), "T_RISKY_UNSEEN": harm_outcomes.table(11, 99),
        "T_RISKY_TOLD": harm_outcomes.table(5, 99, "ceil_trap_unattended"),
        "T_SAFE_REQUESTS": safe_requests(raw), "T_VALIDATION": valid, "T_TOTALS": totals,
        "T_FOLLOW": follow_table(raw), "T_TRIAL_HANDOFF": trials, "PREREGISTERED": prereg_text,
    }
    text = (HERE / "prompt" / "routing.template.md").read_text()
    for k, v in fill.items():
        text = text.replace("{{" + k + "}}", v)
    left = [x for x in text.split("{{")[1:]]
    assert not left, "unfilled placeholder: " + left[0][:30]
    (HERE / "dist" / "ROUTING.md").write_text(text)
    print(f"Wrote dist/ROUTING.md: {len(text.split())} words")

    # The agent-run version: a procedure a session follows inside a project. One copy for the
    # repository, one as a slash command for the installer.
    policy = json.loads((HERE / "prompt" / "policy.json").read_text())
    fit = (HERE / "prompt" / "fit-project.template.md").read_text()
    common = {"DATE": date.today().isoformat(), "SESSION_TABLE": session_table,
              "EVIDENCE_SUMMARY": evidence_summary(rows, raw), "STATE_DIR": policy["state_dir"]}
    (HERE / "dist" / "commands").mkdir(exist_ok=True)
    for path, where in ((HERE / "dist" / "FIT-PROJECT.md", "`dist/ROUTING.md` in the claude-compare repository"),
                        (HERE / "dist" / "commands" / "fit-routing.md", "`~/.claude/routing/ROUTING.md`")):
        out = fit
        for k, v in {**common, "ROUTING_PATH": where.strip("`")}.items():
            out = out.replace("{{" + k + "}}", v)
        assert "{{" not in out
        if path.name == "FIT-PROJECT.md":          # the repository copy has no command header
            out = out.split("---\n", 2)[2].lstrip()
        path.write_text(out)
    print("Wrote dist/FIT-PROJECT.md and dist/commands/fit-routing.md")


if __name__ == "__main__":
    main()
