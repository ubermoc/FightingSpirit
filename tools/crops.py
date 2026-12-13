"""Object crop compare: reference vs render, one labelled side-by-side sheet per region, at full resolution.

Usage:
  python tools/crops.py ref.jpg render.png --out dir [--spec loop/reference/training_yard.spec.json] [--only a,b]
Writes:
  dir/<name>.png    REFERENCE crop | RENDER crop (same frame fractions, labelled; small crops are upscaled x2/x3
                    so detail is visible - never blurred)
  dir/crops.json    {"crops": [{name, box, similarity, ssim, color, edges, sheet, note}], "worst": [3 names]}
  dir/contact.png   every sheet in one overview picture
Prints "CROPS worst: a 31.2 | b 35.0 | c 38.4" (lowest similarity first) and one line per crop.

Regions come from the spec's "crops" key: {name: {"box": [x0, y0, x1, y1] in frame fractions, "note": "..."}}.
Similarity (0..100) is measured at CROP resolution (no 160x90 blur), reusing tools/score.py functions:
  ssim   SSIM of the grayscale crops at full crop resolution (capped at 640 px wide)
  color  mean CIE-Lab colour per cell of a 4x4 grid inside the crop, 1 - deltaE/50 averaged
  edges  Pearson correlation of Sobel magnitude on an 8x8 grid inside the crop (shape / construction lines)
  similarity = 100 * (0.40 ssim + 0.35 color + 0.25 edges)
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SPEC = os.path.join(ROOT, "loop", "reference", "training_yard.spec.json")
CROP_WEIGHTS = {"ssim": 0.40, "color": 0.35, "edges": 0.25}
MAX_MEASURE_W = 640      # measurement cap (keeps SSIM fast); sheets keep full resolution
MIN_SHEET_H = 360        # crops smaller than this are upscaled by an integer factor on the sheet
LABEL_H = 26


def load_spec_crops(spec_path):
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    crops = spec.get("crops") or {}
    out = []
    for name, c in crops.items():
        box = c["box"] if isinstance(c, dict) else c
        note = c.get("note", "") if isinstance(c, dict) else ""
        x0, y0, x1, y1 = [float(v) for v in box]
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise ValueError(f"crop {name}: box {box} must be frame fractions with x0<x1, y0<y1")
        out.append({"name": name, "box": [x0, y0, x1, y1], "note": note})
    return out


def crop_frac(im, box):
    w, h = im.size
    x0, y0, x1, y1 = box
    return im.crop((int(round(x0 * w)), int(round(y0 * h)), int(round(x1 * w)), int(round(y1 * h))))


def _edge_sim(gx, gy, grid=(8, 8)):
    ex = score.cell_means(score.sobel_mag(gx), *grid).ravel()
    ey = score.cell_means(score.sobel_mag(gy), *grid).ravel()
    if ex.std() < 1e-6 or ey.std() < 1e-6:
        return 1.0 if np.allclose(ex, ey, atol=1e-3) else 0.0
    return max(0.0, float(np.corrcoef(ex, ey)[0, 1]))


def similarity(ref_crop, ren_crop):
    """Compare two crops at crop resolution. Returns dict of components (0..1) and similarity (0..100)."""
    w = min(ref_crop.width, ren_crop.width, MAX_MEASURE_W)
    h = max(8, round(w * ref_crop.height / ref_crop.width))
    w = max(8, w)
    a = ref_crop.resize((w, h), Image.Resampling.LANCZOS)
    b = ren_crop.resize((w, h), Image.Resampling.LANCZOS)
    ga = np.asarray(a.convert("L"), dtype=np.float64)
    gb = np.asarray(b.convert("L"), dtype=np.float64)
    ssim = float(np.clip(score.ssim_map(ga, gb).mean(), 0, 1))
    grid = (min(4, h), min(4, w))
    la, lb = score.cell_means(score.srgb_to_lab(a), *grid), score.cell_means(score.srgb_to_lab(b), *grid)
    dE = np.linalg.norm(la - lb, axis=-1)
    color = float(np.clip(1 - dE / 50.0, 0, 1).mean())
    edges = _edge_sim(ga, gb, (min(8, h), min(8, w)))
    sim = 100 * (CROP_WEIGHTS["ssim"] * ssim + CROP_WEIGHTS["color"] * color + CROP_WEIGHTS["edges"] * edges)
    hint = score.describe(score.cell_means(score.srgb_to_lab(a), 1, 1)[0, 0],
                          score.cell_means(score.srgb_to_lab(b), 1, 1)[0, 0])
    if sim >= 85 and hint.startswith("colour close"):
        hint = "close match"
    elif hint.startswith("colour close"):
        hint = "colour close; shapes/construction differ"
    return {"similarity": round(sim, 2), "ssim": round(ssim, 4), "color": round(color, 4),
            "edges": round(edges, 4), "hint": hint}


def make_sheet(name, ref_crop, ren_crop, sim, note=""):
    """REFERENCE | RENDER side by side at the reference crop's resolution (render crop scaled to the same size)."""
    w, h = ref_crop.size
    ren = ren_crop.resize((w, h), Image.Resampling.LANCZOS) if ren_crop.size != (w, h) else ren_crop
    ref = ref_crop
    k = 1
    while h * k < MIN_SHEET_H and k < 4:
        k += 1
    if k > 1:
        ref = ref.resize((w * k, h * k), Image.Resampling.LANCZOS)
        ren = ren.resize((w * k, h * k), Image.Resampling.LANCZOS)
    gap = 6
    sw, sh = ref.width * 2 + gap, ref.height + LABEL_H
    out = Image.new("RGB", (sw, sh), (20, 20, 20))
    out.paste(ref, (0, LABEL_H))
    out.paste(ren, (ref.width + gap, LABEL_H))
    d = ImageDraw.Draw(out)
    up = f" (x{k})" if k > 1 else ""
    d.text((6, 7), f"REFERENCE  {name}{up}", fill=(255, 255, 255))
    d.text((ref.width + gap + 6, 7), f"RENDER  {name}  similarity {sim:.1f}{up}", fill=(255, 220, 120))
    return out


