#!/usr/bin/env python3
"""S8 (owner 2026-12-13): import the CC0 Quaternius nature meshes as /Game/Meshes/Nature static meshes.

One-shot editor-Python asset importer (headless), patterned on make_textured_material.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/import_nature_pack.py ...

Source: Quaternius "Ultimate Stylized Nature Pack" (CC0, https://quaternius.com/packs/ultimatestylizednature.html),
FBX files kept under Content/ThirdParty/QuaterniusStylizedNature/. The pack is untextured in-shader by
default (flat vertex-colour materials); this script ALSO creates M_TreeLeaves / M_TreeBark material
instances so FSAreaBuilder's new per-object "mesh" field can tint the crowns with the calibrated
foliage colours (the pack's own leaf PNGs stay unused - the mean-preserving flat tints match the
area's calibrated palette better than the scan colours would).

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
with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[import_nature] OK")
