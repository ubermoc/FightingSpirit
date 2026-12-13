#!/usr/bin/env python3
"""Visuals overhaul (owner 2026-12-13): import the procedural Blender Training Yard meshes
(scripts/blender/arch + scripts/blender/props) and give every material slot a real material, so an
area object can use them with materials key {"native": true}.

One-shot editor-Python importer (headless). Run AFTER make_textured_material.py + make_yard_materials.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<abs>/Content/Data/import_yard_meshes.py -unattended -nosplash -nullrhi
Result files (print() is invisible in -run=pythonscript):
  %TEMP%/import_yard_meshes_out.txt   human log
  %TEMP%/import_yard_meshes_out.json  per mesh: measured size/min/max (cm) vs manifest, slot -> material, PASS/FAIL

Sources: assets_src/yard/arch/*.fbx  -> /Game/Meshes/Yard/Arch/<name>
         assets_src/yard/props/*.fbx -> /Game/Meshes/Yard/Props/<name>
         (manifest.json next to them: bbox, pivot, material_slots)

Scale: the FBX files carry UnitScaleFactor=100 (Blender m -> cm), so import_uniform_scale = 1.0 gives real
size. Verified per mesh: measured bounds size must match the manifest bbox within 3% (or 0.5 cm for tiny
dimensions), otherwise the script FAILs.
Axes (default FBX import, convert_scene on, force_front_x off): Blender +X -> UE +X, Blender +Y -> UE -Y,
Z up. Every asset's FRONT faces Blender -Y, i.e. UE **+Y** after import. Pivots are kept from Blender
(ground level z=0; SM_Cabin* parts share one pivot; hanging props SM_HeavyBag/SM_BagRope/SM_HangingBasket
have the pivot at the hang point with the mesh below z=0).

Materials (import_materials = False; materials are created here, one per slot NAME, shared by every mesh):
  /Game/Materials/Yard/MI_<slot>
    textured  -> parent /Game/Materials/M_FS_Textured (world-scale triplanar), BaseTexture = the project's
                 tiling albedo (Content/Textures/T_*.png imported as /Game/Materials/Yard/Textures/T_*),
                 Tint = brief base colour / mean(texture) (same mean-preserving rule as FSAreaBuilder),
                 TileSize per slot (~100 cm; real-size 180-290 cm for planks/shingles that were calibrated so)
    flat      -> parent M_FS_Textured with a white texture, Tint = brief colour (glass/metal/canvas/...)
    foliage   -> parent /Game/Materials/M_FS_Foliage (masked, two-sided), white texture, Tint = colour
                 (leaf*/stem/flower*/thatch/brushwood)
Brief colours = the generators' PALETTEs (scripts/blender/arch/common.py, scripts/blender/props/props_lib.py).
Meshes get simple collision = complex (CTF_UseComplexAsSimple); FSAreaBuilder decides per object whether
collision is enabled. Idempotent (re-running overwrites).
"""
import glob
import json
import os
import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
CONTENT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
SRC = {"Arch": os.path.join(PROJECT, "assets_src", "yard", "arch"),
       "Props": os.path.join(PROJECT, "assets_src", "yard", "props")}
DST = "/Game/Meshes/Yard"
MATDIR = "/Game/Materials/Yard"
TEXDIR = MATDIR + "/Textures"
TEXTURED = "/Game/Materials/M_FS_Textured"
FOLIAGE = "/Game/Materials/M_FS_Foliage"

