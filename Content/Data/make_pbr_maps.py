"""make_pbr_maps.py - PBR map pipeline (R67 introduced it inline, R68 made it reusable).

Poly Haven nor_dx + roughness (2k) -> Content/Textures/T_<Stem>_NM.png / T_<Stem>_R.png,
1024 8-bit RGB (the BGRA8 loader rejects 16-bit; FS.Textures.TilingPngs pins the pool).
nor_dx = UE tangent-space convention, no channel flip. Rough PNGs can be 16-bit (I;16):
rescale *255/65535 (R67 gotcha - naive convert-to-RGB saturates to white).
--rotate ccw applies np.rot90 k=1 so the maps match a ROTATED albedo (T_FenceRail is
T_FencePost rotated CCW, verified MAD 0.0 in R68; same rule as T_CabinSiding in R67).
Prints the R32 seam pre-check (mean |col0-col1023| / |row0-row1023| vs max(15, 4*max-adjacent))
so FS.Textures.TilingPngs does not fail the suite after the fact.

usage: python Content/Data/make_pbr_maps.py <polyhaven_pack_id> <TextureStem> [--rotate ccw]
"""
import io
import json
import os
import sys
import urllib.request

from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "Content", "Textures")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FightingSpirit-loop (local tooling)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def to_1024(raw):
    """Any PNG/JPG -> 1024 8-bit RGB numpy (16-bit rough rescaled, not clipped)."""
    im = Image.open(io.BytesIO(raw))
    if im.mode in ("I;16", "I", "I;16B", "I;16L"):
        a = np.asarray(im).astype(np.float64)
        scale = 65535.0 if a.max() > 255 else 255.0
        a = np.clip(np.rint(a * 255.0 / scale), 0, 255).astype(np.uint8)
        im = Image.fromarray(a)
    elif im.mode != "RGB":
        im = im.convert("RGB")
    if im.mode != "RGB":
        im = im.convert("RGB")  # 16-bit rescale above can land in L mode
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.LANCZOS)
    return np.asarray(im, dtype=np.uint8)


def seam_check(a):
    """Mirror FS.Textures.TilingPngs (FSTests.cpp FSTextureTest): per-channel mean abs diff
    between wrapped columns/rows vs max(15, 4 * max adjacent pair); std around 128 > 5."""
    ai = a.astype(np.int32)
    col_wrap = float(np.abs(ai[:, 0] - ai[:, 1023]).mean())
    row_wrap = float(np.abs(ai[0] - ai[1023]).mean())
    max_adj = max(float(np.abs(np.diff(ai, axis=1)).mean(axis=(0, 2)).max()),
                  float(np.abs(np.diff(ai, axis=0)).mean(axis=(0, 2)).max()))
    std = float(np.sqrt(((ai - 128.0) ** 2).mean()))
    tol = max(15.0, 4.0 * max_adj)
    ok = col_wrap <= tol and row_wrap <= tol and std > 5.0
    print(f"    seam: col {col_wrap:.2f} row {row_wrap:.2f} maxadj {max_adj:.2f} tol {tol:.2f} std {std:.1f} {'OK' if ok else 'FAIL'}")
    return ok


def main():
    pack, stem = sys.argv[1], sys.argv[2]
    rotate = "--rotate" in sys.argv and sys.argv[sys.argv.index("--rotate") + 1] == "ccw"
    files = json.loads(fetch(f"https://api.polyhaven.com/files/{pack}"))
    out_ok = True
    for suffix, keys in (("_NM", ("nor_dx",)), ("_R", ("rough", "Rough"))):
        entry = None
        for key in keys:
            entry = files.get(key)
            if entry is not None:
                break
        if entry is None:
            raise SystemExit(f"{pack}: no '{'/'.join(keys)}' map in the files API")
        key = next(k for k in keys if files.get(k) is entry)
        url = entry["2k"]["png"]["url"] if "2k" in entry else entry["1k"]["png"]["url"]
        a = to_1024(fetch(url))
        if rotate:
            a = np.rot90(a, 1)  # CCW, matches the albedo rotation (verified empirically)
        path = os.path.join(TEX_DIR, f"{stem}{suffix}.png")
        Image.fromarray(a).save(path)
        print(f"  {os.path.basename(path)} <- {pack}/{key} {'(rot ccw)' if rotate else '(raw)'}")
        out_ok &= seam_check(a)
    return 0 if out_ok else 1


if __name__ == "__main__":
    sys.exit(main())
