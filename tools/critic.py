"""Independent visual critic (PLAN section 1, improvement 1).

A FRESH Claude Code CLI session sees only: the reference picture, the render and the rubric below.
It never sees the builder's conversation, and the builder never sees this prompt.

Usage:
  python tools/critic.py ref.jpg render.png --out dir [--dry-run] [--model opus] [--timeout 600]
Writes dir/critic.json:
  {scores:{layout,props,proportions,palette,lighting} 0-10, overall 0-10, top_fixes:[3 strings], ok, error?, cost_usd?}
Prints "CRITIC <overall>" (or "CRITIC ERROR <why>"). Exit 0 when a valid verdict was written.
--dry-run writes dir/critic_prompt.txt and does not call the CLI.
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

RUBRIC = """\
Rubric (score each 0-10; 10 = indistinguishable in that respect, 5 = recognisably the same place but clearly off,
0 = nothing in common). The render is an early greybox/stylised 3D scene, so judge the property, not photo-realism.
- layout: composition from the same elevated three-quarter camera (about 10 m high, looking down about 13 deg, facing
  across the yard): where the cabin (left-centre), raised deck (right of cabin), sand sparring ring (lower right), pergola /
  shelter and climbing frame (right), plum-blossom post grid (foreground), fences + plank gate (foreground), gravel drive
  (lower left) and the background (garden rows, orchard, willows, pasture, hills) sit in the frame.
- props: are the key props present and recognisable: log cabin with steep shingle gable roof, stacked stone chimney on
  its right gable, covered front porch with posts/railing/steps, raised deck with steps, wooden wing-chun dummy, A-frame
  with hanging light canvas heavy bag, tall wrapped striking posts, plum-blossom stump grid, round sand ring edged with
  stones, pergola with bench/table, agility/climbing frame, split-rail fences with plank gate, gravel drive, flower beds.
- proportions: sizes relative to a 180 cm human: door ~200 cm, porch rail ~95 cm, fence ~110-120 cm, heavy bag bottom
  ~90 cm, deck ~40 cm high, plum posts 50-100 cm, striking posts 120-180 cm, ring 6-7 m across. Anything that looks
  doll-house sized or giant scores low.
- palette: saturated greens, weathered grey-brown wood, brown shingles, pale sand, grey fieldstone, hazy pale sky.
- lighting: warm low sun from back-left, soft long shadows, light haze / aerial perspective, peaceful mood.
"""

PROMPT = """\
You are an independent art director judging how closely a 3D game render matches a reference picture.
Open BOTH image files with your Read tool and look at them carefully before answering:
  REFERENCE: {ref}
  RENDER:    {render}
Do not open, edit or run anything else. Do not explain your process.

{rubric}
Then name the 3 most valuable concrete fixes for the render, most important first. Each fix must name the object
(e.g. "Cabin", "Cabin roof", "Sand ring", "Pergola", "Plum posts", "Fence", "Sun", "Fog", "Hills") and say what to change
in plain measurable words (move left/right/forward, raise, scale, recolour to X, add, remove), e.g.
"Sand ring: move it ~4 m right and closer to the camera so it fills the lower-right quarter".

Reply with ONLY this JSON object and nothing else (no code fence, no prose):
{{"scores": {{"layout": 0, "props": 0, "proportions": 0, "palette": 0, "lighting": 0}}, "overall": 0,
 "top_fixes": ["...", "...", "..."]}}
"""


LOCAL_PROMPT = """\
You are an independent art director judging how closely a 3D game render matches a reference picture.
The FIRST image is the REFERENCE, the SECOND image is the RENDER. Look at both carefully.

{rubric}
Then name the 3 most valuable concrete fixes for the render, most important first. Each fix must name the object
(e.g. "Cabin", "Cabin roof", "Sand ring", "Pergola", "Plum posts", "Fence", "Sun", "Fog", "Hills") and say what to change
in plain measurable words (move left/right/forward, raise, scale, recolour to X, add, remove).

Reply with ONLY this JSON object and nothing else (no code fence, no prose):
{{"scores": {{"layout": 0, "props": 0, "proportions": 0, "palette": 0, "lighting": 0}}, "overall": 0,
 "top_fixes": ["...", "...", "..."]}}
