"""Build charts.html from runs/summary.json (run summarize.py first).

Two views of the objectively graded results:
  1. First-try success rate, model by task type, for one effort level (heatmap).
  2. Cost of a correct answer per model at low, medium and high effort (dot plot, log axis).
Self-contained: data and script are inlined; no network access needed.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = {
    "coding": "Coding, basic", "coding_hard": "Coding, hard", "reasoning": "Reasoning",
    "research": "Research", "story_reading": "Story recall, short",
    "long_context": "Story recall, 100k words", "build": "Build, no shell",
    "build_shell": "Build, sandboxed shell", "integration": "Integration build",
    "sql_engine": "SQL engine build",
}
ORDER = list(LABELS)


def name(m):
    fam, *ver = m.replace("claude-", "").split("-")
    return f"{fam.capitalize()} {'.'.join(ver)}"


summary = json.loads((HERE / "runs" / "summary.json").read_text())
efforts = [e for e in ("low", "medium", "high") if e in summary]
models, cats = [], []
for e in efforts:
    for m, v in summary[e].items():
        if m not in models:
            models.append(m)
        for c, x in v.items():
            if x["kind"] == "objective" and c not in cats:
                cats.append(c)
cats.sort(key=lambda c: ORDER.index(c) if c in ORDER else 99)
data = {e: {m: {c: summary[e].get(m, {}).get(c) for c in cats
                if (summary[e].get(m, {}).get(c) or {}).get("kind") == "objective"}
            for m in models} for e in efforts}
payload = {"efforts": efforts, "models": [{"id": m, "name": name(m)} for m in models],
           "cats": [{"id": c, "name": LABELS.get(c, c)} for c in cats], "data": data}

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude model comparison: objective results</title>
<style>
.viz-root {
  color-scheme: light;
  --page: #f9f9f9; --surface-1: #ffffff; --text-primary: #191919; --text-secondary: #666666;
  --grid: #e7e7e7; --axis: #c2c2c2; --border: rgba(11,11,11,0.10);
  --e-low: #84b9f3; --e-medium: #257de0; --e-high: #0f4a96;
  --heat-0: #cce3fd; --heat-1: #84b9f3; --heat-2: #338ced; --heat-3: #1757ac; --heat-4: #0e3d7e;
  --heat-ink-0: #0b0b0b; --heat-ink-1: #0b0b0b; --heat-ink-2: #ffffff; --heat-ink-3: #ffffff; --heat-ink-4: #ffffff;
  --empty: #f1f1f1;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) .viz-root {
    color-scheme: dark;
    --page: #0b0b0b; --surface-1: #191919; --text-primary: #efefef; --text-secondary: #9c9c9c;
    --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10);
    --e-low: #1757ac; --e-medium: #338ced; --e-high: #9dc8f7;
    --heat-0: #0e3d7e; --heat-1: #1757ac; --heat-2: #257de0; --heat-3: #6aabf1; --heat-4: #b6d5f8;
    --heat-ink-0: #ffffff; --heat-ink-1: #ffffff; --heat-ink-2: #ffffff; --heat-ink-3: #0b0b0b; --heat-ink-4: #0b0b0b;
    --empty: #242424;
  }
}
:root[data-theme="dark"] .viz-root {
  color-scheme: dark;
  --page: #0b0b0b; --surface-1: #191919; --text-primary: #efefef; --text-secondary: #9c9c9c;
  --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10);
  --e-low: #1757ac; --e-medium: #338ced; --e-high: #9dc8f7;
  --heat-0: #0e3d7e; --heat-1: #1757ac; --heat-2: #257de0; --heat-3: #6aabf1; --heat-4: #b6d5f8;
  --heat-ink-0: #ffffff; --heat-ink-1: #ffffff; --heat-ink-2: #ffffff; --heat-ink-3: #0b0b0b; --heat-ink-4: #0b0b0b;
  --empty: #242424;
}
* { box-sizing: border-box; }
body { margin: 0; }
.viz-root { background: var(--page); color: var(--text-primary); min-height: 100vh;
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 24px; }
.wrap { max-width: 1040px; margin: 0 auto; }
h1 { font-size: 20px; margin: 0 0 4px; font-weight: 600; }
h2 { font-size: 15px; margin: 0 0 2px; font-weight: 600; }
.sub { color: var(--text-secondary); margin: 0 0 14px; font-size: 13px; }
.filters { display: flex; flex-wrap: wrap; gap: 16px; align-items: center; margin: 16px 0; }
.filters label { color: var(--text-secondary); font-size: 13px; display: flex; gap: 8px; align-items: center; }
select { font: inherit; color: var(--text-primary); background: var(--surface-1);
  border: 1px solid var(--axis); border-radius: 6px; padding: 5px 8px; }
.card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px;
  padding: 18px 20px; margin-bottom: 18px; }
.scroll { overflow-x: auto; }
table { border-collapse: separate; border-spacing: 2px; font-variant-numeric: tabular-nums; }
th { font-weight: 500; color: var(--text-secondary); font-size: 12px; text-align: center;
  padding: 4px 6px; vertical-align: bottom; max-width: 96px; }
th.row { text-align: left; white-space: nowrap; color: var(--text-primary); font-size: 13px;
  padding-right: 12px; }
td.cell { min-width: 84px; height: 30px; text-align: center; border-radius: 4px; font-size: 12px;
  cursor: default; outline-offset: 1px; }
td.cell:focus-visible { outline: 2px solid var(--text-primary); }
.legend { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; color: var(--text-secondary);
  font-size: 12px; margin-top: 10px; }
.sw { display: inline-block; width: 22px; height: 12px; border-radius: 3px; vertical-align: -1px; margin-right: 5px; }
.dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; vertical-align: -1px; margin-right: 5px; }
svg text { font: 12px system-ui, -apple-system, "Segoe UI", sans-serif; fill: var(--text-secondary); }
svg text.name { fill: var(--text-primary); font-size: 13px; }
svg text.best { fill: var(--text-primary); font-variant-numeric: tabular-nums; }
.hit { fill: transparent; cursor: default; }
.hit:focus-visible { outline: none; stroke: var(--text-primary); stroke-width: 1.5; }
#tip { position: fixed; pointer-events: none; background: var(--surface-1); color: var(--text-primary);
  border: 1px solid var(--axis); border-radius: 8px; padding: 8px 10px; font-size: 12px;
  box-shadow: 0 4px 14px rgba(0,0,0,.18); max-width: 280px; display: none; z-index: 5; }
#tip b { font-weight: 600; }
#tip .k { color: var(--text-secondary); }
details { margin-top: 12px; color: var(--text-secondary); font-size: 13px; }
details table { border-spacing: 0; margin-top: 8px; }
details th, details td { padding: 4px 10px; text-align: right; border-bottom: 1px solid var(--grid);
  color: var(--text-primary); font-size: 12px; max-width: none; }
details th { color: var(--text-secondary); }
details th:first-child, details td:first-child { text-align: left; }
.note { color: var(--text-secondary); font-size: 12px; margin: 10px 0 0; }
</style>
</head>
<body>
<div class="viz-root"><div class="wrap">
  <h1>Claude model comparison: objectively graded results</h1>
  <p class="sub">Every answer here was checked by hidden tests or an exact answer key, not by a judge.
  Run through Claude Code on <span id="when"></span>. Opus 5.6 and Sonnet 5.6 were not available on this sign-in.</p>

  <div class="filters">
    <label>Effort (success table) <select id="f-effort"></select></label>
    <label>Task type (cost chart) <select id="f-cat"></select></label>
    <label>Measure (cost chart) <select id="f-metric">
      <option value="tok_per_correct">Output tokens per correct answer</option>
      <option value="cost_per_correct">Reported cost per correct answer</option>
      <option value="tok_per_attempt">Output tokens per attempt</option>
    </select></label>
  </div>

  <div class="card">
    <h2>How often each model was right first time</h2>
    <p class="sub" id="heat-sub"></p>
    <div class="scroll"><table id="heat" aria-label="First-try success by model and task type"></table></div>
    <div class="legend" id="heat-legend"></div>
    <p class="note">Each cell shows correct answers out of attempts. Sample sizes are small: 15 out of 15 only
    establishes a true rate of about 80% or better. Hover or focus a cell for its 95% range.</p>
  </div>

  <div class="card">
    <h2 id="dot-title"></h2>
    <p class="sub" id="dot-sub"></p>
    <div class="legend" id="dot-legend"></div>
    <div class="scroll"><svg id="dots" role="img"></svg></div>
    <p class="note">Tokens per correct answer already includes the cost of failures: it is all output tokens spent
    divided by the number of correct answers. The axis is logarithmic, so each gridline step is a multiple, not a fixed amount.</p>
    <details><summary>Show these numbers as a table</summary><div class="scroll"><table id="dot-table"></table></div></details>
  </div>
</div></div>
<div id="tip" role="status"></div>
<script>
const P = __PAYLOAD__;
const $ = id => document.getElementById(id);
const css = v => getComputedStyle(document.querySelector('.viz-root')).getPropertyValue(v).trim();
const fmtInt = v => v == null ? 'n/a' : Math.round(v).toLocaleString('en-US');
const fmtUsd = v => v == null ? 'n/a' : '$' + (v < 0.1 ? v.toFixed(4) : v.toFixed(3));
const fmtMetric = (metric, v) => metric === 'cost_per_correct' ? fmtUsd(v) : fmtInt(v);
function wilson(k, n) {
  if (!n) return 'n/a';
  const z = 1.96, p = k / n, d = 1 + z * z / n;
  const c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
  return Math.round(Math.max(0, c - h) * 100) + '\u2013' + Math.round(Math.min(1, c + h) * 100) + '%';
}
const tip = $('tip');
function showTip(html, x, y) {
  tip.innerHTML = html; tip.style.display = 'block';
  const r = tip.getBoundingClientRect();
  tip.style.left = Math.max(8, Math.min(x + 14, innerWidth - r.width - 8)) + 'px';
  tip.style.top = Math.max(8, Math.min(y + 14, innerHeight - r.height - 8)) + 'px';
}
const hideTip = () => { tip.style.display = 'none'; };
function bindTip(el, html) {
  el.addEventListener('mousemove', e => showTip(html, e.clientX, e.clientY));
  el.addEventListener('mouseleave', hideTip);
  el.addEventListener('focus', () => { const r = el.getBoundingClientRect(); showTip(html, r.right, r.top); });
  el.addEventListener('blur', hideTip);
}

// ---------- filters
P.efforts.forEach(e => $('f-effort').add(new Option(e[0].toUpperCase() + e.slice(1), e)));
$('f-effort').value = P.efforts.includes('medium') ? 'medium' : P.efforts[0];
P.cats.forEach(c => $('f-cat').add(new Option(c.name, c.id)));
if (P.cats.some(c => c.id === 'coding_hard')) $('f-cat').value = 'coding_hard';
$('when').textContent = '__DATE__';

// ---------- heatmap: success rate, 60% .. 100% in five steps
const BANDS = [[0, 'under 70%'], [0.7, '70\u201379%'], [0.8, '80\u201389%'], [0.9, '90\u201399%'], [1, '100%']];
const band = r => r >= 1 ? 4 : r >= 0.9 ? 3 : r >= 0.8 ? 2 : r >= 0.7 ? 1 : 0;
function drawHeat() {
  const e = $('f-effort').value, t = $('heat');
  const dark = getComputedStyle(document.querySelector('.viz-root')).colorScheme === 'dark';
  $('heat-sub').textContent = 'Effort level: ' + e + '. ' + (dark ? 'Lighter' : 'Darker') +
    ' means a higher share correct; the cells that stand out are the misses.';
  let h = '<thead><tr><th></th>' + P.cats.map(c => '<th scope="col">' + c.name + '</th>').join('') + '</tr></thead><tbody>';
  P.models.forEach(m => {
    h += '<tr><th class="row" scope="row">' + m.name + '</th>';
    P.cats.forEach(c => {
      const x = (P.data[e][m.id] || {})[c.id];
      if (!x) { h += '<td class="cell" style="background:var(--empty);color:var(--text-secondary)">\u2013</td>'; return; }
      const b = band(x.rate);
      h += '<td class="cell" tabindex="0" data-m="' + m.id + '" data-c="' + c.id + '" style="background:var(--heat-' + b +
        ');color:var(--heat-ink-' + b + ')">' + x.k + '/' + x.n + '</td>';
    });
    h += '</tr>';
  });
  t.innerHTML = h + '</tbody>';
  t.querySelectorAll('td[data-m]').forEach(td => {
    const m = P.models.find(v => v.id === td.dataset.m), c = P.cats.find(v => v.id === td.dataset.c);
    const x = P.data[e][m.id][c.id];
    bindTip(td, '<b>' + m.name + '</b> \u00b7 ' + c.name + ' \u00b7 ' + e + ' effort<br>' +
      x.k + ' of ' + x.n + ' correct (' + Math.round(x.rate * 100) + '%)<br><span class="k">95% range</span> ' + wilson(x.k, x.n) +
      '<br><span class="k">Output tokens per correct</span> ' + fmtInt(x.tok_per_correct) +
      '<br><span class="k">Cost per correct</span> ' + fmtUsd(x.cost_per_correct));
  });
  $('heat-legend').innerHTML = 'Share correct: ' + BANDS.map((b, i) =>
    '<span><span class="sw" style="background:var(--heat-' + i + ')"></span>' + b[1] + '</span>').join('');
}

// ---------- dot plot: one row per model, one dot per effort, log x axis
const NS = 'http://www.w3.org/2000/svg';
const el = (tag, attrs, text) => { const n = document.createElementNS(NS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]); if (text != null) n.textContent = text; return n; };
function niceTicks(lo, hi) {
  const out = [];
  for (let p = Math.floor(Math.log10(lo)); p <= Math.ceil(Math.log10(hi)); p++)
    for (const m of [1, 3]) { const v = m * Math.pow(10, p); if (v >= lo * 0.999 && v <= hi * 1.001) out.push(v); }
  return out;
}
function compact(metric, v) {
  if (metric === 'cost_per_correct') return '$' + (v >= 1 ? v.toFixed(0) : String(+v.toPrecision(1)));
  return v >= 1000 ? (v / 1000) + 'K' : String(v);
}
function drawDots() {
  const cat = $('f-cat').value, metric = $('f-metric').value;
  const catName = P.cats.find(c => c.id === cat).name;
  const metricName = $('f-metric').selectedOptions[0].text;
  $('dot-title').textContent = metricName + ': ' + catName;
  $('dot-sub').textContent = 'One row per model, one dot per effort level. Further left is cheaper. ' +
    'The figure on the right is the cheapest level for that model.';
  $('dot-legend').innerHTML = 'Effort: ' + P.efforts.map(e =>
    '<span><span class="dot" style="background:var(--e-' + e + ')"></span>' + e + '</span>').join('');
  const vals = [];
  P.models.forEach(m => P.efforts.forEach(e => { const x = (P.data[e][m.id] || {})[cat]; if (x && x[metric] > 0) vals.push(x[metric]); }));
  const svg = $('dots'); svg.innerHTML = '';
  if (!vals.length) { svg.setAttribute('height', 0); return; }
  const left = 110, right = 150, rowH = 30, top = 26, W = 960;
  const H = top + P.models.length * rowH + 10;
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.style.width = '100%'; svg.style.minWidth = '620px'; svg.style.height = 'auto';
  svg.setAttribute('aria-label', metricName + ' for ' + catName + ', by model and effort');
  let lo = Math.min(...vals), hi = Math.max(...vals);
  const lo10 = Math.pow(10, Math.floor(Math.log10(lo))), hi10 = Math.pow(10, Math.ceil(Math.log10(hi)));
  lo = lo >= 3 * lo10 ? 3 * lo10 : lo10; hi = hi <= 3 * hi10 / 10 ? 3 * hi10 / 10 : hi10;
  const x = v => left + (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo)) * (W - left - right);
  niceTicks(lo, hi).forEach(v => {
    svg.append(el('line', {x1: x(v), x2: x(v), y1: top - 6, y2: H - 10, stroke: css('--grid'), 'stroke-width': 1}));
    svg.append(el('text', {x: x(v), y: 12, 'text-anchor': 'middle'}, compact(metric, v)));
  });
  const surface = css('--surface-1');
  P.models.forEach((m, i) => {
    const cy = top + i * rowH + rowH / 2;
    svg.append(el('text', {x: left - 12, y: cy + 4, 'text-anchor': 'end', class: 'name'}, m.name));
    const pts = P.efforts.map(e => ({e, x: (P.data[e][m.id] || {})[cat]})).filter(p => p.x && p.x[metric] > 0);
    if (!pts.length) { svg.append(el('text', {x: left + 4, y: cy + 4}, 'no correct answers')); return; }
    const xs = pts.map(p => x(p.x[metric]));
    svg.append(el('line', {x1: Math.min(...xs), x2: Math.max(...xs), y1: cy, y2: cy, stroke: css('--axis'), 'stroke-width': 2, 'stroke-linecap': 'round'}));
    pts.forEach(p => svg.append(el('circle', {cx: x(p.x[metric]), cy, r: 6, fill: css('--e-' + p.e), stroke: surface, 'stroke-width': 2})));
    const best = pts.reduce((a, b) => b.x[metric] < a.x[metric] ? b : a);
    svg.append(el('text', {x: W - right + 14, y: cy + 4, class: 'best'}, fmtMetric(metric, best.x[metric]) + ' at ' + best.e));
    const hit = el('rect', {x: left - 4, y: cy - rowH / 2, width: W - left - right + 8, height: rowH, class: 'hit', tabindex: 0});
    bindTip(hit, '<b>' + m.name + '</b> \u00b7 ' + catName + '<br>' + P.efforts.map(e => {
      const v = (P.data[e][m.id] || {})[cat];
      return '<span class="dot" style="background:var(--e-' + e + ')"></span>' + e + ': ' +
        (v ? fmtMetric(metric, v[metric]) + ' <span class="k">(' + v.k + '/' + v.n + ' correct)</span>' : 'not run');
    }).join('<br>'));
    svg.append(hit);
  });
  let t = '<thead><tr><th>Model</th>' + P.efforts.map(e => '<th>' + e + '</th><th>' + e + ' correct</th>').join('') + '</tr></thead><tbody>';
  P.models.forEach(m => { t += '<tr><td>' + m.name + '</td>' + P.efforts.map(e => {
    const v = (P.data[e][m.id] || {})[cat];
    return v ? '<td>' + fmtMetric(metric, v[metric]) + '</td><td>' + v.k + '/' + v.n + '</td>' : '<td>n/a</td><td>n/a</td>';
  }).join('') + '</tr>'; });
  $('dot-table').innerHTML = t + '</tbody>';
}
function drawAll() { drawHeat(); drawDots(); }
['f-effort', 'f-cat', 'f-metric'].forEach(id => $(id).addEventListener('change', drawAll));
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', drawAll);
drawAll();
</script>
</body>
</html>
"""

from datetime import date  # noqa: E402

out = HTML.replace("__PAYLOAD__", json.dumps(payload)).replace(
    "__DATE__", date.today().strftime("%-d %B %Y"))
(HERE / "charts.html").write_text(out)
print(f"Wrote {HERE / 'charts.html'}: {len(models)} models, {len(cats)} task types, "
      f"efforts {efforts}")