# slot -> sRGB hex (arch/common.py PALETTE, then props/props_lib.py PALETTE). Shared names: arch wins
# except "metal" (props hardware #4c4a46 reads better than the near-black #2b2a28) and "stone" (arch).
COLORS = {
    # arch
    "wood_siding": "7d6e5c", "wall_backing": "2a241e", "wood_trim": "4a4036", "window_trim": "c9c5bb",
    "window_frame": "b4afa4", "window_glass": "1e2427", "door": "6a5642", "metal": "4c4a46",
    "wood_deck": "8f8373", "wood_post": "7a6d5d", "wood_beam": "6f6252", "wood_rail": "8d8578",
    "wood_fence_post": "857c6f", "wood_gate": "8d8578", "wood_pole": "8a7f6e", "roof_shingle": "8b725d",
    "roof_ridge": "7a6350", "stone_chimney": "8c8678", "mortar": "aaa496", "stone": "bfb6a3",
    "thatch": "8c7a5a", "brushwood": "6e5d47",
    # props
    "wood_rough": "8a7a64", "wood_grey": "8d8578", "wood_end_dark": "5e5242", "wood_dark_red": "6b3a26",
    "wood_weathered": "8f8373", "wood_brown": "7a5c40", "wood_staff_dark": "5a4330", "bamboo": "c4ad74",
    "canvas": "d9d0c0", "leather": "5a4434", "rope": "b59a6b", "metal_rust": "6e4a33",
    "plastic_blue": "2c6db8", "stone_pale": "d6d0c4", "stone_grey": "b3ada0", "terracotta": "a8613f",
    "soil": "4e3a28", "wicker": "8a6a44", "leaf": "4f6e2f", "leaf_dark": "3a5226", "leaf_silver": "8e9c80",
    "flower_white": "eceee4", "flower_purple": "7258a0", "flower_yellow": "e3b22a", "flower_center": "3a2416",
    "flower_pink": "cf7f97", "stem": "5d7238",
}
# slot -> (texture, tile cm). Texture None = flat colour.
TEX = {
    "wood_siding": ("T_CabinSiding", 200), "roof_shingle": ("T_RoofShingle", 290), "roof_ridge": ("T_RoofShingle", 290),
    "wood_deck": ("T_DeckPlanks", 180), "wood_weathered": ("T_DeckPlanks", 120),
    "wood_post": ("T_FencePost", 100), "wood_fence_post": ("T_FencePost", 100), "wood_pole": ("T_FencePost", 100),
    "wood_beam": ("T_FencePost", 100), "wood_rail": ("T_FenceRail", 100), "wood_gate": ("T_FenceRail", 100),
    "stone_chimney": ("T_ChimneyStone", 200), "stone": ("T_Stone", 100), "stone_pale": ("T_Stone", 60),
    "stone_grey": ("T_Stone", 60), "mortar": ("T_Stone", 100),
    "door": ("T_PorchWood", 100), "wood_trim": ("T_PorchWood", 100), "wood_rough": ("T_Wood", 100),
    "wood_grey": ("T_FencePost", 100), "wood_end_dark": ("T_Wood", 100), "wood_dark_red": ("T_Wood", 100),
    "wood_brown": ("T_PorchWood", 100), "wood_staff_dark": ("T_Wood", 100), "wicker": ("T_FenceRail", 40),
    "soil": ("T_MudLeaves", 60),
}
FOLIAGE_SLOTS = ("leaf", "leaf_dark", "leaf_silver", "stem", "flower_white", "flower_purple", "flower_yellow",
                 "flower_center", "flower_pink", "thatch", "brushwood")
ROUGH = {"window_glass": 0.1, "metal": 0.5, "metal_rust": 0.7, "plastic_blue": 0.45, "leather": 0.6,
         "flower_white": 0.7, "flower_pink": 0.7, "flower_yellow": 0.7, "flower_purple": 0.7}
