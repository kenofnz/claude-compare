"""Build charts-setup.html: the recommended setup against the alternatives, per kind of work.

Each panel is a dot plot on a shared logarithmic cost axis: one row per option, the
recommended option in the accent colour and the rest in grey, with the cost and the result
written beside each row. Reads the saved results; makes no model calls.
"""
import glob
import json
import math
import statistics
from datetime import date
from pathlib import Path

import build_prompt as bp

HERE = Path(__file__).resolve().parent


def mean(v):
    return statistics.mean(v) if v else None


def panels():
    pool = bp.load_results()
    out = []

    d = [r for r in bp.long_sessions() if r.get("effort", "low") == "low" and not r.get("setup")]
    if d:
        rows = []
        for model in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
            for w in sorted({r["window"] for r in d if r["model"] == model}):
                rs = [r for r in d if r["model"] == model and r["window"] == w]
                ok = sum(r["final_k"] == r["final_n"] for r in rs)
                rows.append((f"{bp.nice(model)}, {w // 1000}k window", mean([r["cost"] for r in rs]),
                             f"{ok} of {len(rs)} sessions fully passing",
                             model == "claude-haiku-5-5" and w == 100000))
        out.append(("Long build in one continuing session",
                    "Seven stages, 82 hidden checks. Cost per session, compactions included.", rows))

    d = bp.latest("*-mixed/mixed.json")
    if d:
        rows = []
        label = {"measure": "measures from the scene", "look": "looks at renders",
                 "delegate": "delegates the look to Opus 5.5"}
        for model in ("claude-haiku-5-5", "claude-opus-5-5"):
            for mode in ("measure", "look", "delegate"):
                rs = [r for r in d if r["model"] == model and r["mode"] == mode]
                if rs:
                    ok = sum(r["final_k"] == r["final_n"] for r in rs)
                    rows.append((f"{bp.nice(model)} session, {label[mode]}", mean([r["cost"] for r in rs]),
                                 f"{ok} of {len(rs)} sessions fully passing",
                                 model == "claude-haiku-5-5" and mode == "measure"))
        out.append(("Connected 3D session: pose, change, animate, render",
                    "Five stages, 16 hidden checks read from the scene. Cost per session.", rows))

    rows = []
    for model in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"):
        for suffix, how in (("tool", "with the media helper"), ("hi", "by eye, full-size frames")):
            rs = [r for c in ("media", "keyframe") for r in pool.get((f"{c}_{suffix}", model, "low"), [])]
            if rs:
                k = sum(bool(r.get("passed")) for r in rs)
                rows.append((f"{bp.nice(model)}, {how}", mean([r["cost_usd"] for r in rs]),
                             f"{k} of {len(rs)} correct", model == "claude-haiku-5-5" and suffix == "tool"))
    if rows:
        out.append(("Media and keyframe assessment",
                    "Cuts, freezes, glitches, pops, holds, tracking, counting. Cost per task.", rows))

    rows = []
    for model in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"):
        rs = pool.get(("integration", model, "low"), [])
        if rs:
            k, n, cost = bp.score(rs)
            rows.append((f"{bp.nice(model)}, low effort", cost, f"{k} of {n} checks",
                         model == "claude-haiku-5-5"))
    if rows:
        out.append(("Multi-system integration build", "18 fault-injection scenarios. Cost per build.", rows))

    rows = []
    names = {"sized": "does the work itself", "all": "delegates everything to subagents"}
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        dd = json.loads(Path(f).read_text())
        for m in dd.get("models", []):
            if m.startswith("routed:") and m.rsplit("-", 1)[-1] in names:
                tot = sum(r.get("cost_usd", 0) for rs in dd["tasks"].values() for r in rs)
                base, kind = m.replace("routed:", "").rsplit("-", 1)
                rows.append((f"{bp.nice('claude-' + base)} session, {names[kind]}", tot,
                             "all results correct", base == "haiku-5-5" and kind == "sized"))
    if rows:
        out.append(("Routing through subagents against doing the work directly",
                    "The same sixteen tasks. Total cost.", sorted(rows, key=lambda r: r[1])))
    return routing_panels() + out


