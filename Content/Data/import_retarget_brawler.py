#!/usr/bin/env python3
"""S9 step 2b part 1 (owner 2026-12-13 override): retarget the named Brawler fight clips from the
Brawler rig (Unity/Mixamo style) onto the UE5 Manny mannequin skeleton, headless, via UE 5.9's
IK Rig script API (IKRig plugin, enabled by default; toolsets exposed with meta=(PythonCallable)).

Pipeline (all inside one -run=pythonscript commandlet run):
  1. UIKRig_Brawler_Source  <- AutoGenerateRetargetAssets characterization template for SK_Brawler
     UIKRig_Manny_Target    <- ... for SKM_Manny_Simple
     RTG_Brawler_to_Manny   <- default op stack, chains mapped by the characterizer
     (saved under /Game/Characters/Brawler/Retarget/)
  2. RunBatchRetargetWithResults duplicates the 11 named clips (Atk_P_1/2, Atk_K_1/2, Guard_Idle,
     Hit_F/B, Quickstep_F/B, Walk_F/B) and bakes retargeted copies on Manny's skeleton as
     /Game/Characters/Brawler/Retargeted/A_<Clip>_Manny (suffix "_Manny", overwrite on re-run).

The 11 clips are exactly the ones fix_plan S9 (2b) names for the GAS wiring step; the remaining
13 (Fight_Idle, Guard_Hit, Grab_*) stay on the Brawler skeleton until a round needs them.

Invocation (same pattern as import_brawler.py):
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/import_retarget_brawler.py
      -unattended -nosplash -nosound -stdout -NoLogTimes

Writes a result file to %TEMP%\\import_retarget_brawler_out.txt (print() is invisible in
-run=pythonscript). Idempotent: deletes and rebuilds its own assets on every run.
"""
import unreal

eal = unreal.EditorAssetLibrary
ats = unreal.AssetToolsHelpers.get_asset_tools()
arh = unreal.AssetRegistryHelpers

SRC_MESH_PATH = "/Game/Characters/Brawler/SK_Brawler.SK_Brawler"
TGT_MESH_PATH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
RTG_DIR = "/Game/Characters/Brawler/Retarget"
OUT_DIR = "/Game/Characters/Brawler/Retargeted"
RIG_SRC_NAME = "IKRig_Brawler_Source"
RIG_TGT_NAME = "IKRig_Manny_Target"
RTG_NAME = "RTG_Brawler_to_Manny"
SUFFIX = "_Manny"

# fix_plan S9 (2b): the clips the GAS wiring consumes.
CLIPS = ["Atk_P_1", "Atk_P_2", "Atk_K_1", "Atk_K_2", "Guard_Idle",
         "Hit_F", "Hit_B", "Quickstep_F", "Quickstep_B", "Walk_F", "Walk_B"]

LINES = []


def note(msg):
    LINES.append(str(msg))
    unreal.log("[import_retarget_brawler] " + str(msg))


import os
_OUT = os.path.join(os.environ.get("TEMP", "."), "import_retarget_brawler_out.txt")


def fail(msg):
    note("FAIL " + str(msg))
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    raise RuntimeError(str(msg))


# --- 0) API probe (fail early with a readable reason if the toolsets are missing) ----------------
for cls_name in ("IKRetargetEvaluationToolset", "IKRigDefinitionFactory", "IKRetargetFactory",
                 "IKRigDefinition", "IKRetargeter"):
    if not hasattr(unreal, cls_name):
        fail("unreal.%s missing - is the IKRig plugin loaded?" % cls_name)
toolset = unreal.IKRetargetEvaluationToolset
if not hasattr(toolset, "auto_generate_retarget_assets"):
    fail("IKRetargetEvaluationToolset.auto_generate_retarget_assets missing (UE 5.9 experimental API?)")

src_mesh = eal.load_asset(SRC_MESH_PATH)
tgt_mesh = eal.load_asset(TGT_MESH_PATH)
if src_mesh is None:
    fail("missing source mesh " + SRC_MESH_PATH)
if tgt_mesh is None:
    fail("missing target mesh " + TGT_MESH_PATH)
def mesh_skeleton(mesh):
    # USkeletalMesh::Skeleton is a protected UPROPERTY (no get_skeleton in python); the editor
    # property accessor reaches it (same object AnimSequenceBase.get_skeleton() returns).
    return mesh.get_editor_property("skeleton")


src_skel = mesh_skeleton(src_mesh)
tgt_skel = mesh_skeleton(tgt_mesh)
note("source %s skeleton %s | target %s skeleton %s" % (SRC_MESH_PATH, src_skel, TGT_MESH_PATH, tgt_skel))
if src_skel is tgt_skel:
    fail("source and target share a skeleton")

