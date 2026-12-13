"""Independent visual critic (PLAN section 1, improvement 1).

A FRESH session (Claude Code CLI, or a local OpenAI-compatible vision model) sees only: the reference picture, the
render, optional object crop sheets from tools/crops.py and the rubric below (which embeds the owner's art-brief
checklist). It never sees the builder's conversation, and the builder never sees this prompt.

Usage:
  python tools/critic.py ref.jpg render.png --out dir [--crops CROPDIR | sheet.png ...] [--dry-run]
                         [--model opus | gufo/<model id>] [--timeout 600] [--brief loop/reference/training_yard.brief.md]
Writes dir/critic.json:
  {scores:{layout,props,proportions,palette,lighting} 0-10, overall 0-10, top_fixes:[1-6 strings],
   detail?:{crop name: {score 0-10, note}}, ok, error?, cost_usd?, crops?:[sheet paths]}
Prints "CRITIC <overall>" (or "CRITIC ERROR <why>"). Exit 0 when a valid verdict was written.
--crops: a tools/crops.py output dir (its crops.json picks the CRITIC_CROPS sheets) or explicit sheet PNGs.
--dry-run writes dir/critic_prompt.txt and does not call any model.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

CLAUDE = os.environ.get("FS_CLAUDE", r"C:\Users\Ubermoc\.local\bin\claude.exe")
# Local OpenAI-compatible servers, keyed by the provider prefix of --model ("gufo/<model id>").
LOCAL_URLS = {"gufo": "http://127.0.0.1:8081/v1", "strata": "http://127.0.0.1:8080/v1"}
KEYS = ("layout", "props", "proportions", "palette", "lighting")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_BRIEF = os.path.join(ROOT, "loop", "reference", "training_yard.brief.md")
IMAGE_W = 1536           # full-frame images are sent at this width (local backend; Claude reads the files)
CROP_W = 1024            # crop sheets are capped at this width for the local backend
MAX_FIXES = 6
# The 6 crops the critic always sees (roof/porch, deck, equipment, ring, lawn, garden), in this order.
CRITIC_CROPS = ["cabin_roof", "side_deck", "bag_stand", "sand_ring", "lawn_fg", "garden_beds"]

RUBRIC = """\
Rubric (score each 0-10; 10 = indistinguishable in that respect, 5 = recognisably the same place but clearly off,
0 = nothing in common). Judge likeness to the photo, including CONSTRUCTION and SURFACE DETAIL, not just placement.
- layout: composition from the same elevated three-quarter camera (about 10 m high, looking down about 13 deg, facing
  across the yard): where the cabin (left-centre), raised deck (right of cabin), sand sparring ring (lower right), pergola /
  shelter and climbing frame (right), plum-blossom post grid (foreground), fences + plank gate (foreground), gravel drive
  (lower left) and the background (garden rows, orchard, willows, pasture, hills) sit in the frame.
- props: are the key props present, recognisable AND built like the real thing: log cabin with steep shingle gable roof,
  stacked stone chimney on its right gable, covered front porch with posts/railing/steps, raised deck with steps, wooden
  wing-chun dummy, A-frame with hanging light canvas heavy bag, tall wrapped striking posts, plum-blossom stump grid, round
  sand ring edged with stones, pergola with bench/table, agility/climbing frame, split-rail fences with plank gate, gravel
  drive, flower beds. A tinted box, sphere or cylinder standing in for an object does NOT count as that object (score
  props <= 4 while most props are plain primitives).
- proportions: sizes relative to a 180 cm human: door ~200 cm, porch rail ~95 cm, fence ~110-120 cm, heavy bag bottom
  ~90 cm, deck ~40 cm high, plum posts 50-100 cm, striking posts 120-180 cm, ring 6-7 m across. Anything that looks
  doll-house sized or giant scores low.
- palette: saturated greens, weathered grey-brown wood, brown shingles, pale sand, grey fieldstone, hazy pale sky; and
  surfaces that READ as their material (grass blades and colour variation, wood grain / plank gaps, shingle courses,
  irregular stones) rather than flat tints or one tiled texture.
- lighting: warm low sun from back-left, soft long shadows, light haze / aerial perspective, peaceful mood.
Calibration: 8.5+ overall only when, in the crop sheets too, the objects read as the real thing (right silhouette,
construction and surface), not just the right place and colour.
"""

CONSTRUCTION = """\
Construction checklist from the owner's art brief (check each against the photo):
- Cabin roof: ONE continuous gable plane from the ridge down over cabin AND porch (no separate flat porch roof), ridge
  left-right, gable end facing right, ~35-40 deg pitch, 40 cm eaves with dark fascia, rake boards, rear wing with a small
  stoop roof on one post, fine staggered shingle courses in warm taupe-brown.