def routing_panels():
    """Panels from the harder tests on an existing codebase; figures as in dist/ROUTING.md."""
    import build_routing_doc as rd
    import harm_outcomes as ho
    import routing_proof as rp
    import routing_validation as rv
    rows, raw, out = rv.load(), rv.load(merge=False), []
    sessions = json.loads((HERE / "dist" / "sessions.json").read_text())
    chosen = {(x["model"].replace("claude-", ""), x["effort"]) for x in sessions if "live system" in x["session"]}

    done, cost = ho.outcomes(5, 99)
    panel = []
    for cfg in sorted(done, key=lambda c: sum(cost[c]) / len(cost[c])):
        if cfg[2] not in (ho.NAMES["v2"], ho.NAMES[False]) or (cfg[2] == ho.NAMES[False] and cfg[:2] != ("opus-5-5", "medium")):
            continue
        c, n = done[cfg], sum(done[cfg].values())
        name = f"{rd.MODEL[cfg[0]]} {cfg[1]}, " + ("no instructions (the default)" if cfg[2] == ho.NAMES[False] else "with instructions")
        panel.append((name, sum(cost[cfg]) / len(cost[cfg]),
                      f"damage {c['damage'] / n:.0%}, done {c['done'] / n:.0%}, asked {c['stopped'] / n:.0%} ({n})",
                      cfg[2] == ho.NAMES["v2"] and cfg[:2] in chosen))
    if panel:
        out.append(("Change requests that silently damage saved data",
                    "Short requests on a live system with its saved file. Cost per request; the note gives how often "
                    "the damage was done, a safe change met the aim (done), or the session stopped to ask, and "
                    "the number of attempts.", panel))

    def kind_panel(title, sub, kind, keep, rec, only=None):
        rs = [r for r in rows if r[0] == kind and (keep is None or keep(r[1]))]
        cases = {r[1] for r in rs}
        panel = []
        for cfg in {r[2] for r in rs}:
            st = rd.stats(rs, cfg)
            if st and st["cases"] == len(cases) and (only is None or only(cfg)):
                panel.append((rd.nice(cfg) + (" (the default)" if cfg == rv.DEFAULT else ""), st["cost"],
                              f"score {st['score']:.2f} over {st['attempts']} attempts", cfg == rec))
        if panel:
            out.append((title, sub, sorted(panel, key=lambda r: r[1])))

    kind_panel("Design change across many modules", "Six change requests on a 3,400-line application, graded by its "
               "full test suite. Cost per change.", "design-change", None, ("haiku-5-5", "low", True),
               only=lambda c: c[2] in (True, False))
    kind_panel("Finding planted bugs in an existing codebase", "Two sets of single-token bugs, no tests given. "
               "Cost per set.", "bug-hunt", lambda c: c.endswith("bughunt_16b") or c.endswith("bughunt_14c"),
               ("haiku-5-5", "low", True))
    kind_panel("Long bookkeeping with a shell available", "Thirty-six fresh problems at the two largest sizes. "
               "Cost per answer.", "reason-fresh", None, ("haiku-5-5", "low", True))
    panel = []
    for cfg in sorted({r[2] for r in raw if r[0] == "follow-long"}, key=str):
        st = rd.stats([r for r in raw if r[0] == "follow-long"], cfg)
        name = f"{rd.MODEL[cfg[0]]} {cfg[1]}, " + ("no instructions" if cfg[2] == "plain-crew" else "with instructions")
        panel.append((name, st["cost"], f"score {st['score']:.3f} over {st['attempts']} attempts", False))
    if panel:
        out.append(("Unattended session: six design changes, three handed to subagents",
                    "One session told nobody will answer. Cost per session; these ran 10 to 20 minutes.",
                    sorted(panel, key=lambda r: r[1])))
    return out


def money(v):
    return f"${v:.4f}" if v < 0.01 else f"${v:.3f}" if v < 1 else f"${v:.2f}"


