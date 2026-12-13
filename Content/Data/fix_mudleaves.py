"""fix_mudleaves.py - dry out the green weeds in Content/Textures/T_MudLeaves.png (R57 bug fix).

The R52 wear patches rendered PINK-MAUVE (top-10 #2, wear_bag.png / lawn_closeup.png): the
texture mixes warm brown soil with GREEN weeds, so FSAreaBuilder's Tint = color / mean(texture)
had to boost B 3.6x against R 1.87x to reach the calibrated brown mean - which pushed every
soil/weed pixel to (156,114,114) grey-pink instead of the photo's warm dirt
((125,112,89) dummy ground ... (203,171,136) gate path). The average albedo was always right
(builder: mean(tex*tint) == color); only the per-pixel hue was wrong.

Fix: map EVERY pixel to the dominant soil brown's hue, preserving its luminance exactly, so the
texture is unambiguously warm and any channel-balanced tint keeps it warm. Per-pixel mapping
keeps the tile seamless (wrap columns/rows stay adjacent) and the 1024^2 8-bit format the
FS.Textures.TilingPngs unit test + FSAreaBuilder loader require. Re-run after any re-download
of the texture, then update TEX_MEAN in Content/Data/import_yard_meshes.py.
"""
import numpy as np
from PIL import Image
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "Content", "Textures", "T_MudLeaves.png")
# Dominant soil brown of the scan (sampled from a clean dirt patch); every pixel is re-hued to it.
REF = np.array([117.0, 82.0, 61.0])
LUM = np.array([0.299, 0.587, 0.114])
REF_L = float(REF @ LUM)


def srgb_to_linear(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def main():
    img = np.asarray(Image.open(PATH).convert("RGB")).astype(np.float64)
    before = img.mean(axis=(0, 1))
    L = img @ LUM                                  # perceptual luminance per pixel
    out = np.clip(REF[None, None, :] * (L / REF_L)[..., None], 0, 255)
    Image.fromarray(out.astype(np.uint8), "RGB").save(PATH)
    lin = srgb_to_linear(out)
    mean = lin.mean(axis=(0, 1))
    print(f"T_MudLeaves dried: sRGB mean {before.round(1)} -> {out.mean(axis=(0, 1)).round(1)}")
    print(f"linear mean: {tuple(round(float(v), 4) for v in mean)}  <- update TEX_MEAN")
    # Predicted render for the calibrated wear_dirt colour: mean albedo == colour by construction;
    # per-pixel = tex_linear * (colour / mean).
    colour = np.array([0.26, 0.20, 0.13])
    tint = colour / mean
    print(f"tint for wear_dirt [0.26,0.20,0.13]: {tint.round(3)}")
    soil = srgb_to_linear(np.array([[[117.0, 82.0, 61.0]]]))[0, 0]
    got = np.clip(np.where(soil * tint <= 0.0031308, 12.92 * soil * tint,
                           1.055 * (soil * tint) ** (1 / 2.4) - 0.055), 0, 1) * 255
    print(f"soil pixel renders {got.round(0)} sRGB (photo dirt 125,112,89 .. 203,171,136)")


if __name__ == "__main__":
    main()
