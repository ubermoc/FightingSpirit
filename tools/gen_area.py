#!/usr/bin/env python
"""gen_area.py <area.py> [--out PATH] [--no-verify]

Imports an area module (defines AREA dict or build() returning it), validates it against the
Area JSON contract (docs/PLAN.md 3a) and writes Content/Data/Areas/<name>.json with a stable key
order (one object per line so diffs stay readable). Exit code 1 on validation errors.
If the module defines verify(area), it is called after a successful write (reprojection report).
"""
import argparse
import importlib.util
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAPES = {"cube", "cylinder", "sphere", "cone", "plane", "prism"}
ENV_NUM = ["sun_pitch", "sun_yaw", "sun_intensity", "sky_intensity", "fog_density", "fog_height_falloff", "exposure_ev"]
ENV_COL = ["sun_color", "fog_color"]
OBJ_KEYS = ["name", "shape", "pos", "rot", "size", "mat", "collide", "gas_target"]   # gas_target: FSAreaBuilder AFSPropTarget health (owner-approved, visuals overhaul)
TOP_KEYS = ["name", "env", "materials", "player_start", "cameras", "objects", "spawns", "scatter"]
SCATTER_REGIONS = {"rect", "ellipse", "polygon", "line", "rows"}


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_vec(v, n=3):
    return isinstance(v, (list, tuple)) and len(v) == n and all(is_num(x) for x in v)