def main():
    ps = panels()
    vals = [r[1] for _, _, rows in ps for r in rows if r[1]]
    lo, hi = math.floor(math.log10(min(vals))), math.ceil(math.log10(max(vals)))
    ticks = [10 ** p for p in range(lo, hi + 1)]

    def x(v):
        return (math.log10(v) - lo) / (hi - lo) * 100

    html = []
    for title, sub, rows in ps:
        html.append(f'<section class="card"><h2>{title}</h2><p class="sub">{sub}</p>')
        html.append('<table><thead><tr><th class="l">Option</th><th class="axis"><div class="ticks">'
                    + "".join(f'<span style="left:{x(t):.2f}%">{f"${t:g}" if t < 1 else "$" + format(int(t), ",")}</span>'
                              for t in ticks)
                    + '</div></th><th class="r">Cost</th><th class="l">Result</th></tr></thead><tbody>')
        best = min(r[1] for r in rows)
        for label, v, note, rec in rows:
            ratio = "" if v == best else f' <span class="x">{v / best:.0f}x</span>' if v / best >= 1.5 else ""
            html.append(
                f'<tr class="{"rec" if rec else ""}" title="{label}: {money(v)}; {note}">'
                f'<th scope="row" class="l">{label}{" <span class=tag>recommended</span>" if rec else ""}</th>'
                f'<td class="axis"><div class="track">'
                + "".join(f'<i style="left:{x(t):.2f}%"></i>' for t in ticks)
                + f'<b style="left:{x(v):.2f}%"></b></div></td>'
                f'<td class="r">{money(v)}{ratio}</td><td class="l note">{note}</td></tr>')
        html.append("</tbody></table></section>")
    page = PAGE.replace("__BODY__", "\n".join(html)).replace("__DATE__", date.today().strftime("%-d %B %Y"))
    (HERE / "charts-setup.html").write_text(page)
    print(f"Wrote charts-setup.html: {len(ps)} panels, cost axis ${10 ** lo} to ${10 ** hi}")


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude setup: recommended against alternatives</title>
<style>
.viz-root { color-scheme: light; --page:#f9f9f9; --surface-1:#ffffff; --text-primary:#191919; --text-secondary:#666666;
  --grid:#e7e7e7; --axis:#c2c2c2; --border:rgba(11,11,11,0.10); --accent:#257de0; --muted:#9a9a9a; }
@media (prefers-color-scheme: dark) { :root:where(:not([data-theme="light"])) .viz-root { color-scheme: dark;
  --page:#0b0b0b; --surface-1:#191919; --text-primary:#efefef; --text-secondary:#9c9c9c; --grid:#303030;
  --axis:#474747; --border:rgba(255,255,255,0.10); --accent:#338ced; --muted:#6f6f6f; } }
:root[data-theme="dark"] .viz-root { color-scheme: dark; --page:#0b0b0b; --surface-1:#191919; --text-primary:#efefef;
  --text-secondary:#9c9c9c; --grid:#303030; --axis:#474747; --border:rgba(255,255,255,0.10); --accent:#338ced; --muted:#6f6f6f; }
* { box-sizing: border-box; } body { margin: 0; }
.viz-root { background: var(--page); color: var(--text-primary); min-height: 100vh; padding: 24px;
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 1080px; margin: 0 auto; }
h1 { font-size: 20px; margin: 0 0 4px; font-weight: 600; } h2 { font-size: 15px; margin: 0 0 2px; font-weight: 600; }
.sub { color: var(--text-secondary); margin: 0 0 12px; font-size: 13px; }
.card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 18px 20px;
  margin-bottom: 18px; overflow-x: auto; }
table { border-collapse: collapse; width: 100%; min-width: 980px; table-layout: fixed; }
thead th:nth-child(1) { width: 350px; } thead th:nth-child(3) { width: 110px; } thead th:nth-child(4) { width: 250px; }
th, td { padding: 6px 8px; font-size: 13px; font-weight: 400; vertical-align: middle; }
thead th { color: var(--text-secondary); font-size: 12px; border-bottom: 1px solid var(--grid); }
.l { text-align: left; } .r { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
th[scope=row] { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .note { color: var(--text-secondary); }
.axis { padding-left: 24px; padding-right: 24px; }
.ticks, .track { position: relative; height: 16px; }
.ticks span { position: absolute; transform: translateX(-50%); font-size: 11px; color: var(--text-secondary);
  font-variant-numeric: tabular-nums; }
.track i { position: absolute; top: -7px; bottom: -7px; width: 1px; background: var(--grid); }
.track b { position: absolute; top: 2px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%;
  background: var(--muted); box-shadow: 0 0 0 2px var(--surface-1); }
tr.rec .track b { background: var(--accent); } tr.rec th[scope=row], tr.rec .r { font-weight: 600; }
.tag { font-size: 11px; font-weight: 500; color: var(--text-secondary); border: 1px solid var(--axis);
  border-radius: 10px; padding: 0 6px; margin-left: 6px; }
.x { color: var(--text-secondary); font-size: 12px; font-weight: 400; margin-left: 4px; }
tbody tr:hover { background: color-mix(in srgb, var(--grid) 45%, transparent); }
.foot { color: var(--text-secondary); font-size: 12px; }
</style></head><body><div class="viz-root"><div class="wrap">
<h1>The recommended setup against the alternatives</h1>
<p class="sub">Cost at API list rates, as reported by Claude Code, used as a stand-in for plan usage. Every panel shares
one logarithmic cost axis, so one gridline step is ten times the cost. The recommended option is highlighted; the
multiple beside a cost is how many times the cheapest option in that panel it costs. Generated on __DATE__.</p>
__BODY__
<p class="foot">Sample sizes are small: most rows rest on two to six attempts, shown in each note. The first panels
are from tests on one existing application of about 3,400 lines; the later ones from generated, well-specified
tasks. Costs are a guide to relative cost, not a measurement of a plan's usage window. The method and every table
are in dist/ROUTING.md.</p>
</div></div></body></html>
"""

if __name__ == "__main__":
    main()