def make_contact(sheets, path, width=1600):
    thumbs = []
    for name, im in sheets:
        t = im.copy()
        t.thumbnail((width // 2 - 8, 400), Image.Resampling.LANCZOS)
        thumbs.append(t)
    cols = 2
    rows = (len(thumbs) + cols - 1) // cols
    cell_w = width // cols
    row_h = [max([t.height for t in thumbs[r * cols:(r + 1) * cols]] + [1]) + 6 for r in range(rows)]
    out = Image.new("RGB", (width, max(1, sum(row_h))), (10, 10, 10))
    y = 0
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            if i < len(thumbs):
                out.paste(thumbs[i], (c * cell_w + 3, y + 3))
        y += row_h[r]
    out.save(path)


def run(ref_path, ren_path, out_dir, spec_path=DEFAULT_SPEC, only=None):
    os.makedirs(out_dir, exist_ok=True)
    with Image.open(ref_path) as f:
        ref = f.convert("RGB")
    with Image.open(ren_path) as f:
        ren = f.convert("RGB")
    crops = load_spec_crops(spec_path)
    if only:
        crops = [c for c in crops if c["name"] in only]
    records, sheets = [], []
    for c in crops:
        rc, nc = crop_frac(ref, c["box"]), crop_frac(ren, c["box"])
        m = similarity(rc, nc)
        sheet = make_sheet(c["name"], rc, nc, m["similarity"], c["note"])
        sp = os.path.join(out_dir, c["name"] + ".png")
        sheet.save(sp)
        sheets.append((c["name"], sheet))
        records.append(dict(name=c["name"], box=c["box"], note=c["note"], sheet=os.path.abspath(sp), **m))
    worst = [r["name"] for r in sorted(records, key=lambda r: r["similarity"])[:3]]
    result = {"reference": os.path.abspath(ref_path), "render": os.path.abspath(ren_path),
              "weights": CROP_WEIGHTS, "crops": records, "worst": worst}
    with open(os.path.join(out_dir, "crops.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    if sheets:
        make_contact(sheets, os.path.join(out_dir, "contact.png"))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("--out", required=True)
    ap.add_argument("--spec", default=DEFAULT_SPEC)
    ap.add_argument("--only", default="", help="comma-separated crop names")
    a = ap.parse_args(argv)
    for p in (a.ref, a.render, a.spec):
        if not os.path.isfile(p):
            print(f"CROPS ERROR missing file {p}")
            return 2
    only = [s.strip() for s in a.only.split(",") if s.strip()] or None
    res = run(a.ref, a.render, a.out, a.spec, only)
    by = {r["name"]: r for r in res["crops"]}
    print("CROPS worst: " + " | ".join(f"{n} {by[n]['similarity']:.1f}" for n in res["worst"]))
    for r in sorted(res["crops"], key=lambda r: r["similarity"]):
        print(f"  {r['name']:<18} {r['similarity']:5.1f}  ssim {r['ssim']:.3f} color {r['color']:.3f} "
              f"edges {r['edges']:.3f}  {r['hint']}  -> {r['sheet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
