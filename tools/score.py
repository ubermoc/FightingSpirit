"""Objective visual score: how close is a render to the reference picture (PLAN contract 3c).

Usage:
  python tools/score.py ref.jpg render.png --out dir      -> dir/score.json + dir/compare.png, prints "VISUAL SCORE n"
  python tools/score.py --stats a.png [b.png ...]         -> one line per image: "<path> mean=.. std=.. black=0|1"

Both images are resized to 640x360. Components (each 0..1):
  ssim   structure: SSIM of the grayscale images downscaled to 160x90 and blurred (Gaussian window, numpy only)
  color  region colour: mean CIE-Lab colour per cell of a 4x4 grid, 1 - deltaE/50 averaged
  hist   colour histogram intersection (8x8x8 RGB bins)
  edges  edge layout: Pearson correlation of Sobel magnitude (on 80x45) averaged on a 16x9 grid
score = 100 * (0.35 ssim + 0.30 color + 0.15 hist + 0.20 edges)
worst_regions = the 4 grid cells (4x4) that differ most, with a plain-words location and a hint.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 640, 360
GRID = 4                     # colour / worst-region grid (rows x cols)
EDGE_GRID = (9, 16)          # rows, cols for the edge-layout map
STRUCT_SCALE, STRUCT_BLUR = 4, 1.0   # SSIM on 160x90, blur 1 px: rewards layout, ignores leaf texture
EDGE_SCALE = 8                       # Sobel on 80x45
WEIGHTS = {"ssim": 0.35, "color": 0.30, "hist": 0.15, "edges": 0.20}
ROW_NAMES = ["top", "upper", "lower", "bottom"]
COL_NAMES = ["left", "centre-left", "centre-right", "right"]


def load(path):
    with Image.open(path) as f:
        im = f.convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    return im


def gray(im, scale=1, blur=0.0):
    """Grayscale, downscaled by `scale` (layout matters, not foliage texture), optionally blurred."""
    g = im.convert("L")
    if scale > 1:
        g = g.resize((W // scale, H // scale), Image.Resampling.BILINEAR)
    if blur > 0:
        g = g.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(g, dtype=np.float64)


def _gauss_kernel(sigma=1.5, radius=5):
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    k = np.exp(-(x * x) / (2 * sigma * sigma))
    return k / k.sum()


def _filt(a, k):
    """Separable 2-D convolution with edge padding ('same' size)."""
    r = len(k) // 2
    p = np.pad(a, r, mode="edge")
    # rows
    t = np.zeros((p.shape[0], a.shape[1]))
    for i, w in enumerate(k):
        t += w * p[:, i:i + a.shape[1]]
    out = np.zeros(a.shape)
    for i, w in enumerate(k):
        out += w * t[i:i + a.shape[0], :]
    return out


def ssim_map(x, y):
    """Standard SSIM (Wang et al. 2004) on 0..255 images, Gaussian sigma 1.5."""
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    k = _gauss_kernel()
    mx, my = _filt(x, k), _filt(y, k)
    sxx = _filt(x * x, k) - mx * mx
    syy = _filt(y * y, k) - my * my
    sxy = _filt(x * y, k) - mx * my
    num = (2 * mx * my + C1) * (2 * sxy + C2)
    den = (mx * mx + my * my + C1) * (sxx + syy + C2)
    return num / den


def srgb_to_lab(im):
    a = np.asarray(im, dtype=np.float64) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = a @ M.T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    e = 216 / 24389
    f = np.where(xyz > e, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, A, B], axis=-1)


def cell_means(a, rows, cols):
    h, w = a.shape[0], a.shape[1]
    out = np.zeros((rows, cols) + a.shape[2:])
    for r in range(rows):
        for c in range(cols):
            out[r, c] = a[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols].mean(axis=(0, 1))
    return out


def hist_similarity(a, b, bins=8):
    def h(im):
        q = (np.asarray(im, dtype=np.int32) * bins) // 256
        idx = q[..., 0] * bins * bins + q[..., 1] * bins + q[..., 2]
        hh = np.bincount(idx.ravel(), minlength=bins ** 3).astype(np.float64)
        return hh / hh.sum()
    return float(np.minimum(h(a), h(b)).sum())


def sobel_mag(g):
    p = np.pad(g, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return np.hypot(gx, gy)


def edge_similarity(gx, gy):
    """gx, gy: grayscale arrays already at the edge resolution (W/8 x H/8)."""
    ex = cell_means(sobel_mag(gx), *EDGE_GRID).ravel()
    ey = cell_means(sobel_mag(gy), *EDGE_GRID).ravel()
    if ex.std() < 1e-6 or ey.std() < 1e-6:
        # one image has no edge layout at all; identical flat images count as a match
        return 1.0 if np.allclose(ex, ey, atol=1e-3) else 0.0
    r = float(np.corrcoef(ex, ey)[0, 1])
    return max(0.0, r)


def describe(ref_lab, ren_lab):
    """Plain-words hint for what is wrong with a cell's colour."""
    dL, dA, dB = (ren_lab - ref_lab)
    hints = []
    if dL > 8:
        hints.append("render too bright")
    elif dL < -8:
        hints.append("render too dark")
    if dA > 8:
        hints.append("too red/magenta")
    elif dA < -8:
        hints.append("too green")
    if dB > 8:
        hints.append("too yellow/warm")
    elif dB < -8:
        hints.append("too blue/cool")
    return ", ".join(hints) if hints else "colour close; shapes/layout differ"


