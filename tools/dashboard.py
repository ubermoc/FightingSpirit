"""Loop dashboard: python tools/dashboard.py [--root <main checkout>] [--out loop/dashboard.html]

Self-contained HTML (images inlined as base64): reference vs latest area_refcam render (and its compare.png),
visual score history from loop/scores.csv as an inline SVG chart, the last 10 rounds from loop/runner.log,
and the loop state (round, job, fails in a row, best score).
"""
import argparse
import base64
import csv
import glob
import html
import io
import json
import os
import re
import sys

from PIL import Image


def img_tag(path, width=640, alt=""):
    if not path or not os.path.isfile(path):
        return f'<div class="missing">{html.escape(alt)}: no image yet</div>'
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width * 1.5:
            im = im.resize((int(width * 1.5), int(im.height * width * 1.5 / im.width)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
    b = base64.b64encode(buf.getvalue()).decode()
    return f'<figure><img src="data:image/jpeg;base64,{b}" width="{width}" alt="{html.escape(alt)}"><figcaption>{html.escape(alt)}<br><small>{html.escape(path)}</small></figcaption></figure>'


def read_scores(path):
    rows = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rows.append(r)
    return rows


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def chart_svg(rows, w=900, h=260):
    pts = [(int(fnum(r.get("round")) or 0), fnum(r.get("score")), r.get("verdict", ""), fnum(r.get("critic"))) for r in rows]
    pts = [p for p in pts if p[1] is not None]
    if not pts:
        return '<div class="missing">no visual scores yet (loop/scores.csv)</div>'
    pad = 40
    rmin, rmax = min(p[0] for p in pts), max(p[0] for p in pts)
    span = max(1, rmax - rmin)
    def X(r):
        return pad + (w - 2 * pad) * (r - rmin) / span
    def Y(s):
        return h - pad - (h - 2 * pad) * s / 100.0
    parts = [f'<svg width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" style="background:#1b1f24">']
    for s in (0, 25, 50, 75, 100):
        parts.append(f'<line x1="{pad}" x2="{w - pad}" y1="{Y(s):.1f}" y2="{Y(s):.1f}" stroke="#333"/>'
                     f'<text x="6" y="{Y(s) + 4:.1f}" fill="#999" font-size="11">{s}</text>')
    best, bpts = None, []
    for p in pts:
        if p[2] == "kept":
            best = p[1] if best is None else max(best, p[1])
        if best is not None:
            bpts.append((X(p[0]), Y(best)))
    line = " ".join(f"{X(p[0]):.1f},{Y(p[1]):.1f}" for p in pts)
    parts.append(f'<polyline points="{line}" fill="none" stroke="#5aa9e6" stroke-width="2"/>')
    if bpts:
        parts.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in bpts) + '" fill="none" stroke="#7bd389" stroke-dasharray="4 3"/>')
    for p in pts:
        col = "#7bd389" if p[2] == "kept" else "#e66"
        tip = f"round {p[0]}: score {p[1]}" + (f", critic {p[3]}" if p[3] is not None else "") + f" ({p[2]})"
        parts.append(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="4" fill="{col}"><title>{html.escape(tip)}</title></circle>')
        if p[3] is not None:
            parts.append(f'<rect x="{X(p[0]) - 3:.1f}" y="{Y(p[3] * 10) - 3:.1f}" width="6" height="6" fill="#f2c14e"><title>critic {p[3]}/10 (x10)</title></rect>')
    parts.append(f'<text x="{pad}" y="{h - 10}" fill="#999" font-size="11">round {rmin}</text>'
                 f'<text x="{w - pad - 60}" y="{h - 10}" fill="#999" font-size="11">round {rmax}</text>')
    parts.append("</svg>")
    return "".join(parts)


def last_rounds(log_path, n=10):
    if not os.path.isfile(log_path):
        return []
    with open(log_path, encoding="utf-8-sig", errors="replace") as f:
        lines = [l.rstrip() for l in f]
    rounds = {}
    order = []
    for l in lines:
        m = re.search(r"Round (\d+)", l)
        if not m:
            continue
        k = int(m.group(1))
        if k not in rounds:
            rounds[k] = []
            order.append(k)
        rounds[k].append(l)
    return [(k, rounds[k]) for k in order[-n:]][::-1]


def latest_render(runs_dir):
    cands = glob.glob(os.path.join(runs_dir, "**", "area_refcam", "*.png"), recursive=True)
    cands = [c for c in cands if os.path.basename(c) != "compare.png"]
    if not cands:
        return None, None
    shot = max(cands, key=os.path.getmtime)
    d = os.path.dirname(shot)
    comp = os.path.join(d, "compare.png")
    return shot, (comp if os.path.isfile(comp) else None)


def build(root, out):
    loop = os.path.join(root, "loop")
    ref = os.path.join(loop, "reference", "training_yard.jpg")
    render, compare = latest_render(os.path.join(loop, "runs"))
    rows = read_scores(os.path.join(loop, "scores.csv"))
    state = {}
    try:
        with open(os.path.join(loop, "state.json"), encoding="utf-8-sig") as f:
            state = json.load(f)
    except Exception:
        pass
    best = ""
    try:
        with open(os.path.join(loop, "visual_best.txt"), encoding="utf-8-sig") as f:
            best = f.read().strip()
    except Exception:
        pass
    running = os.path.isfile(os.path.join(loop, "RUNNING"))
    stopping = os.path.isfile(os.path.join(loop, "STOP"))
    rounds_html = []
    for k, ls in last_rounds(os.path.join(loop, "runner.log")):
        verdict = "kept" if any("kept" in l for l in ls) else ("thrown" if any("THROWN" in l for l in ls) else "running")
        rounds_html.append(f'<details class="{verdict}"><summary>Round {k} - {verdict}</summary><pre>'
                           + html.escape("\n".join(ls[-30:])) + "</pre></details>")
    table = "".join(
        f"<tr><td>{html.escape(r.get('round', ''))}</td><td>{html.escape(r.get('job', ''))}</td><td>{html.escape(r.get('verdict', ''))}</td>"
        f"<td>{html.escape(r.get('score', ''))}</td><td>{html.escape(r.get('critic', ''))}</td><td>{html.escape(r.get('time', ''))}</td></tr>"
        for r in rows[-15:][::-1])
    status = "RUNNING" if running else "not running"
    if stopping:
        status += " (STOP requested)"
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Fighting Spirit loop</title>
<style>body{{background:#111418;color:#ddd;font:14px Segoe UI,Arial,sans-serif;margin:20px}}
h1,h2{{color:#fff}} figure{{display:inline-block;margin:0 12px 12px 0}} img{{border:1px solid #333}}
figcaption small{{color:#777}} .missing{{display:inline-block;width:640px;height:120px;border:1px dashed #555;color:#888;padding:10px}}
table{{border-collapse:collapse}} td,th{{border:1px solid #333;padding:3px 8px}} pre{{white-space:pre-wrap;font-size:12px}}
details.kept summary{{color:#7bd389}} details.thrown summary{{color:#e66}} .k{{color:#999}}</style></head><body>
<h1>Fighting Spirit - autonomous loop</h1>
<p><span class="k">status</span> {html.escape(status)} &nbsp; <span class="k">round</span> {html.escape(str(state.get('round', '-')))}
 &nbsp; <span class="k">fails in a row</span> {html.escape(str(state.get('fails_in_row', '-')))}
 &nbsp; <span class="k">best visual score</span> {html.escape(best or '-')}
 &nbsp; <span class="k">model</span> {html.escape(str(state.get('model', '-')))}
 &nbsp; <span class="k">area converged</span> {html.escape(str(state.get('converged', False)))}</p>
<h2>Reference vs latest render</h2>
{img_tag(ref, 560, 'reference')}{img_tag(render, 560, 'latest area_refcam render')}
{img_tag(compare, 1200, 'compare (reference | render | heat map)') if compare else ''}
<h2>Visual score history</h2>
<p class="k">blue = score per round, dots green kept / red thrown, dashed = best kept, yellow squares = critic x10</p>
{chart_svg(rows)}
<table><tr><th>round</th><th>job</th><th>verdict</th><th>score</th><th>critic</th><th>time</th></tr>{table}</table>
<h2>Last 10 rounds (runner.log)</h2>
{''.join(rounds_html) or '<p class="missing">no rounds yet</p>'}
</body></html>"""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    root_default = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--root", default=root_default)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = a.out or os.path.join(a.root, "loop", "dashboard.html")
    print("DASHBOARD", build(a.root, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
