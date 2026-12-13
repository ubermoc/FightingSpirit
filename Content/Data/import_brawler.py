#!/usr/bin/env python3
"""S9 step 2a (owner 2026-12-13): import the Brawler Animations pack (Fab, SainDeveloper) from the
owner's FBX downloads into /Game/Characters/Brawler:

  Armature.fbx  -> SK_Brawler skeletal mesh + its own skeleton (Unity/Mixamo-style bones:
                   Hips, Spine, Chest, Neck, Head, Left/Right_UpperArm/... + fingers)
  24 clip FBXs  -> AnimSequences A_<Clip> in /Game/Characters/Brawler/Animations, each imported
                   AGAINST that same target skeleton (FbxImportUI.skeleton), so every clip shares
                   one reference skeleton - the prerequisite for the IK Retargeter step (2b).

One-shot editor-Python importer (headless), patterned on import_tomhollow.py / import_nature_pack.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/import_brawler.py ...

Source: assets_src/brawler_animations (owner download; FBXs copied to
Content/ThirdParty/BrawlerAnimations/, logged in docs/ASSETS.md). Legacy FbxImportUI path (same as
import_nature_pack.py), because the animation clips need the explicit target-skeleton option.

Writes a result file to %TEMP%\\import_brawler_out.txt (print() is invisible in -run=pythonscript).
Idempotent: replace_existing + save.
"""
import unreal

SRC = unreal.Paths.project_content_dir() + "/ThirdParty/BrawlerAnimations"
DST = "/Game/Characters/Brawler"
ANIM_DIR = DST + "/Animations"
ARMATURE_SRC = SRC + "/Armature.fbx"
SKM_NAME = "SK_Brawler"
SKEL_NAME = "SK_Brawler_Skeleton"   # legacy FBX import names the skeleton <meshname>_Skeleton

CLIPS = [
    "Atk_P_1", "Atk_P_2", "Atk_K_1", "Atk_K_2", "Fight_Idle", "Guard_Idle", "Guard_Hit",
    "Hit_F", "Hit_B", "Quickstep_F", "Quickstep_B", "Walk_F", "Walk_B",
    "Grab_Start", "Grab_Atk_1_A", "Grab_Atk_1_B", "Grab_Break_A", "Grab_Break_B",
    "Grab_Idle_A", "Grab_Idle_B", "Grab_Throw_A", "Grab_Throw_B",
    "Grab_Walk_F_A", "Grab_Walk_F_B",
]

LINES = []


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_brawler] " + str(msg))


import os
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_brawler_out.txt")


def fail(msg):
    note("FAIL " + str(msg))
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    raise RuntimeError(str(msg))


eal = unreal.EditorAssetLibrary

if not os.path.exists(ARMATURE_SRC):
    fail("missing source " + ARMATURE_SRC)
if not eal.does_directory_exist(DST):
    eal.make_directory(DST)
if not eal.does_directory_exist(ANIM_DIR):
    eal.make_directory(ANIM_DIR)
# clean up probe imports left by API discovery runs
for probe in ("ProbeD", "ProbeA", "ProbeB", "ProbeC"):
    p = DST + "/" + probe
    if eal.does_directory_exist(p):
        eal.delete_directory(p)

# --- 1) Armature mesh + skeleton ---------------------------------------------------------------
task = unreal.AssetImportTask()
task.filename = ARMATURE_SRC
task.destination_name = SKM_NAME
task.destination_path = DST
task.automated = True
task.replace_existing = True
task.save = True
task.options = unreal.FbxImportUI()
opt = task.options
opt.import_mesh = True
opt.import_animations = False
opt.import_materials = False        # TIF body/arms/legs sets stay unused; Manny/TomHollow wear the looks
opt.import_textures = False
opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
opt.skeletal_mesh_import_data = unreal.FbxSkeletalMeshImportData()
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

created = eal.list_assets(DST, recursive=True, include_folder=False)
note("assets in %s after armature import: %s" % (DST, created))
skel = eal.load_asset(DST + "/" + SKEL_NAME)
if skel is None:
    fail("no skeleton at %s/%s" % (DST, SKEL_NAME))
try:
    bones = skel.get_bones()
except Exception:
    bones = []
note("%s: %d bones" % (SKEL_NAME, len(bones)))
skm = eal.load_asset(DST + "/" + SKM_NAME)
if skm is None:
    fail("no skeletal mesh at %s/%s" % (DST, SKM_NAME))
try:
    bb = skm.get_bounds()
    note("%s bounds: %.0f cm tall (z extent %.0f)" % (SKM_NAME, bb.box_extent.z * 2, bb.box_extent.z * 2))
except Exception as e:
    note("bounds unavailable (%s)" % e)

# --- 2) 24 clips, all against the SAME target skeleton ------------------------------------------
# UE 5.9 routes FBX through Interchange: the legacy FbxImportUI skeleton/anim options are ignored for
# anim-only imports ("nothing to import"). The working recipe (Epic staff, forums 2025): an
# InterchangePipelineStackOverride carrying a pipeline with common_skeletal_meshes_and_animations_
# properties.skeleton set + import_only_animations, assigned to task.options.
missing = []
for clip in CLIPS:
    src = SRC + "/Animations/" + clip + ".fbx"
    if not os.path.exists(src):
        missing.append(clip)
        continue
    pipe = unreal.new_object(unreal.InterchangeGenericAssetsPipeline, None)
    csma = pipe.common_skeletal_meshes_and_animations_properties
    csma.skeleton = skel
    csma.import_only_animations = True
    pipe.animation_pipeline.import_animations = True
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(pipe)
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_name = "A_" + clip
    t.destination_path = ANIM_DIR
    t.automated = True
    t.replace_existing = True
    t.save = True
    t.options = stack
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])

if missing:
    fail("missing clip sources: " + ", ".join(missing))

created = eal.list_assets(ANIM_DIR, recursive=True, include_folder=False)
note("anim assets: %d" % len(created))
bad = []
for clip in CLIPS:
    a = eal.load_asset(ANIM_DIR + "/A_" + clip)
    if a is None:
        bad.append(clip)
        continue
    try:
        length = a.get_play_length()
    except Exception:
        try:
            length = a.get_sequence_length()
        except Exception:
            length = -1.0
    if a.get_skeleton() is not skel:
        bad.append(clip + "(wrong skeleton)")
    note("A_%s length %.2f s" % (clip, length))
if bad:
    fail("clip problems: " + ", ".join(bad))

note("OK: %s + %d animations on skeleton %s" % (SKM_NAME, len(CLIPS), SKEL_NAME))
with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[import_brawler] OK")