# Linear (sRGB-decoded) mean of each Content/Textures PNG - computed with PIL/numpy:
#   mean(where(a<=0.04045, a/12.92, ((a+0.055)/1.055)**2.4)) over all pixels. Re-run if a texture changes.
TEX_MEAN = {
    "T_CabinSiding": (0.1343, 0.1243, 0.0981), "T_ChimneyStone": (0.1753, 0.1138, 0.0577),
    "T_DeckPlanks": (0.0814, 0.0814, 0.0814), "T_FencePost": (0.1230, 0.0915, 0.0638),
    "T_FenceRail": (0.1230, 0.0915, 0.0638), "T_MudLeaves": (0.1731, 0.0819, 0.0452),   # R57 dried (fix_mudleaves.py)
    "T_PorchWood": (0.0820, 0.0582, 0.0441), "T_RoofShingle": (0.1353, 0.1067, 0.1217),
    "T_SandRing": (0.3819, 0.3062, 0.1622), "T_Stone": (0.3021, 0.2720, 0.2209), "T_Wood": (0.3200, 0.1726, 0.0832),
}

LINES = []
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_yard_meshes_out.txt")
REPORT = {"meshes": {}, "materials": {}}


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_yard_meshes] " + str(msg))


def flush():
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    with open(_OUT.replace(".txt", ".json"), "w") as f:
        json.dump(REPORT, f, indent=1)


def fail(msg):
    note("FAIL " + str(msg))
    flush()
    raise RuntimeError(str(msg))


def lin(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
for d in (DST + "/Arch", DST + "/Props", MATDIR, TEXDIR):
    if not eal.does_directory_exist(d):
        eal.make_directory(d)
P_TEX = unreal.load_asset(TEXTURED)
P_FOL = unreal.load_asset(FOLIAGE)
if P_TEX is None or P_FOL is None:
    fail("parent materials missing (run make_textured_material.py + make_yard_materials.py)")
WHITE = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")

_tex_cache = {}


def texture(name):
    if name in _tex_cache:
        return _tex_cache[name]
    png = os.path.join(CONTENT, "Textures", name + ".png")
    if not os.path.exists(png):
        fail("missing texture " + png)
    t = unreal.AssetImportTask()
    t.filename = png
    t.destination_path = TEXDIR
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    tools.import_asset_tasks([t])
    tex = unreal.load_asset(TEXDIR + "/" + name)
    if tex is None:
        fail("texture import failed " + png)
    _tex_cache[name] = tex
    return tex


def make_mi(slot):
    name = "MI_" + slot
    full = MATDIR + "/" + name
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mi = tools.create_asset(name, MATDIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi is None:
        fail("MIC create failed " + full)
    col = lin(COLORS.get(slot, "808080"))
    rough = ROUGH.get(slot, 0.85)
    info = {"color_hex": "#" + COLORS.get(slot, "808080")}
    if slot in FOLIAGE_SLOTS:
        mel.set_material_instance_parent(mi, P_FOL)
        if WHITE:
            mel.set_material_instance_texture_parameter_value(mi, "BaseTexture", WHITE)
        tint = col
        mel.set_material_instance_scalar_parameter_value(mi, "VertexColorAmount", 0.0)
        info.update(kind="foliage", parent=FOLIAGE)
    else:
        mel.set_material_instance_parent(mi, P_TEX)
        tname, tile = TEX.get(slot, (None, 100))
        if tname:
            mean = TEX_MEAN[tname]
            tint = tuple(c / max(m, 1e-3) for c, m in zip(col, mean))
            mel.set_material_instance_texture_parameter_value(mi, "BaseTexture", texture(tname))
            info.update(kind="textured", texture=tname, tile_cm=tile)
        else:
            tint = col
            if WHITE:
                mel.set_material_instance_texture_parameter_value(mi, "BaseTexture", WHITE)
            info.update(kind="flat")
        mel.set_material_instance_scalar_parameter_value(mi, "TileSize", float(tile))
        info["parent"] = TEXTURED
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rough))
    eal.save_loaded_asset(mi)
    info["tint"] = [round(x, 4) for x in tint]
    REPORT["materials"][full] = info
    return mi


