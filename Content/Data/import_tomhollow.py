#!/usr/bin/env python3
"""S9 step 1 (owner 2026-12-13): import Tom Hollow (low-poly 180 cm test fighter) from the owner's
GLB into /Game/Characters/TomHollow as a skeletal mesh, so area spawns can field him via the new
optional spawn "mesh" field (Manny stays the default).

One-shot editor-Python importer (headless), patterned on import_nature_pack.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/import_tomhollow.py ...

Source: assets_src/tomhollow/TomHollow_GLB/TomHollow.glb (owner download, kept under
Content/ThirdParty/TomHollow/; logged in docs/ASSETS.md). GLB carries LOD0 mesh + 11 animations +
palette material/textures. NOTE: the GLB rig uses its own bone suffixes (head.x, spine_03.x, ...);
the ReadMe's "UE5 Mannequin, Manny-retarget ready" note applies to the upstream FBX variant.

Steps: AssetImportTask on the .glb (Interchange glTF path, no FBX options), then list the created
assets and log the skeletal mesh bounds when the API exposes them. Height (~180 cm) is verified
in-game by the fighter_tom scenario (actor.Dummy_Tom.height), not here.
Writes a result file to %TEMP%\\import_tomhollow_out.txt (print() is invisible in -run=pythonscript).
Idempotent: replace_existing + save.
"""
import unreal

SRC = unreal.Paths.project_content_dir() + "/ThirdParty/TomHollow/TomHollow.glb"
DST = "/Game/Characters/TomHollow"
# Interchange mirrors the glTF node hierarchy: the mesh lands at <DST>/TomHollow/SkeletalMeshes/TomHollow
# (renaming/moving would churn redirectors for the skeleton + 11 anim sequences that reference it).
MESH_PATH = DST + "/TomHollow/SkeletalMeshes/TomHollow"
MESH_NAME = "TomHollow"             # the unit test FS.Area.SpawnMesh pins this path

LINES = []


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_tomhollow] " + str(msg))


import os
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_tomhollow_out.txt")


def fail(msg):
    note("FAIL " + str(msg))
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    raise RuntimeError(str(msg))


eal = unreal.EditorAssetLibrary

if not os.path.exists(SRC):
    fail("missing source " + SRC)
if not eal.does_directory_exist(DST):
    eal.make_directory(DST)

task = unreal.AssetImportTask()
task.filename = SRC
task.destination_path = DST
task.automated = True
task.replace_existing = True
task.save = True
# No task.options: the glTF/Interchange path takes its own defaults (mesh + animations + materials).
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
for r in getattr(task, "imported_objects", []) or []:
    note("imported " + str(r))

created = eal.list_assets(DST, recursive=True, include_folder=False)
note("assets in %s: %d" % (DST, len(created)))
anims = [a for a in created if "SkeletalMeshes/TomHollowA_" in a]
note("animation sequences: %d" % len(anims))
if not eal.does_asset_exist(MESH_PATH):
    fail("no skeletal mesh at " + MESH_PATH + " (created: " + str(created) + ")")

mesh = eal.load_asset(MESH_PATH)
try:
    bb = mesh.get_bounds()
    note("%s bounds: extent (%.1f, %.1f, %.1f) -> %.0f cm tall (z)" % (
        MESH_NAME, bb.box_extent.x, bb.box_extent.y, bb.box_extent.z, bb.box_extent.z * 2))
except Exception as e:  # bounds API may not exist on SkeletalMesh in python; the scenario verifies height
    note("bounds unavailable in editor python (%s); fighter_tom scenario verifies ~180 cm in-game" % e)

note("OK")
with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[import_tomhollow] OK")