- Walls: vertical board-and-batten with dark gaps; six-pane windows with pale trim; plank doors.
- Chimney: rounded fieldstone outside the right gable, wider base, stepped shoulder, thin cap, 1.5 m above the ridge.
- Porch: six square posts, 95 cm rail with close vertical balusters, board floor, three steps at the left-front corner,
  lush flower bed (hydrangea, lavender, black-eyed susans) along the front.
- Side deck: 40 cm low plank platform with visible gaps, rim board, two separate two-tread step boxes.
- Bag stand: two A-frame end supports of round timbers with a single top beam ~2.6 m; cream canvas bag on a rope,
  bottom ~90 cm; worn dirt below. Wing chun dummy: red-brown round trunk with 3 arms and a leg on a splayed stand.
- Striking posts: three round posts wrapped in tan rope bands. Stump field: 10-12 round stumps 50-110 cm, irregular rows.
- Staff racks: two A-frame racks with leaning staffs/poles. Pergola: rough round posts with knee braces, ragged
  brushwood/thatch roof on poles, benches, table, barrel, blue bucket, tub, tools.
- Sand ring: pale raked sand level with the grass, bordered by ~60 HALF-BURIED irregular river stones (not spheres).
- Grass: real blades/tufts with colour variation and bare wear patches, not a printed floor texture; meadows longer
  and yellower. Gravel drive with visible stones; flat irregular stepping-stone slabs.
- Fences: split-rail post-and-rail, weathered grey, plank gate of vertical boards.
- Garden: straight 3D crop rows in dark brown soil furrows running diagonally, kale/cabbage/lettuce colours, stakes and
  twine trellis, golden grain strip. Orchard: rows of small round fruit trees; two weeping willows.
- Background: 3-4 overlapping hazy ridge layers fading to blue-grey, pale sky, valley mist; no flat horizon or disc edge.
"""

SCHEMA = """\
Reply with ONLY this JSON object and nothing else (no code fence, no prose):
{{"scores": {{"layout": 0, "props": 0, "proportions": 0, "palette": 0, "lighting": 0}}, "overall": 0,
 "top_fixes": ["...", "...", "..."]{detail_schema}}}
top_fixes: 3 to 6 entries."""

DETAIL_SCHEMA = """,
 "detail": {{"<crop name>": {{"score": 0, "note": "what is wrong with its shape / construction / surface"}}}}"""

FIXES = """\
Then name the {n} most valuable concrete fixes for the render, most important first. Each fix must name the object
(e.g. "Cabin roof", "Sand ring stones", "Heavy-bag A-frame", "Grass", "Garden rows", "Pergola", "Fence", "Hills") and say
what to change in plain measurable words (move, raise, scale, recolour to X, add, remove, rebuild as ...). Prefer fixes to
shape, construction and surface detail over small placement nudges once the layout is close, e.g.
"Sand ring stones: replace the white spheres with ~60 half-buried flattened irregular grey-tan stones 20-30 cm".
"""

PROMPT = """\
You are an independent art director judging how closely a 3D game render matches a reference photo.
Open ALL image files below with your Read tool and look at them carefully before answering:
  REFERENCE: {ref}
  RENDER:    {render}
{crop_list}Do not open, edit or run anything else. Do not explain your process.

{rubric}
{construction}{brief8}
{fixes}
{schema}
"""

LOCAL_PROMPT = """\
You are an independent art director judging how closely a 3D game render matches a reference photo.
The FIRST image is the REFERENCE, the SECOND image is the RENDER (same camera).{crop_intro} Look at all of them carefully.

{rubric}
{construction}{brief8}
{fixes}
{schema}
"""


def brief_section8(path=DEFAULT_BRIEF):
    """The owner's 'most wrong right now' list (section 8 of the brief), or '' when the brief is missing."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return ""
    m = re.search(r"^## 8\..*?(?=^## \d|\Z)", text, re.S | re.M)
    return ("\nOwner's list of what is most wrong (weigh these heavily):\n" + m.group(0).strip() + "\n") if m else ""


def pick_crop_sheets(crops):
    """crops: list of paths (a crops.py output dir, or sheet PNGs). Returns [(name, path, similarity or None)]."""
    out = []
    for c in crops or []:
        if os.path.isdir(c):
            cj = os.path.join(c, "crops.json")
            recs = []
            if os.path.isfile(cj):
                with open(cj, encoding="utf-8") as f:
                    recs = json.load(f).get("crops", [])
            by = {r["name"]: r for r in recs}
            for n in CRITIC_CROPS:
                r = by.get(n)
                sheet = (r or {}).get("sheet") or os.path.join(c, n + ".png")
                if os.path.isfile(sheet):
                    out.append((n, sheet, (r or {}).get("similarity")))
        elif os.path.isfile(c):
            out.append((os.path.splitext(os.path.basename(c))[0], c, None))
    return out


