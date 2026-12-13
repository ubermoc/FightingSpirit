"""Build loop/latest_round.png: reference on top, then 3 renders of the current progress.
Usage: python tools/round_pictures.py --root <project> --run <round run dir> --round N --verdict kept|thrown
Sources (first match inside the run's tests/<stamp>/ folder): area_refcam/refcam.png, smoke/smoke.png, gas_basics/gas_basics.png.
Also copies each round's montage to loop/pictures/round-NNN.png (survives run-dir cleanup)."""
import argparse, glob, os, shutil
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--run", required=True)
ap.add_argument("--round", type=int, default=0); ap.add_argument("--verdict", default="")
a = ap.parse_args()
ref = os.path.join(a.root, "loop", "reference", "training_yard.jpg")
tests = sorted(glob.glob(os.path.join(a.run, "tests", "*")) + glob.glob(os.path.join(a.run, "*", "tests", "*")))
shots = []
for sub, name in (("area_refcam", "refcam.png"), ("smoke", "smoke.png"), ("gas_basics", "gas_basics.png")):
    hit = None
    for t in reversed(tests):
        p = os.path.join(t, sub, name)
        if os.path.isfile(p): hit = p; break
    shots.append((sub, hit))
W, H = 960, 540
tiles = [("REFERENCE", ref)] + [(f"RENDER: {s}", p) for s, p in shots]
canvas = Image.new("RGB", (W * 2, (H + 28) * 2), (18, 18, 18))
d = ImageDraw.Draw(canvas)
for i, (label, p) in enumerate(tiles):
    x, y = (i % 2) * W, (i // 2) * (H + 28)
    d.text((x + 8, y + 8), label + (f"   round {a.round} {a.verdict}" if i == 1 else ""), fill=(255, 255, 255))
    if p and os.path.isfile(p):
        canvas.paste(Image.open(p).convert("RGB").resize((W, H)), (x, y + 28))
    else:
        d.text((x + 8, y + 40), "(no picture produced this round)", fill=(255, 120, 120))
out = os.path.join(a.root, "loop", "latest_round.png")
canvas.save(out)
os.makedirs(os.path.join(a.root, "loop", "pictures"), exist_ok=True)
shutil.copy(out, os.path.join(a.root, "loop", "pictures", f"round-{a.round:03d}.png"))
print(out)