def import_mesh(src, dst_dir, name):
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_name = name
    task.destination_path = dst_dir
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = unreal.FbxImportUI()
    opt = task.options
    opt.import_mesh = True
    opt.import_materials = False
    opt.import_textures = False
    opt.import_as_skeletal = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    opt.static_mesh_import_data = unreal.FbxStaticMeshImportData()
    smi = opt.static_mesh_import_data
    smi.combine_meshes = True
    smi.import_uniform_scale = 1.0
    smi.convert_scene = True
    smi.force_front_x_axis = False
    smi.convert_scene_unit = False
    smi.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    smi.remove_degenerates = True
    smi.auto_generate_collision = False
    try:
        smi.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    except Exception:
        pass
    tools.import_asset_tasks([task])
    mesh = unreal.load_asset(dst_dir + "/" + name)
    if mesh is None:
        fail("import produced no asset at %s/%s" % (dst_dir, name))
    return mesh


def manifest_box(entry):
    b = entry.get("bbox_cm")
    if isinstance(b, dict):
        return b["size"], b.get("min"), b.get("max")
    return b, entry.get("bbox_min_cm"), entry.get("bbox_max_cm")


MI = {}
bad = []
for sub, folder in SRC.items():
    man = json.load(open(os.path.join(folder, "manifest.json")))
    assets = man.get("assets", man)
    fbxs = sorted(glob.glob(os.path.join(folder, "*.fbx")))
    if not fbxs:
        fail("no FBX in " + folder)
    for fbx in fbxs:
        name = os.path.splitext(os.path.basename(fbx))[0]
        entry = assets.get(name)
        if entry is None:
            fail("no manifest entry for " + name)
        mesh = import_mesh(fbx, DST + "/" + sub, name)
        # materials per slot
        mats = list(mesh.get_editor_property("static_materials"))
        used = {}
        for i, sm in enumerate(mats):
            slot = str(sm.get_editor_property("material_slot_name"))
            if slot not in MI:
                MI[slot] = make_mi(slot)
            sm.set_editor_property("material_interface", MI[slot])
            mats[i] = sm
            used[slot] = MI[slot].get_name()
        mesh.set_editor_property("static_materials", mats)
        try:
            bs = mesh.get_editor_property("body_setup")
            if bs is not None:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as ex:
            note("WARN %s collision flag: %s" % (name, ex))
        eal.save_loaded_asset(mesh)
        # verify bounds vs manifest (UE y = -Blender y)
        bb = mesh.get_bounds()
        o, e = bb.origin, bb.box_extent
        size = [round(e.x * 2, 1), round(e.y * 2, 1), round(e.z * 2, 1)]
        mn = [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)]
        mx = [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)]
        msize, mmin, mmax = manifest_box(entry)
        ok = all(abs(a - b) <= max(0.03 * b, 0.5) for a, b in zip(size, msize))
        ratio = [round(a / b, 3) if b else None for a, b in zip(size, msize)]
        axis_ok = None
        if mmin and mmax:   # Blender (x, y, z) -> UE (x, -y, z)
            axis_ok = (abs(mn[0] - mmin[0]) <= 2 and abs(mn[1] + mmax[1]) <= 2 and abs(mx[1] + mmin[1]) <= 2
                       and abs(mn[2] - mmin[2]) <= 2)
        slots_ok = sorted(used) == sorted(entry.get("material_slots", []))
        rec = {"path": DST + "/" + sub + "/" + name, "size_cm": size, "manifest_size_cm": msize, "ratio": ratio,
               "min_cm": mn, "max_cm": mx, "y_flipped_match": axis_ok, "slots": used, "slots_match": slots_ok,
               "pass": ok}
        REPORT["meshes"][name] = rec
        note("%s %s size %s manifest %s ratio %s yflip %s slots_ok %s" % ("OK  " if ok else "BAD ", rec["path"], size,
                                                                          msize, ratio, axis_ok, slots_ok))
        if not ok:
            bad.append(name)

REPORT["bad"] = bad
if bad:
    fail("bounds mismatch: %s" % bad)
note("OK %d meshes, %d material instances" % (len(REPORT["meshes"]), len(MI)))
flush()
unreal.log("[import_yard_meshes] OK")
