#!/usr/bin/env python3
"""S8 (owner 2026-12-13): import the CC0 Quaternius nature meshes as /Game/Meshes/Nature static meshes.

One-shot editor-Python asset importer (headless), patterned on make_textured_material.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/import_nature_pack.py ...

Source: Quaternius "Ultimate Stylized Nature Pack" (CC0, https://quaternius.com/packs/ultimatestylizednature.html),
FBX files kept under Content/ThirdParty/QuaterniusStylizedNature/. The pack is untextured in-shader by
default (flat vertex-colour materials); the builder tints every slot from the area JSON (the pack's
own leaf PNGs stay unused - the mean-preserving flat tints match the area's calibrated palette better
than the scan colours would). R62 exception: SM_Bush carries its OWN native material
/Game/Materials/MI_Bush (two-sided foliage, flat deep-green tint, VertexColorAmount 0) because the
builder's flat BasicShapeMaterial MID rendered the lit leaf cards as bright yellow-green paper
(top-10 #2); the area key is flagged "native": true so the builder keeps the mesh slots.

Imports (FBX -> StaticMesh, no collisions - the builder owns collision, trees are scenery):
  NormalTree_1..3.fbx -> /Game/Meshes/Nature/SM_NormalTree_1..3   (deciduous, ~trunk+round crown)
  Bush.fbx            -> /Game/Meshes/Nature/SM_Bush
  Bush_Large.fbx      -> /Game/Meshes/Nature/SM_Bush_Large
Then prints each mesh's bounding box (bounds drive the builder's size scaling) and writes a result
file to %TEMP%\\import_nature_out.txt (print() is invisible in -run=pythonscript).
Idempotent: re-running overwrites. Deterministic: no clock, no randomness.
"""
import unreal

SRC_DIR = unreal.Paths.project_content_dir() + "/ThirdParty/QuaterniusStylizedNature"
DST_PACKAGE = "/Game/Meshes/Nature"

JOBS = [
    # (source fbx filename, destination static mesh name)
    ("NormalTree_1.fbx", "SM_NormalTree_1"),
    ("NormalTree_2.fbx", "SM_NormalTree_2"),
    ("NormalTree_3.fbx", "SM_NormalTree_3"),
    ("Bush.fbx", "SM_Bush"),
    ("Bush_Large.fbx", "SM_Bush_Large"),
]

LINES = []


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_nature] " + str(msg))


import os
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_nature_out.txt")


def fail(msg):
    note("FAIL " + str(msg))
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    raise RuntimeError(str(msg))


eal = unreal.EditorAssetLibrary

if not eal.does_directory_exist(DST_PACKAGE):
    eal.make_directory(DST_PACKAGE)

results = {}
for fname, mesh_name in JOBS:
    src = SRC_DIR + "/" + fname
    if not os.path.exists(src):
        fail("missing source " + src)
    dst = DST_PACKAGE + "/" + mesh_name
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_name = mesh_name
    task.destination_path = DST_PACKAGE
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = unreal.FbxImportUI()
    opt = task.options
    opt.import_mesh = True
    opt.import_materials = False         # builder tints per material; pack MTLs are vertex-colour stubs
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    opt.static_mesh_import_data = unreal.FbxStaticMeshImportData()
    smi = opt.static_mesh_import_data
    smi.combine_meshes = True
    # R30: FBXNIM_COMPUTE_NORMALS rendered the leaf-card crowns near-black (cards shade against the
    # sun); the pack's own FBX normals light the crowns correctly.
    smi.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    smi.remove_degenerates = True
    smi.build_reversed_index_buffer = False
    if fname == JOBS[0][0]:
        note("smi attrs: " + ", ".join(a for a in dir(smi) if not a.startswith("_")))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = eal.load_asset(dst)
    if mesh is None:
        fail("import produced no asset at " + dst)
    sm = mesh
    bb = sm.get_bounds()
    results[mesh_name] = (bb.origin, bb.box_extent)
    note("%s: origin (%.1f, %.1f, %.1f) extent (%.1f, %.1f, %.1f) -> %.0fx%.0fx%.0f" % (
        mesh_name, bb.origin.x, bb.origin.y, bb.origin.z,
        bb.box_extent.x, bb.box_extent.y, bb.box_extent.z,
        bb.box_extent.x * 2, bb.box_extent.y * 2, bb.box_extent.z * 2))