def _parts(sheets, brief):
    crop_names = [n for n, _, _ in sheets]
    return dict(rubric=RUBRIC, construction=CONSTRUCTION, brief8=brief_section8(brief),
                fixes=FIXES.format(n="3 to 6"),
                schema=SCHEMA.format(detail_schema=DETAIL_SCHEMA if crop_names else ""))


def crop_lines(sheets, with_paths):
    lines = []
    for i, (n, p, sim) in enumerate(sheets):
        s = f" (pixel similarity {sim:.0f}/100)" if sim is not None else ""
        lines.append(f"  CROP {i + 1} {n}{s}" + (f": {os.path.abspath(p)}" if with_paths else ""))
    return "\n".join(lines)


def image_data_url(path, width=IMAGE_W):
    """Downscale to `width` px (never upscale) and return a JPEG data URL for a local model."""
    import base64
    import io
    from PIL import Image
    with Image.open(path) as f:
        im = f.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_local_prompt(sheets=(), brief=DEFAULT_BRIEF):
    intro = ""
    if sheets:
        intro = (f" The next {len(sheets)} images are object CROP SHEETS, each REFERENCE crop (left) | RENDER crop"
                 " (right) of the same frame region, in this order:\n" + crop_lines(sheets, False) +
                 "\nUse the crops to judge construction and surface detail; add a 'detail' entry per crop name.")
    return LOCAL_PROMPT.format(crop_intro=intro, **_parts(sheets, brief))


def run_local(model, ref, render, timeout, out_dir, sheets=(), brief=DEFAULT_BRIEF):
    """Ask a local OpenAI-compatible vision model (fresh request, no project context). Returns reply text."""
    import urllib.request
    provider, _, model_id = model.partition("/")
    base = os.environ.get("FS_CRITIC_URL") or LOCAL_URLS.get(provider)
    if not base:
        raise ValueError(f"unknown local provider '{provider}' (known: {', '.join(LOCAL_URLS)})")
    content = [{"type": "text", "text": build_local_prompt(sheets, brief)},
               {"type": "image_url", "image_url": {"url": image_data_url(ref)}},
               {"type": "image_url", "image_url": {"url": image_data_url(render)}}]
    for _, sp, _ in sheets:
        content.append({"type": "image_url", "image_url": {"url": image_data_url(sp, CROP_W)}})
    body = {"model": model_id, "temperature": 0.2, "max_tokens": 32768,
            "messages": [{"role": "user", "content": content}]}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    with open(os.path.join(out_dir, "critic_raw.txt"), "w", encoding="utf-8") as f:
        f.write(raw)
    msg = json.loads(raw)["choices"][0]["message"]
    text = msg.get("content") or ""
    # Thinking models may put everything in reasoning_content and leave content empty.
    if '"scores"' not in text:
        text = text + "\n" + (msg.get("reasoning_content") or "")
    return text


def build_prompt(ref, render, sheets=(), brief=DEFAULT_BRIEF):
    cl = ""
    if sheets:
        cl = ("CROP SHEETS (each is REFERENCE crop on the left | RENDER crop on the right, same frame region; use them to"
              " judge construction and surface detail and add a 'detail' entry per crop name):\n"
              + crop_lines(sheets, True) + "\n")
    return PROMPT.format(ref=os.path.abspath(ref), render=os.path.abspath(render), crop_list=cl, **_parts(sheets, brief))