# --- 1) IK Rigs + retargeter (reuse if present), auto-characterized ------------------------------
if not eal.does_directory_exist(RTG_DIR):
    eal.make_directory(RTG_DIR)

def get_or_create(name, cls, factory):
    # delete+create is unreliable headless (cached package names survive delete until GC);
    # auto_generate_retarget_assets re-configures the assets anyway, so reuse what exists.
    p = RTG_DIR + "/" + name
    a = eal.load_asset(p)
    if a is not None:
        note("reuse existing " + p)
        return a
    a = ats.create_asset(name, RTG_DIR, cls, factory)
    if a is None:
        fail("create_asset failed for " + p)
    return a

rig_src = get_or_create(RIG_SRC_NAME, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
rig_tgt = get_or_create(RIG_TGT_NAME, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
rtg = get_or_create(RTG_NAME, unreal.IKRetargeter, unreal.IKRetargetFactory())

try:
    gen = toolset.auto_generate_retarget_assets(src_mesh, tgt_mesh, rig_src, rig_tgt, rtg)
    note("templates: source=%s target=%s" % (gen.source_template_name, gen.target_template_name))
except Exception as e:
    # "already set up" is fine: a previous run characterized and saved these assets
    if "already set up" in str(e):
        note("auto-generate skipped: IK Rigs already characterized")
    else:
        fail("auto_generate_retarget_assets raised: %r" % (e,))

# validation report (what the Retarget editor's output log would show)
try:
    report = unreal.IKRetargeterToolset.validate_retargeter(rtg, src_mesh, tgt_mesh)
    note("validate: ready=%s errors=%s warnings=%s" % (
        getattr(report, "is_ready", "?"),
        list(getattr(report, "errors", []) or []),
        list(getattr(report, "warnings", []) or [])))
except Exception as e:
    note("validate_retargeter unavailable (%r)" % (e,))

for asset, name in ((rig_src, RIG_SRC_NAME), (rig_tgt, RIG_TGT_NAME), (rtg, RTG_NAME)):
    eal.save_loaded_asset(asset)
note("saved %s" % ", ".join([RIG_SRC_NAME, RIG_TGT_NAME, RTG_NAME]))

# --- 2) batch-retarget the 11 clips onto Manny's skeleton -----------------------------------------
if not eal.does_directory_exist(OUT_DIR):
    eal.make_directory(OUT_DIR)

inputs = unreal.IKRetargetBatchOperationInputs()
inputs.source_mesh = src_mesh
inputs.target_mesh = tgt_mesh
inputs.ik_retarget_asset = rtg
inputs.target_path = OUT_DIR
inputs.suffix = SUFFIX
inputs.include_referenced_assets = False
inputs.overwrite_existing_files = True
inputs.retain_additive_flags = True
assets = []
for clip in CLIPS:
    p = "/Game/Characters/Brawler/Animations/A_%s" % clip
    if not eal.does_asset_exist(p):
        fail("missing source clip " + p)
    assets.append(arh.create_asset_data(eal.load_asset(p)))
inputs.assets_to_retarget = assets

try:
    results = toolset.run_batch_retarget_with_results(inputs)
except Exception as e:
    fail("run_batch_retarget_with_results raised: %r" % (e,))

bad = []
made = []
for r in results:
    # python renders the enum as "<IKRetargetBatchAssetStatus.RETARGETED: 0>" - normalize case
    status = str(r.status).upper()
    src = str(r.source_asset) if r.source_asset else "?"
    if "RETARGETED" in status:
        made.append(r.retargeted_asset_path or str(r.retargeted_asset))
        note("RETARGETED %s -> %s" % (src, r.retargeted_asset_path))
    else:
        note("%s %s: %s" % (status, src, r.reason))
        if r.was_requested:
            bad.append(src + ": " + r.reason)

# sanity: every copy exists on Manny's skeleton with a nonzero length
for clip in CLIPS:
    p = "%s/A_%s%s" % (OUT_DIR, clip, SUFFIX)
    a = eal.load_asset(p)
    if a is None:
        bad.append("missing " + p)
        continue
    if a.get_skeleton() is not tgt_skel:
        bad.append(p + " not on Manny's skeleton")
    if a.get_play_length() <= 0.0:
        bad.append(p + " zero length")
    eal.save_loaded_asset(a)
    note("copy %s length %.2f s" % (p, a.get_play_length()))

if bad:
    fail("batch problems: " + "; ".join(bad))
note("OK: %d retargeted copies on Manny's skeleton in %s" % (len(made), OUT_DIR))
with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[import_retarget_brawler] OK")