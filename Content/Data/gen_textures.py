#!/usr/bin/env python3
"""S8 step (1): procedural tiling textures for the Training Yard (fix_plan.md, owner asked 2026-12-12).

Writes four seamlessly-tiling 1024x1024 sRGB albedo PNGs into Content/Textures/:
  T_Wood.png     plank bands + horizontal grain  (cabin walls, deck, pergola slats)
  T_Shingle.png  staggered shingle rows          (cabin roof)
  T_Grass.png    mottled turf + blade strokes    (ground)
  T_Stone.png    toroidal fieldstone cells       (chimney, ring stones, path)

Every feature is drawn on a torus (features drawn with wrap copies, noise sampled
from a periodic torus grid, all periods divide 1024), so the images wrap
seamlessly in both axes; FS.Textures.TilingPngs asserts size + seam continuity.
Deterministic: fixed seeds, no clock. Run:  python Content/Data/gen_textures.py
(works from any cwd; paths resolve off __file__).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 1024
OUT = Path(__file__).resolve().parents[2] / "Content" / "Textures"


def torus_noise(rng, grid, octaves=4, gain=0.5):
    """Value noise on a torus: bilinear-interpolated random grid, periodic in both axes.

    `grid` cells span the image; any integer grid keeps the result SIZE-periodic
    (the sample coordinate wraps at the edge), which is what makes the textures tile.
    """
    out = np.zeros((SIZE, SIZE), np.float32)
    amp, total, g = 1.0, 0.0, grid
    c = (np.arange(SIZE) + 0.5) * (g / SIZE)          # same coordinate ramp for x and y
    for _ in range(octaves):
        n = rng.random((g, g)).astype(np.float32)
        i0 = np.floor(c).astype(np.int64) % g
        i1 = (i0 + 1) % g
        f = c - np.floor(c)
        f = f * f * (3.0 - 2.0 * f)                   # smoothstep
        fy = f[:, None]
        fx = f[None, :]
        v = (n[np.ix_(i0, i0)] * (1 - fx) + n[np.ix_(i0, i1)] * fx) * (1 - fy) \
          + (n[np.ix_(i1, i0)] * (1 - fx) + n[np.ix_(i1, i1)] * fx) * fy
        out += amp * v
        total += amp
        amp *= gain
        g *= 2
    return out / total


def wrap_draw(img, xs, ys, color):
    """Assign pixels with 8-way wrap copies so strokes crossing an edge stay periodic."""
    for dx in (-SIZE, 0, SIZE):
        for dy in (-SIZE, 0, SIZE):
            xx = (xs + dx) % SIZE
            yy = (ys + dy) % SIZE
            img[yy, xx] = color


def make_wood():
    rng = np.random.default_rng(101)
    base = np.array([150, 112, 78], np.float32)       # warm weathered brown
    y = np.arange(SIZE)
    plank = SIZE // 8                                  # 8 planks of 128 px
    q = (y + plank // 2) % plank                      # plank phase; hard features kept off the tile edge (phase 0)
    row_tint = (rng.random(SIZE // plank) - 0.5) * 26.0
    img = np.repeat(base[None, None, :], SIZE, 0).repeat(SIZE, 1).astype(np.float32)
    img += row_tint[((y + plank // 2) // plank) % (SIZE // plank)][:, None, None]
    streak = torus_noise(rng, 8, octaves=3)
    streak = streak[(y * 6) % SIZE]                   # row y samples streak row 6y -> horizontal grain
    grain = 0.6 * streak + 0.4 * torus_noise(rng, 4, octaves=3)
    img *= (0.86 + 0.28 * grain)[..., None]
    img[q < 2] *= 0.55                                # dark plank gap (period 128 | 1024, never at the edge)
    img[q == 2] *= 1.06                               # faint highlight under the gap
    return img


def make_shingle():
    rng = np.random.default_rng(202)
    base = np.array([122, 82, 64], np.float32)        # brown shingle
    y, x = np.arange(SIZE), np.arange(SIZE)
    rh = sw = SIZE // 8                               # 8 rows x 8 shingles, half-drop stagger
    qy = (y + rh // 2) % rh                          # row phase; gap kept off the tile edge
    off = ((y // rh) % 2) * (sw // 2)                 # per-row stagger; parity repeats every 2 rows (8 | 1024)
    qx = (x[None, :] - off[:, None] + sw // 4) % sw   # quarter-period shift: gap never at x=0 for either stagger
    img = np.repeat(base[None, None, :], SIZE, 0).repeat(SIZE, 1).astype(np.float32)
    img *= (0.86 + 0.14 * (0.5 - 0.5 * np.cos(2 * np.pi * (qy - 1.5) / rh)))[:, None, None]  # lip shadow, smooth
    img *= (0.90 + 0.20 * torus_noise(rng, 16, octaves=4))[..., None]                        # weathering mottle
    img[(qy < 3) | (qx < 3)] *= 0.45                  # gaps between rows and shingles
    return img


def make_grass():
    rng = np.random.default_rng(303)
    base = np.array([104, 138, 66], np.float32)       # olive turf
    img = np.repeat(base[None, None, :], SIZE, 0).repeat(SIZE, 1).astype(np.float32)
    img *= (0.88 + 0.24 * torus_noise(rng, 16, octaves=5))[..., None]
    img[..., 1] *= 0.94 + 0.12 * torus_noise(rng, 8, octaves=3)   # patchy green variation
    for _ in range(9000):                             # blade strokes, drawn with wrap copies
        bx, by = rng.integers(0, SIZE, 2)
        ang = rng.uniform(0, 2 * np.pi)
        ln = rng.integers(6, 15)
        t = np.arange(ln)
        xs = (bx + t * np.cos(ang)).astype(np.int64)
        ys = (by + t * np.sin(ang)).astype(np.int64)
        shade = rng.uniform(0.7, 1.3)
        wrap_draw(img, xs, ys, np.clip(base * shade, 0, 255))
    return img


def make_stone():
    rng = np.random.default_rng(404)
    base = np.array([150, 143, 130], np.float32)      # warm fieldstone grey
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    cells = []
    while len(cells) < 26:                            # Poisson-ish: min toroidal spacing kills sliver cells
        cx, cy = rng.random(2) * SIZE
        if all(min(abs(cx - px), SIZE - abs(cx - px)) > 110 or min(abs(cy - py), SIZE - abs(cy - py)) > 110
               for px, py in cells):
            cells.append((cx, cy))
    cells = np.array(cells)
    tint = 0.82 + 0.36 * rng.random(26)
    d1 = np.full((SIZE, SIZE), np.inf, np.float32)
    d2 = np.full((SIZE, SIZE), np.inf, np.float32)
    id1 = np.zeros((SIZE, SIZE), np.int64)
    for i, (cx, cy) in enumerate(cells):
        dx = np.abs(x - cx)
        dy = np.abs(y - cy)
        dx = np.minimum(dx, SIZE - dx)               # toroidal distance -> periodic cells
        dy = np.minimum(dy, SIZE - dy)
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        d1 = np.where(closer, d, d1)
        id1 = np.where(closer, i, id1)
    img = np.repeat(base[None, None, :], SIZE, 0).repeat(SIZE, 1).astype(np.float32)
    img *= tint[id1][..., None]
    img *= (0.93 + 0.14 * torus_noise(rng, 16, octaves=4))[..., None]
    img[(d2 - d1) < 4.0] *= 0.72                     # mortar joints between cells
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("T_Wood", make_wood), ("T_Shingle", make_shingle),
                     ("T_Grass", make_grass), ("T_Stone", make_stone)):
        img = np.clip(fn(), 0, 255).astype(np.uint8)
        path = OUT / f"{name}.png"
        Image.fromarray(img, "RGB").save(path)
        mean = img.reshape(-1, 3).mean(0)
        print(f"{path.name}: {img.shape[1]}x{img.shape[0]}  mean RGB ({mean[0]:.0f},{mean[1]:.0f},{mean[2]:.0f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
