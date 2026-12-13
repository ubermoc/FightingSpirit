#!/usr/bin/env python3
"""Visuals overhaul (owner 2026-12-13): import the Training Yard vegetation used by area "scatter" entries.

One-shot editor-Python importer (headless), patterned on import_nature_pack.py. Run AFTER
make_yard_materials.py (needs /Game/Materials/M_FS_Foliage):
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<abs>/Content/Data/import_yard_vegetation.py -unattended -nosplash -nullrhi
Result file: %TEMP%/import_yard_vegetation_out.txt (mesh bounds in cm, slot -> material).

Sources (all CC0):
  Content/ThirdParty/QuaterniusNatureMegaKit/*.fbx (+ Textures/*.png)  Quaternius "Stylized Nature MegaKit"
      -> /Game/Meshes/Vegetation/SM_<name>; textures -> /Game/Meshes/Vegetation/Textures/T_MK_<name>;
         slot materials = MI_Veg_<texture> instances of M_FS_Foliage (texture alpha = opacity mask).
  Content/ThirdParty/QuaterniusCrops/*.fbx  Quaternius "Nature Crops Pack" (flat named colour slots)
      -> /Game/Meshes/Crops/SM_<name>; slot materials = MI_Crop_<slot> instances of M_FS_Foliage with
         Tint = the FBX slot colour (white texture), so crops keep their own colours with native:true.
  assets_src/yard/vegetation/SM_LawnTuft_A/B, SM_MeadowTuft_A.fbx  (scripts/blender/vegetation/build_lawn_tufts.py)
      -> /Game/Meshes/Vegetation; slot "Grass" = MI_Veg_LawnBlades (vertex-colour blades, white texture).
Scale: FBX units are honoured (import_uniform_scale 1); bounds are logged so scatter "height" ranges
(which rescale per instance from the mesh height) are the only size authority. Idempotent.
"""
import json
import os
import unreal

CONTENT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MK = os.path.join(CONTENT, "ThirdParty", "QuaterniusNatureMegaKit")
CROPS = os.path.join(CONTENT, "ThirdParty", "QuaterniusCrops")
TUFTS = os.path.join(PROJECT, "assets_src", "yard", "vegetation")
VEG = "/Game/Meshes/Vegetation"
CROP = "/Game/Meshes/Crops"
FOLIAGE = "/Game/Materials/M_FS_Foliage"

MK_MESHES = ["Grass_Common_Short", "Grass_Common_Tall", "Grass_Wispy_Short", "Grass_Wispy_Tall", "Clover_1", "Clover_2",
             "Fern_1", "Flower_3_Group", "Flower_4_Group", "Plant_1", "Plant_7", "Bush_Common", "Bush_Common_Flowers",
             "Pebble_Round_1", "Pebble_Round_2", "Pebble_Round_3", "Pebble_Round_4", "Pebble_Round_5",
             "Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"]
# FBX slot name -> MegaKit texture (inspect.json); "Material" is the untextured bush core
MK_SLOT_TEX = {"Grass": "Grass", "Leaves": "Leaves", "Flowers": "Flowers", "PathRocks": "PathRocks_Diffuse",
               "Rocks": "Rocks_Diffuse", "Leaves_TwistedTree": "Leaves_TwistedTree_C",
               "Leaves_NormalTree": "Leaves_NormalTree_C", "Material": None}
# Nature Crops Pack flat colours (FBX diffuse, linear) per slot name
CROP_COLORS = {"Green": (0.232, 0.448, 0.126), "DarkGreen": (0.147, 0.168, 0.092), "DarkGreen2": (0.087, 0.152, 0.06),
               "DarkRed": (0.128, 0.021, 0.035), "LightOrange": (0.549, 0.329, 0.105), "Orange": (0.604, 0.223, 0.053),
               "Yellow": (0.448, 0.355, 0.113), "Red": (0.168, 0.043, 0.018)}
CROP_MESHES = [f"{c}_{i}" for c in ("Lettuce", "Carrot", "Wheat", "Tomato", "Beet", "Corn", "Pumpkin") for i in (1, 2, 3, 4)] + ["Bamboo_1", "Bamboo_2"]
TUFT_MESHES = ["SM_LawnTuft_A", "SM_LawnTuft_B", "SM_MeadowTuft_A"]

LINES = []
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_yard_vegetation_out.txt")
REPORT = {}


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_yard_vegetation] " + str(msg))


def flush():
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    with open(_OUT.replace(".txt", ".json"), "w") as f:
        json.dump(REPORT, f, indent=1)


def fail(msg):
    note("FAIL " + str(msg))
    flush()
    raise RuntimeError(str(msg))


eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
for d in (VEG, VEG + "/Textures", VEG + "/Materials", CROP, CROP + "/Materials"):
    if not eal.does_directory_exist(d):
        eal.make_directory(d)