def extract_json(text):
    """Find the last {...} object containing 'scores' in free text."""
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    text = re.sub(r"```(?:json)?", "", text)
    found = None
    for m in re.finditer(r"\{", text):
        s = m.start()
        depth = 0
        for i in range(s, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    chunk = text[s:i + 1]
                    if '"scores"' in chunk:
                        try:
                            found = json.loads(chunk)
                        except Exception:
                            pass
                    break
    if found is None:
        raise ValueError("no JSON verdict in critic reply")
    return found


def validate(v):
    """Accepts the old schema (3 fixes, no detail) and the new one (up to 6 fixes, optional per-crop detail)."""
    sc = v.get("scores") or {}
    out = {"scores": {}, "overall": None, "top_fixes": []}
    for k in KEYS:
        x = float(sc[k])
        if not 0 <= x <= 10:
            raise ValueError(f"score {k}={x} out of range")
        out["scores"][k] = x
    ov = v.get("overall")
    out["overall"] = float(ov) if ov is not None else round(sum(out["scores"].values()) / len(KEYS), 2)
    if not 0 <= out["overall"] <= 10:
        raise ValueError(f"overall={out['overall']} out of range")
    fixes = [str(f) for f in (v.get("top_fixes") or []) if str(f).strip()]
    if len(fixes) < 1:
        raise ValueError("no top_fixes")
    out["top_fixes"] = fixes[:MAX_FIXES]
    det = v.get("detail")
    if isinstance(det, dict) and det:
        clean = {}
        for name, d in det.items():
            if isinstance(d, dict):
                e = {}
                try:
                    if d.get("score") is not None:
                        e["score"] = max(0.0, min(10.0, float(d["score"])))
                except (TypeError, ValueError):
                    pass
                if d.get("note"):
                    e["note"] = str(d["note"])[:400]
                if e:
                    clean[str(name)] = e
            elif isinstance(d, (int, float)):
                clean[str(name)] = {"score": max(0.0, min(10.0, float(d)))}
            elif str(d).strip():
                clean[str(name)] = {"note": str(d)[:400]}
        if clean:
            out["detail"] = clean
    return out


def report(rec, result_path):
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2)
    if rec["ok"]:
        print(f"CRITIC {rec['overall']:.1f}  " + " ".join(f"{k} {rec['scores'][k]:.0f}" for k in KEYS))
        for i, fx in enumerate(rec["top_fixes"]):
            print(f"  fix #{i + 1}: {fx}")
        for name, d in (rec.get("detail") or {}).items():
            sc = f"{d['score']:.0f}" if "score" in d else "-"
            print(f"  detail {name}: {sc} {d.get('note', '')}")
        return 0
    print("CRITIC ERROR " + rec.get("error", "unknown"))
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--crops", nargs="*", default=[], help="tools/crops.py output dir, or crop sheet PNGs")
    ap.add_argument("--brief", default=DEFAULT_BRIEF)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for p in (a.ref, a.render):
        if not os.path.isfile(p):
            print(f"CRITIC ERROR missing image {p}")
            return 2
    sheets = pick_crop_sheets(a.crops)
    local = "/" in a.model   # local model, e.g. gufo/Swift-Qwen4-35B-A3B-Q4_K_XL
    prompt = build_local_prompt(sheets, a.brief) if local else build_prompt(a.ref, a.render, sheets, a.brief)
    with open(os.path.join(a.out, "critic_prompt.txt"), "w", encoding="utf-8") as f:
        f.write(prompt)
        if local:
            f.write("\n[images: reference, render" + "".join(f", {n}" for n, _, _ in sheets) + "]\n")
    result_path = os.path.join(a.out, "critic.json")
    if a.dry_run:
        print("CRITIC DRY-RUN prompt written to", os.path.join(a.out, "critic_prompt.txt"),
              f"({len(sheets)} crop sheets)")
        return 0
    rec = {"ok": False, "reference": os.path.abspath(a.ref), "render": os.path.abspath(a.render), "model": a.model,
           "crops": [os.path.abspath(sp) for _, sp, _ in sheets]}
    if local:
        rec["cost_usd"] = 0
        try:
            rec.update(validate(extract_json(run_local(a.model, a.ref, a.render, a.timeout, a.out, sheets, a.brief))))
            rec["ok"] = True
        except Exception as e:  # noqa: BLE001 - recorded, never fatal to the loop
            rec["error"] = str(e)[:500]
        return report(rec, result_path)
    exe = CLAUDE if os.path.isfile(CLAUDE) else (shutil.which("claude") or "claude")
    # A neutral working dir: the critic must not see the project (no AGENTS.md / CLAUDE.md / builder context).
    work = os.path.join(a.out, "critic_cwd")
    os.makedirs(work, exist_ok=True)
    img_dirs = sorted({os.path.dirname(os.path.abspath(p)) for p in [a.ref, a.render] + [sp for _, sp, _ in sheets]})
    cmd = [exe, "-p", "--model", a.model, "--output-format", "json", "--dangerously-skip-permissions"]
    for d in img_dirs:
        cmd += ["--add-dir", d]
    try:
        cp = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                            timeout=a.timeout, cwd=work)
        raw = cp.stdout
        with open(os.path.join(a.out, "critic_raw.txt"), "w", encoding="utf-8") as f:
            f.write(raw + "\n--- stderr ---\n" + (cp.stderr or ""))
        try:
            env = json.loads(raw)
            text = env.get("result", "") if isinstance(env, dict) else raw
            rec["cost_usd"] = env.get("total_cost_usd") if isinstance(env, dict) else None
            if isinstance(env, dict) and env.get("is_error"):
                raise ValueError("CLI reported an error: " + str(text)[:300])
        except json.JSONDecodeError:
            text = raw
        rec.update(validate(extract_json(text)))
        rec["ok"] = True
    except subprocess.TimeoutExpired:
        rec["error"] = f"critic timed out after {a.timeout}s"
    except Exception as e:  # noqa: BLE001 - any failure is recorded, never fatal to the loop
        rec["error"] = str(e)[:500]
    return report(rec, result_path)


if __name__ == "__main__":
    sys.exit(main())