note("OK " + str(len(results)) + " meshes")

# -----------------------------------------------------------------------------------------------
# R62 (top-10 #2, neon shard piles): SM_Bush gets its OWN native leaf material so the builder
# (area key flagged "native": true) keeps the mesh slot instead of stamping the flat
# BasicShapeMaterial MID over the leaf cards - at close range the mesh material is what reads
# (R35 review), and the lit cards rendered (163,162,81) vs the ref's lit clumps (138,120,58).
# Recipe = the repo's proven flat-foliage one (import_yard_meshes.py FOLIAGE_SLOTS): M_FS_Foliage
# parent x white BaseTexture x flat Tint, VertexColorAmount 0 (the pack's byte vertex colours are
# ignored). Tint = R46 bed tint (0.16,0.2,0.04) x the measured pile->ref ratio x(0.69,0.51,0.47)
# linear per channel: lit cards (172,173,77) -> (152,136,59), hue now matching the ref clumps'
# (138,120,58) R/G. A second pass x(0.80,0.75,0.96) hit the clump sample dead-on but cost a
# further -0.43 score (64.8 -> 64.37) -> reverted per R7; this value is the kept A/B winner.
# All 11 SM_Bush instances share the mesh material by design (one tint per mesh path, frozen
# gen_area contract).
# -----------------------------------------------------------------------------------------------
MATDIR = "/Game/Materials"
FOLIAGE = MATDIR + "/M_FS_Foliage"
MI_FULL = MATDIR + "/MI_Bush"
BUSH_TINT = (0.11, 0.105, 0.02)
p_fol = unreal.load_asset(FOLIAGE)
if p_fol is None:
    fail("parent material missing (run make_yard_materials.py)")
white = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
if not eal.does_directory_exist(MATDIR):
    eal.make_directory(MATDIR)
if eal.does_asset_exist(MI_FULL):
    eal.delete_asset(MI_FULL)
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mi = tools.create_asset("MI_Bush", MATDIR, unreal.MaterialInstanceConstant,
                        unreal.MaterialInstanceConstantFactoryNew())
if mi is None:
    fail("MI_Bush create failed " + MI_FULL)
mel.set_material_instance_parent(mi, p_fol)
if white:
    mel.set_material_instance_texture_parameter_value(mi, "BaseTexture", white)
mel.set_material_instance_scalar_parameter_value(mi, "VertexColorAmount", 0.0)
mel.set_material_instance_vector_parameter_value(mi, "Tint",
                                                 unreal.LinearColor(BUSH_TINT[0], BUSH_TINT[1], BUSH_TINT[2], 1.0))
mel.set_material_instance_scalar_parameter_value(mi, "Roughness", 0.9)
eal.save_loaded_asset(mi)
note("MI_Bush parent %s tint %s" % (FOLIAGE, BUSH_TINT))
bush = eal.load_asset(DST_PACKAGE + "/SM_Bush")
if bush is None:
    fail("SM_Bush missing for material assignment")
mats = list(bush.get_editor_property("static_materials"))
# The FBX ships one material group, so the re-import already lists a 'Bush_Leaves' slot whose
# interface is null (import_materials=False): with native=true that section would render the
# default material, so point EVERY existing slot at MI_Bush; only add a slot if there are none.
for i, sm in enumerate(mats):
    sm.set_editor_property("material_interface", mi)
    mats[i] = sm
if not mats:
    new_slot = unreal.StaticMaterial()
    new_slot.set_editor_property("material_interface", mi)
    new_slot.set_editor_property("material_slot_name", unreal.Name("bush"))
    mats.append(new_slot)
bush.set_editor_property("static_materials", mats)
eal.save_loaded_asset(bush)
note("SM_Bush static_materials now %d slot(s): %s" % (
    len(mats), [(str(s.get_editor_property("material_slot_name")),
                 str(s.get_editor_property("material_interface").get_name()) if s.get_editor_property("material_interface") else "NULL") for s in mats]))

with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[import_nature] OK")