parent = unreal.load_asset(FOLIAGE)
if parent is None:
    fail(FOLIAGE + " missing - run make_yard_materials.py first")


def import_texture(png, name):
    t = unreal.AssetImportTask()
    t.filename = png
    t.destination_path = VEG + "/Textures"
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    tools.import_asset_tasks([t])
    tex = unreal.load_asset(VEG + "/Textures/" + name)
    if tex is None:
        fail("texture import failed " + png)
    return tex


def mic(path_dir, name, tex=None, tint=(1, 1, 1), vca=0.0, rough=0.85):
    full = path_dir + "/" + name
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mi = tools.create_asset(name, path_dir, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi is None:
        fail("MIC create failed " + full)
    mel.set_material_instance_parent(mi, parent)
    if tex is not None:
        mel.set_material_instance_texture_parameter_value(mi, "BaseTexture", tex)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "VertexColorAmount", float(vca))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rough))
    eal.save_loaded_asset(mi)
    return mi


def import_mesh(src, dst_dir, name):
    if not os.path.exists(src):
        fail("missing source " + src)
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
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    opt.static_mesh_import_data = unreal.FbxStaticMeshImportData()
    smi = opt.static_mesh_import_data
    smi.combine_meshes = True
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


def assign(mesh, pick):
    """pick(slot_name) -> material or None; returns slot->material map."""
    mats = list(mesh.get_editor_property("static_materials"))
    used = {}
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        m = pick(slot)
        if m is not None:
            sm.set_editor_property("material_interface", m)
            mats[i] = sm
        used[slot] = m.get_name() if m else None
    mesh.set_editor_property("static_materials", mats)
    eal.save_loaded_asset(mesh)
    return used


def log_mesh(mesh, key, slots):
    bb = mesh.get_bounds()
    size = [round(bb.box_extent.x * 2, 1), round(bb.box_extent.y * 2, 1), round(bb.box_extent.z * 2, 1)]
    minz = round(bb.origin.z - bb.box_extent.z, 1)
    REPORT[key] = {"size_cm": size, "min_z": minz, "slots": slots}
    note("%s size %s min_z %.1f slots %s" % (key, size, minz, slots))


# ---- MegaKit textures + foliage instances
mk_tex_dir = os.path.join(MK, "Textures")
mk_mi = {}
for slot, tname in MK_SLOT_TEX.items():
    if tname is None:
        continue
    png = os.path.join(mk_tex_dir, tname + ".png")
    if not os.path.exists(png):
        note("WARN missing MegaKit texture " + png)
        continue
    tex = import_texture(png, "T_MK_" + tname)
    rough = 0.9 if "Rock" in tname else 0.8
    mk_mi[slot] = mic(VEG + "/Materials", "MI_Veg_" + tname, tex, rough=rough)
core = mic(VEG + "/Materials", "MI_Veg_BushCore", None, tint=(0.08, 0.12, 0.04))
for name in MK_MESHES:
    mesh = import_mesh(os.path.join(MK, name + ".fbx"), VEG, "SM_" + name)
    used = assign(mesh, lambda s: mk_mi.get(s) or (core if s == "Material" else None))
    log_mesh(mesh, VEG + "/SM_" + name, used)

# ---- crops: per-colour foliage instances (flat colour, white texture)
crop_mi = {slot: mic(CROP + "/Materials", "MI_Crop_" + slot, None, tint=rgb, rough=0.8) for slot, rgb in CROP_COLORS.items()}
for name in CROP_MESHES:
    mesh = import_mesh(os.path.join(CROPS, name + ".fbx"), CROP, "SM_" + name)
    used = assign(mesh, lambda s: crop_mi.get(s) or crop_mi["Green"])
    log_mesh(mesh, CROP + "/SM_" + name, used)

# ---- authored lawn tufts (vertex-colour blades)
# Tint > 1 (warm): the authored blade ramp (#3d5222..#94a858) read darker and greener than the reference
# lawn at refcam distance (measured render ~(89,97,55) vs photo ~(127,115,59) sRGB); this lifts it to the
# photo's sunlit straw-green. Tuned with tools/test.ps1 -Scenario scatter_closeup,area_refcam.
LAWN_BLADE_TINT = (1.8, 1.4, 1.05)
blades = mic(VEG + "/Materials", "MI_Veg_LawnBlades", None, tint=LAWN_BLADE_TINT, vca=1.0, rough=0.9)
for name in TUFT_MESHES:
    mesh = import_mesh(os.path.join(TUFTS, name + ".fbx"), VEG, name)
    used = assign(mesh, lambda s: blades)
    log_mesh(mesh, VEG + "/" + name, used)

note("OK %d meshes" % len(REPORT))
flush()
unreal.log("[import_yard_vegetation] OK")