"""


def image_data_url(path, width=1024):
    """Downscale to `width` px and return a JPEG data URL (keeps the request small for a local model)."""
    import base64
    import io
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def run_local(model, ref, render, timeout, out_dir):
    """Ask a local OpenAI-compatible vision model (fresh request, no project context). Returns reply text."""
    import urllib.request
    provider, _, model_id = model.partition("/")
    base = os.environ.get("FS_CRITIC_URL") or LOCAL_URLS.get(provider)
    if not base:
        raise ValueError(f"unknown local provider '{provider}' (known: {', '.join(LOCAL_URLS)})")
    body = {
        "model": model_id,
        "temperature": 0.2,
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": LOCAL_PROMPT.format(rubric=RUBRIC)},
            {"type": "image_url", "image_url": {"url": image_data_url(ref)}},
            {"type": "image_url", "image_url": {"url": image_data_url(render)}},
        ]}],
    }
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


def build_prompt(ref, render):
    return PROMPT.format(ref=os.path.abspath(ref), render=os.path.abspath(render), rubric=RUBRIC)


def extract_json(text):
    """Find the last {...} object containing 'scores' in free text."""
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    text = re.sub(r"```(?:json)?", "", text)
    starts = [m.start() for m in re.finditer(r"\{", text)]
    for s in starts:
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
                            return json.loads(chunk)
                        except Exception:
                            break
                    break
    raise ValueError("no JSON verdict in critic reply")


def validate(v):
    sc = v.get("scores") or {}
    out = {"scores": {}, "overall": None, "top_fixes": []}
    for k in KEYS:
        x = float(sc[k])
        if not 0 <= x <= 10:
            raise ValueError(f"score {k}={x} out of range")
        out["scores"][k] = x
    ov = v.get("overall")
    out["overall"] = float(ov) if ov is not None else round(sum(out["scores"].values()) / len(KEYS), 2)
    fixes = [str(f) for f in (v.get("top_fixes") or []) if str(f).strip()]
    if len(fixes) < 1:
        raise ValueError("no top_fixes")
    out["top_fixes"] = fixes[:3]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for p in (a.ref, a.render):
        if not os.path.isfile(p):
            print(f"CRITIC ERROR missing image {p}")
            return 2
    prompt = build_prompt(a.ref, a.render)
    with open(os.path.join(a.out, "critic_prompt.txt"), "w", encoding="utf-8") as f:
        f.write(prompt)
    result_path = os.path.join(a.out, "critic.json")
    if a.dry_run:
        print("CRITIC DRY-RUN prompt written to", os.path.join(a.out, "critic_prompt.txt"))
        return 0
    if "/" in a.model:  # local model, e.g. gufo/Swift-Qwen4-35B-A3B-Q4_K_XL
        rec = {"ok": False, "reference": os.path.abspath(a.ref), "render": os.path.abspath(a.render),
               "model": a.model, "cost_usd": 0}
        try:
            rec.update(validate(extract_json(run_local(a.model, a.ref, a.render, a.timeout, a.out))))
            rec["ok"] = True
        except Exception as e:  # noqa: BLE001 - recorded, never fatal to the loop
            rec["error"] = str(e)[:500]
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=2)
        if rec["ok"]:
            print(f"CRITIC {rec['overall']:.1f}  " + " ".join(f"{k} {rec['scores'][k]:.0f}" for k in KEYS))
            for i, fx in enumerate(rec["top_fixes"]):
                print(f"  fix #{i + 1}: {fx}")
            return 0
        print("CRITIC ERROR " + rec.get("error", "unknown"))
        return 1
    exe = CLAUDE if os.path.isfile(CLAUDE) else (shutil.which("claude") or "claude")
    # A neutral working dir: the critic must not see the project (no AGENTS.md / CLAUDE.md / builder context).
    work = os.path.join(a.out, "critic_cwd")
    os.makedirs(work, exist_ok=True)
    img_dirs = sorted({os.path.dirname(os.path.abspath(p)) for p in (a.ref, a.render)})
    cmd = [exe, "-p", "--model", a.model, "--output-format", "json", "--dangerously-skip-permissions"]
    for d in img_dirs:
        cmd += ["--add-dir", d]
    rec = {"ok": False, "reference": os.path.abspath(a.ref), "render": os.path.abspath(a.render), "model": a.model}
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
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2)
    if rec["ok"]:
        print(f"CRITIC {rec['overall']:.1f}  " + " ".join(f"{k} {rec['scores'][k]:.0f}" for k in KEYS))
        for i, fx in enumerate(rec["top_fixes"]):
            print(f"  fix #{i + 1}: {fx}")
        return 0
    print("CRITIC ERROR " + rec.get("error", "unknown"))
    return 1


if __name__ == "__main__":
    sys.exit(main())