def lab_to_rgb255(lab):
    L, A, B = lab
    fy = (L + 16) / 116
    fx, fz = fy + A / 500, fy - B / 200
    e = 216 / 24389
    def finv(t):
        return t ** 3 if t ** 3 > e else (116 * t - 16) / (24389 / 27)
    xyz = np.array([finv(fx) * 0.95047, finv(fy), finv(fz) * 1.08883])
    M = np.array([[3.2404542, -1.5371385, -0.4985314],
                  [-0.9692660, 1.8760108, 0.0415560],
                  [0.0556434, -0.2040259, 1.0572252]])
    rgb = np.clip(M @ xyz, 0, 1)
    rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
    return [int(round(v * 255)) for v in rgb]


def score_images(ref_path, ren_path):
    ref, ren = load(ref_path), load(ren_path)
    gr, gn = gray(ref, STRUCT_SCALE, STRUCT_BLUR), gray(ren, STRUCT_SCALE, STRUCT_BLUR)
    smap = ssim_map(gr, gn)
    ssim = float(np.clip(smap.mean(), 0, 1))
    lab_r, lab_n = srgb_to_lab(ref), srgb_to_lab(ren)
    cr, cn = cell_means(lab_r, GRID, GRID), cell_means(lab_n, GRID, GRID)
    dE = np.linalg.norm(cr - cn, axis=-1)                 # GRID x GRID
    cell_color = np.clip(1 - dE / 50.0, 0, 1)
    color = float(cell_color.mean())
    hist = hist_similarity(ref, ren)
    edges = edge_similarity(gray(ref, EDGE_SCALE), gray(ren, EDGE_SCALE))
    total = 100 * (WEIGHTS["ssim"] * ssim + WEIGHTS["color"] * color + WEIGHTS["hist"] * hist + WEIGHTS["edges"] * edges)
    cell_ssim = np.clip(cell_means(smap, GRID, GRID), 0, 1)
    delta = 0.5 * (1 - cell_ssim) + 0.5 * (1 - cell_color)   # 0 = same, 1 = completely different
    cells = []
    for r in range(GRID):
        for c in range(GRID):
            cells.append({
                "cell": f"{ROW_NAMES[r]}-{COL_NAMES[c]}",
                "row": r, "col": c,
                "delta": round(float(delta[r, c]), 4),
                "ssim": round(float(cell_ssim[r, c]), 4),
                "deltaE": round(float(dE[r, c]), 2),
                "ref_rgb": lab_to_rgb255(cr[r, c]),
                "render_rgb": lab_to_rgb255(cn[r, c]),
                "hint": describe(cr[r, c], cn[r, c]),
            })
    worst = sorted(cells, key=lambda d: -float(d["delta"]))[:4]
    result = {
        "score": round(float(total), 2),
        "ssim": round(ssim, 4), "color": round(color, 4), "hist": round(hist, 4), "edges": round(edges, 4),
        "weights": WEIGHTS,
        "worst_regions": worst,
        "grid": {"rows": GRID, "cols": GRID, "row_names": ROW_NAMES, "col_names": COL_NAMES},
        "reference": os.path.abspath(ref_path), "render": os.path.abspath(ren_path),
    }
    return result, ref, ren, delta