def load_area(path):
    spec = importlib.util.spec_from_file_location("area_module", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["area_module"] = mod
    spec.loader.exec_module(mod)
    if hasattr(mod, "build"):
        area = mod.build()
    elif hasattr(mod, "AREA"):
        area = mod.AREA
    else:
        raise SystemExit(f"{path}: defines neither AREA nor build()")
    return mod, area


def validate(a):
    """Returns (normalized_area, errors). Fills contract defaults: rot [0,0,0], collide true."""
    E = []
    if not isinstance(a, dict):
        return a, ["area is not a dict"]
    for k in a:
        if k not in TOP_KEYS:
            E.append(f"unknown top-level key '{k}'")
    name = a.get("name")
    if not isinstance(name, str) or not name or not name.replace("_", "").isalnum():
        E.append("name must be a non-empty identifier string")
    env = a.get("env")
    if not isinstance(env, dict):
        E.append("env missing")
    else:
        for k in ENV_NUM:
            if not is_num(env.get(k)):
                E.append(f"env.{k} must be a number")
        for k in ENV_COL:
            c = env.get(k)
            if not is_vec(c) or not all(0 <= x <= 1 for x in c):
                E.append(f"env.{k} must be linear RGB [r,g,b] in 0..1")
        if is_num(env.get("fog_density")) and env["fog_density"] < 0:
            E.append("env.fog_density must be >= 0")
    mats = a.get("materials")
    if not isinstance(mats, dict) or not mats:
        E.append("materials missing/empty")
        mats = {}
    for mn, m in mats.items():
        if not isinstance(m, dict) or not is_vec(m.get("color")) or not all(0 <= x <= 1 for x in m["color"]):
            E.append(f"materials.{mn}.color must be linear RGB in 0..1")
        if "roughness" in m and (not is_num(m["roughness"]) or not 0 <= m["roughness"] <= 1):
            E.append(f"materials.{mn}.roughness must be 0..1")
    ps = a.get("player_start")
    if not isinstance(ps, dict) or not is_vec(ps.get("pos")) or not is_num(ps.get("yaw")):
        E.append("player_start needs pos[3] and yaw")
    cams = a.get("cameras")
    if not isinstance(cams, dict):
        E.append("cameras missing")
        cams = {}
    for cn, c in cams.items():
        if not isinstance(c, dict) or not is_vec(c.get("pos")) or not is_vec(c.get("rot")):
            E.append(f"cameras.{cn} needs pos[3], rot[3]")
        elif not is_num(c.get("fov")) or not 5 <= c["fov"] <= 170:
            E.append(f"cameras.{cn}.fov must be 5..170")
    objs = a.get("objects")
    if not isinstance(objs, list) or not objs:
        E.append("objects missing/empty")
        objs = []
    names = set()
    norm_objs = []
    for i, o in enumerate(objs):
        tag = f"objects[{i}]" + (f"({o.get('name')})" if isinstance(o, dict) and o.get("name") else "")
        if not isinstance(o, dict):
            E.append(f"{tag} not a dict")
            continue
        for k in o:
            if k not in OBJ_KEYS:
                E.append(f"{tag}: unknown key '{k}'")
        if o.get("shape") not in SHAPES:
            E.append(f"{tag}: shape '{o.get('shape')}' not in {sorted(SHAPES)}")
        if not is_vec(o.get("pos")):
            E.append(f"{tag}: pos must be [x,y,z]")
        rot = o.get("rot", [0, 0, 0])
        if not is_vec(rot):
            E.append(f"{tag}: rot must be [pitch,yaw,roll]")
        if not is_vec(o.get("size")) or not all(x > 0 for x in o["size"]):
            E.append(f"{tag}: size must be 3 numbers > 0")
        if o.get("mat") not in mats:
            E.append(f"{tag}: material '{o.get('mat')}' not defined")
        col = o.get("collide", True)
        if not isinstance(col, bool):
            E.append(f"{tag}: collide must be bool")
        n = o.get("name")
        if n is not None:
            if not isinstance(n, str) or not n:
                E.append(f"{tag}: name must be a non-empty string")
            elif n in names:
                E.append(f"{tag}: duplicate name '{n}'")
            names.add(n)
        no = {}
        if n:
            no["name"] = n
        no.update({"shape": o.get("shape"), "pos": o.get("pos"), "rot": list(rot) if is_vec(rot) else rot,
                   "size": o.get("size"), "mat": o.get("mat"), "collide": col})
        if "gas_target" in o:
            if not is_num(o["gas_target"]) or o["gas_target"] <= 0:
                E.append(f"{tag}: gas_target must be a number > 0")
            no["gas_target"] = o["gas_target"]
        norm_objs.append(no)
    spawns = a.get("spawns", [])
    if not isinstance(spawns, list):
        E.append("spawns must be a list")
        spawns = []
    for i, s in enumerate(spawns):
        if not isinstance(s, dict) or not isinstance(s.get("class"), str) or not isinstance(s.get("name"), str):
            E.append(f"spawns[{i}] needs class and name strings")
            continue
        if s["name"] in names:
            E.append(f"spawns[{i}]: name '{s['name']}' collides with an object name")
        names.add(s["name"])
        if not is_vec(s.get("pos")) or not is_num(s.get("yaw", 0)):
            E.append(f"spawns[{i}] needs pos[3] and yaw")
    # visuals overhaul (owner-approved): optional instanced "scatter" entries, passed through after a
    # shape check; FSAreaBuilder's parser is the full authority (FS.Area.ScatterPlacement).
    scatter = a.get("scatter", [])
    if not isinstance(scatter, list):
        E.append("scatter must be a list")
        scatter = []
    for i, sc in enumerate(scatter):
        tag = f"scatter[{i}]"
        if not isinstance(sc, dict):
            E.append(f"{tag} not a dict")
            continue
        ms = sc.get("meshes")
        if not isinstance(ms, list) or not ms or not all(isinstance(m, str) and m.startswith("/") for m in ms):
            E.append(f"{tag}: meshes must be a non-empty list of asset paths")
        reg = sc.get("region") if "region" in sc else ({**sc["rows"], "type": "rows"} if isinstance(sc.get("rows"), dict) else None)
        if not isinstance(reg, dict) or reg.get("type") not in SCATTER_REGIONS:
            E.append(f"{tag}: needs region.type in {sorted(SCATTER_REGIONS)} (or rows)")
        elif reg["type"] != "rows" and not (is_num(sc.get("density")) and sc["density"] > 0) and not (is_num(sc.get("count")) and sc["count"] > 0):
            E.append(f"{tag}: needs density > 0 or count > 0")
    env_order = ["sun_pitch", "sun_yaw", "sun_intensity", "sun_color", "sky_intensity", "fog_density",
                 "fog_height_falloff", "fog_color", "exposure_ev"]
    if isinstance(env, dict):
        env = {**{k: env[k] for k in env_order if k in env}, **{k: v for k, v in env.items() if k not in env_order}}
    out = {"name": name, "env": env,
           "materials": mats, "player_start": ps, "cameras": cams, "objects": norm_objs,
           "spawns": [{"class": s["class"], "name": s["name"], "pos": s["pos"], "yaw": s.get("yaw", 0)} for s in spawns if isinstance(s, dict) and "class" in s and "name" in s]}
    if scatter:
        out["scatter"] = scatter
    return out, E


def _num(x):
    if isinstance(x, bool):
        return x
    if isinstance(x, float):
        r = round(x, 3)
        return int(r) if r == int(r) else r
    return x


def _clean(v):
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return _num(v)


def dumps(area):
    a = _clean(area)
    c = lambda v: json.dumps(v, separators=(", ", ": "))
    L = ["{", f'  "name": {c(a["name"])},', '  "env": {']
    ei = list(a["env"].items())
    for i, (k, v) in enumerate(ei):
        L.append(f"    {c(k)}: {c(v)}" + ("," if i < len(ei) - 1 else ""))
    L.append("  },")
    L.append('  "materials": {')
    mi = list(a["materials"].items())
    for i, (k, m) in enumerate(mi):
        L.append(f"    {c(k)}: {c(m)}" + ("," if i < len(mi) - 1 else ""))
    L.append("  },")
    L.append(f'  "player_start": {c(a["player_start"])},')
    L.append('  "cameras": {')
    ci = list(a["cameras"].items())
    for i, (k, m) in enumerate(ci):
        L.append(f"    {c(k)}: {c(m)}" + ("," if i < len(ci) - 1 else ""))
    L.append("  },")
    L.append('  "objects": [')
    for i, o in enumerate(a["objects"]):
        L.append("    " + c(o) + ("," if i < len(a["objects"]) - 1 else ""))
    L.append("  ],")
    L.append('  "spawns": [')
    for i, s in enumerate(a["spawns"]):
        L.append("    " + c(s) + ("," if i < len(a["spawns"]) - 1 else ""))
    if a.get("scatter"):
        L.append("  ],")
        L.append('  "scatter": [')
        for i, sc in enumerate(a["scatter"]):
            L.append("    " + c(sc) + ("," if i < len(a["scatter"]) - 1 else ""))
    L.append("  ]")
    L.append("}")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("area_py")
    ap.add_argument("--out", help="output path (default Content/Data/Areas/<name>.json)")
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()
    mod, area = load_area(args.area_py)
    norm, errors = validate(area)
    if errors:
        print(f"gen_area: {len(errors)} validation error(s):")
        for e in errors[:100]:
            print("  -", e)
        sys.exit(1)
    text = dumps(norm)
    json.loads(text)   # round-trip sanity
    out = args.out or os.path.join(ROOT, "Content", "Data", "Areas", norm["name"] + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    named = sum(1 for o in norm["objects"] if "name" in o)
    shapes = {}
    for o in norm["objects"]:
        shapes[o["shape"]] = shapes.get(o["shape"], 0) + 1
    print(f"gen_area: wrote {out}: {len(norm['objects'])} objects ({named} named) {shapes}, "
          f"{len(norm['materials'])} materials, cameras {list(norm['cameras'])}, {len(norm['spawns'])} spawns")
    if not args.no_verify and hasattr(mod, "verify"):
        mod.verify(area)


if __name__ == "__main__":
    main()