def make_compare(ref, ren, delta, worst, path):
    out = Image.new("RGB", (W * 3, H + 22), (20, 20, 20))
    out.paste(ref, (0, 22))
    out.paste(ren, (W, 22))
    heat = ren.convert("L").convert("RGB")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cw, ch = W / GRID, H / GRID
    for r in range(GRID):
        for c in range(GRID):
            v = float(delta[r, c])
            d.rectangle([c * cw, r * ch, (c + 1) * cw - 1, (r + 1) * ch - 1],
                        fill=(int(255 * v), int(255 * (1 - v)), 0, 150), outline=(255, 255, 255, 120))
            d.text((c * cw + 4, r * ch + 4), f"{v:.2f}", fill=(255, 255, 255, 255))
    heat = Image.alpha_composite(heat.convert("RGBA"), ov).convert("RGB")
    hd = ImageDraw.Draw(heat)
    for i, wcell in enumerate(worst):
        x0, y0 = wcell["col"] * cw, wcell["row"] * ch
        hd.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], outline=(255, 0, 255), width=3)
        hd.text((x0 + 4, y0 + ch - 14), f"#{i + 1} {wcell['cell']}", fill=(255, 255, 255))
    out.paste(heat, (2 * W, 22))
    t = ImageDraw.Draw(out)
    t.text((6, 5), "REFERENCE", fill=(255, 255, 255))
    t.text((W + 6, 5), "RENDER", fill=(255, 255, 255))
    t.text((2 * W + 6, 5), "DIFFERENCE (red = most wrong, #1-#4 = worst regions)", fill=(255, 255, 255))
    out.save(path)


def image_stats(path):
    with Image.open(path) as f:
        a = np.asarray(f.convert("L"), dtype=np.float64)
    mean, std = float(a.mean()), float(a.std())
    return mean, std, int(mean < 8 and std < 4)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", default=None)
    ap.add_argument("--stats", action="store_true", help="print mean/std/black for each image and exit")
    a = ap.parse_args(argv)
    if a.stats:
        bad = 0
        for p in a.images:
            try:
                m, s, b = image_stats(p)
                print(f"{p} mean={m:.1f} std={s:.1f} black={b}")
                bad += b
            except Exception as e:  # unreadable PNG counts as bad
                print(f"{p} unreadable={e} black=1")
                bad += 1
        return 1 if bad else 0
    if len(a.images) != 2:
        ap.error("need exactly: ref render")
    ref_p, ren_p = a.images
    out = a.out or os.path.dirname(os.path.abspath(ren_p))
    os.makedirs(out, exist_ok=True)
    result, ref, ren, delta = score_images(ref_p, ren_p)
    with open(os.path.join(out, "score.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    make_compare(ref, ren, delta, result["worst_regions"], os.path.join(out, "compare.png"))
    print(f"VISUAL SCORE {result['score']:.1f}  (ssim {result['ssim']:.3f} color {result['color']:.3f} "
          f"hist {result['hist']:.3f} edges {result['edges']:.3f})")
    for i, wcell in enumerate(result["worst_regions"]):
        print(f"  worst #{i + 1}: {wcell['cell']} delta {wcell['delta']:.2f} - {wcell['hint']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
