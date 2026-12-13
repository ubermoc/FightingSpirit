# Fix plan
## Owner modernisation (2026-12-13, loop/owner-notes.md top) - applies from the first round after R66.
1. PBR TEXTURES (normal + roughness, same CC0 packs) - DONE (round 67): M_FS_Textured grew optional
   NormalTexture/RoughnessTexture + NormalStrength/RoughnessMix (flat fallback when absent, unit-tested);
   builder loads them sRGB-off; T_CabinSiding_NM/_R + T_DeckPlanks_NM/_R (dark_planks + weathered_brown_planks,
   1k, DX normals, cabin rotated 90 deg to match the albedo) bound on arch_wood_siding + arch_wood_deck.
   Score 65.19 (best 65.08). Remaining: extend the same pattern to the other textured slots as the packs allow.
   R68 did the fence/prop slots: old_planks_02 nor_dx + Rough 2k -> T_FencePost_NM/_R (raw) + T_FenceRail_NM/_R
   (rot 90 CCW to match T_FenceRail, MAD 0.0 verified) via the new reusable Content/Data/make_pbr_maps.py;
   bound on arch_wood_post/wood_fence_post/wood_rail/wood_gate + prop_wood_rough/wood_grey (raw T_FencePost maps)
   and prop_wood_weathered (existing T_DeckPlanks maps). New object.<Name>.pbr measure key (both maps bound,
   DefaultTexture excluded by name) pinned by area_refcam (Fence_Front_Post_1.pbr/StrikePost_1.pbr == 1).
   Score 65.25 (best 65.19). Remaining: arch_roof_shingle (ambientCG normals need a green-channel flip first)
   and wood_brown/T_PorchWood (no map in a matching pack yet).
2. (rest of the owner's modernisation list unchanged - see owner-notes.md.)

## Parser robustness (R69 bugs) - DONE: area-JSON ReadVec/ReadColor/ReadVec2 now reject non-number
   array elements (AsNumber() read strings/nulls as a silent 0 - R34's silent-zero class one level
   down); 4 rejection cases in FS.Area.ParseJson, mutation-proven. OPEN follow-ups, same swallow class
   (scan-ranked, not yet fixed): (a) scatter weights unvalidated and all-zero weights silently put
   every instance on the last mesh (FSAreaBuilder ParseScatter weights loop + FFSScatterPlacer::Place
   Pick loop) - test idea: reject zero-sum weights at parse, unit case with 2 meshes; (b) scenario
   parser accepts a string "timeout"/"for"/"yaw"/"fov" and silently keeps the default (FSScenarioSubsystem
   top-level timeout / ReadFor / wait_until timeout / teleport yaw / camera fov) - test idea:
   FFSScenario::Parse rejection cases mirroring the FS.Area.ParseJson block.

## Top-10 worst problems (round 65 review, 2026-12-13; most important first, each with a test idea)
Basis: round 65 (review) - full suite loop/runs/20261213-152311 - 13/13 PASS, VISUAL 64.73 (best 65.08, -0.35,
ratchet safe), BUILD OK + UNIT 29/29 (build-20261213-152154), known_red empty, console clean (only editor-plugin
MCP port-8000 bind noise + engine DLL probes). All 23 screenshots opened. Worst cells unchanged: upper-left 0.47
"render too bright", lower-left 0.43, lower-centre-left 0.42, upper-right 0.37. Owner-notes 2026-12-13 14:25
"LIGHTING IS NEXT" overrides the rest, and R64 proved the C++ env fields it needs do not exist yet, so the
lighting BUILD round is first and the area tune second.

 1. LIGHTING (owner 14:25, overrides) - DONE (round 66): env fields shipped (build round) and tuned
    (sun_source_angle 3.0, sun_shadow_amount 0.85, sun_color [1.0,0.90,0.78], exposure_ev 0.5; yaw 135 kept -
    ref shadows already fall camera-right), pinned by area_refcam env.<key> checks. Score 65.09 (baseline
    64.76), proof crops stump_field 39.5->40.3, strike_posts 50.1->51.0, side_deck/front_fence_gate flat (deck
    pale-read still per R64 verdict). Remaining lighting-adjacent residue lives under items 2/5. Test: kept -
    area_refcam env checks + the four crops.
2. SKY / UPPER BAND + TREE-LINE (upper-left 0.47 "render too bright"; ref (108,107,72) vs render (136,131,91)):
   the upper-left trees + sky read brighter and more saturated than the photo's hazy pale band; R61 showed
   SkyLuminanceFactor feeds the skylight capture, so a sky/tree-line-only fix needs a decoupled knob or albedo
   toward the photo's pale tone (tree-line, NOT global exposure - the foreground is the too-bright side).
   Test: patch-sample the three sky bands + tree-line rows ref-vs-render; A/B tree-line albedo; look at
   compare.png upper-left + refcam top band.
3. FOREGROUND FLOWER BED (lower-left 0.43 + lower-centre-left 0.42, ssim 0.26-0.35): tall saturated purple
   lavender spikes + bright white hydrangea blobs + yellow dots read as bright clumps vs the photo's low green
   edging on the mulch strip (gas_props, proportions, refcam bottom band). Test: crop the bottom band of
   compare.png; shorten/desaturate lavender + white caps, green-dominant bed tint; A/B score + look.
4. GARDEN CABBAGES + CAPS (upper-right 0.37): cabbages render pale grey-teal and magenta/pink caps sit between
   the rows vs the photo's green-gold rows (garden_plot, crop_row, walk_chase). Test: crops.py garden_beds + open
   garden_plot.png; warm/green the cabbage slot tints (B <= G*0.65), shrink or drop the caps inside vegetable
   rows; A/B.
5. SAND-RING SHADOW WEDGE (overview/smoke/refcam): a distinct dark triangular wedge covers about a quarter of
   the ring vs the photo's clean sunlit ring. Test: crop the ring in overview + compare.png; back-project the
   wedge pixels to their caster (R12 lesson) before choosing cast_shadow:false or a nudge; A/B ring cell +
   walk_ring.
6. DECK PALE COOL GREY (proportions/gas_props/refcam): R64 verdict = shadow/lighting + distance minification;
   tint and plank seams are exhausted (both strip A/Bs cost and were reverted, comments in training_yard.py);
   blocked on item 1. Test: after item 1, patch-sample deck-top medians vs the photo (ref 107.5,105,102);
   side_deck crop similarity before/after.
7. RING EDGE PALE WHITE PEBBLES (walk_ring/props): swap RingStone_1-56 to free CC0 rock meshes, keeping the
   measured names so proportions keeps measuring. Test: A/B the ring cell + walk_ring crop.
8. OVERVIEW LAWN CROSS-HATCH + SLAB-FLAT GRAVEL (overview): the 200 cm grass repeat reads as a regular weave from
   the air and the gravel drive is a flat slab with a hard edge. Test: crop the overview right band + gravel;
   larger tiling_cm and/or an offset second grass texture; score + look.
9. LAWN_FG RESIDUAL = LEAF-CARD DENSITY (worst crop nine rounds; lawn_closeup/bush_closeup/smoke): shrubs read
   as angular pale-green shard piles at ground level vs the photo's dense lit foliage mass (the flat pale slab
   top-left of lawn_fg is pre-existing). Mesh-side leaf pass on the SM_Bush_Common / SM_Bush family. Test:
   bush_closeup.png patch + lawn_fg crop similarity before/after.
10. GAMEPLAY GAP + BAG CANVAS: S6 remainder (sand-ring sparring circle, plum-post footwork course) + S7 talent
    trees (core of docs/DESIGN.md); the heavy bag still reads a smooth cream capsule (no canvas skirt / rope
    hang, wear_bag/walk_chase/props). Owner order: photo-likeness first until critic 8.5 on 3 kept area rounds.
    Test: a scenario per remaining prop asserting the GAS effect; FS.Talents.* unit tests; crops bag_stand.

## R58 STATUS (area, owner item 7: dummy + bag re-check vs photo): DONE (size half).
Wing Chun dummy uniform x1.25 (178 -> 222 cm): on the aligned wing_chun crop the ref trunk top reaches the
deck board line while the render's sat ~40 px below (210 vs 170 sheet px) - photo wins over the brief's 1.6 m
trunk. HeavyBag bottom 85 -> 90 cm (PICKS z + brief "about 90 cm"); bag LENGTH left at 123.6 because the
pin-derived photo scale (beam top row 337 @ z260, bag bottom row 425 @ z90 = 1.93 cm/px at bag depth) puts the
ref bag at ~122 cm = current, and proportions caps it at 125 - the remaining bag gap is canvas CONSTRUCTION
(cream canvas skirt vs smooth capsule), a separate item. proportions extended: dummy >= 200, bag bottom >= 88.
VISUAL 65.07 (best 65.08, inside the 1.0 ratchet); crops wing_chun 39.3 -> 41.1, bag_stand 42.1 -> 42.2.
-All 13/13 PASS (20261213-122741), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 90,
dummy 222.4). NOTE: the area JSON regenerates with tools/gen_area.py (the module's __main__ only verifies).
No C++ / FSTuning.h change. Nothing committed. NEXT: bag canvas construction (skirt + rope hang) or worst
crop lawn_fg tufts / stump_field wood tone; sky band rows 0-60 still C++ (review/build round).

## R56 STATUS (area, owner item 4 hills+haze = top-10 #1 sky half): FAR-HAZE ALBEDO LIFT = DONE, sky band remains.
Patch-sampled R55 refcam vs the photo in 20-row bands (rows 0-180): sky 0-60 renders 0.82-0.87x (dark/cool;
only SkyAtmosphere reaches it - C++, deferred), horizon 60-140 0.75-0.98 (B channel worst, left 0.66),
foreground 140-180 ALREADY 1.16-1.19x too bright (worst cells say "render too bright") - so global exposure is
out. A/B fog_density 0.012->0.018 lifted rows 60-140 to ~1.0 but pushed the foreground to 1.22-1.32 -> 64.65
(-0.42); 0.015 -> 64.97 (-0.10); both REVERTED (height fog cannot separate horizon from foreground). A/B
hills_mid lift (0.42,0.5,0.38 -> 0.52,0.58,0.48) -> 65.02, REVERTED (dark rows are tree-band + mid-ridge mix;
lifting flattens the R43 layering). KEPT: foliage_far (0.73,0.76,0.73) -> (0.85,0.87,0.84) + hills
(0.81,0.82,0.77) -> (0.90,0.91,0.87). VISUAL solo 65.08 (20261213-114537/114912), -All 65.06 (20261213-114950)
vs best 65.07 (drop 0.01, inside the ratchet). Crops: chimney 31.69 -> 40.9 (pale far backdrop behind the
stack now matches), stump_field 34.96 -> 35.7, lawn_fg 29.64 -> 29.7 (tuft geometry, untouched). area_refcam
extended: Hill_1/Hill_5 onscreen == 1 (lifted haze layers stay in frame). -All 13/13 PASS, proportions green
(door 203.5, rail 140, fence 115.2, bag bottom 85). No C++ change. Nothing committed. NEXT: sky band rows
0-60 still ~0.85x dark (SkyAtmosphere tint = C++, review/build round), or worst crop lawn_fg tufts.

## R55 STATUS (build, top-10 #1 geometry half): ROOF PITCH + CHIMNEY HEIGHT = DONE. owner item 6: 36 deg roof put
ridge + chimney ~50-75 px above the photo. cabin.py PITCH 36 -> 29 deg (ZR rides the porch beam, ridge 6.2 ->
5.5 m) and CH_TOP +1.50 -> +1.20 m over the ridge (top 8.0 -> 6.8 m); Blender re-export + UE headless re-import
(import report PASS, ratio 1.0). training_yard.py ARCH_BOUNDS/CABIN_FEATS + area_refcam/yard_meshes pins
re-derived to the new measured 684.4 cm; yard_meshes_preview.json bounds updated. Reprojection residuals fell:
Cabin_Apex_R ~45 -> 24 px, Chimney_Top ~75 -> 31 px. Patch-sampled R54 refcam vs the photo: roof FRONT ratio
~1.0 (tint already right - do NOT darken), sky bands ~0.82-0.95 (darker, separate job). VISUAL 62.99 -> 65.07
(above the old best 64.10). -All 13/13 PASS (20261213-113043), proportions green (door 203.5, rail 140, fence
115.2, bag bottom 85). No C++ change. Nothing committed. NEXT: top-10 #1 sky half (upper bands ~15% dark/cool
vs the photo's pale warm haze - ENV skylight/exposure, NOT the roof tint).

## R54 STATUS (area, owner-notes item 3): LAWN COLOUR + MEADOW = DONE. Patch-sampled R53 refcam vs the photo:
lawn rendered 12-21% too light (fg ref (103,102,50) vs (131,128,65)), so grass/pasture/field_far albedo dropped
per-channel toward the ref mean (R46 method); new Meadow_Fields scatter (SM_MeadowTuft_A 0.5 + MegaKit tall
grasses, 20-40 cm, dry_jitter 0.55 -> straw-yellow, 24,607 instances over the far field band, own 160-210 m
cull, Garden_Bed_3 + Field_2 excluded). VISUAL 62.94 -> 62.99 (lawn_fg colour 0.752; stump_field 35.84 -> 35.0).
scatter_closeup extended (Meadow_Fields count checks + meadow_band shot). -All 13/13 PASS (20261213-111156),
proportions green. No C++ change. Nothing committed. Next: top-10 #1 (roof/sky band too bright/cool + chimney).

## R52 STATUS (area, owner-notes item 2): BARE-DIRT WEAR PATCHES = DONE. Six M_FS_Patch planes (new "wear_dirt"
mat: T_MudLeaves, tiling 90, macro 260, edge_softness 0.5, tint [0.26,0.20,0.13]) sit on the lawn top (z 1.0-1.6)
under the bag stand (500x400, beam yaw), at the Wing Chun dummy (340x300), at both deck step landings (280x240)
and along the gate path (460x280 gate->PathStone_Start + 360x260 Start->PathStone_7). Their ground-contact
footprints feed grass_exclusions() automatically, so no tufts grow on the dirt (lawn scatter budget unchanged).
VISUAL 63.18 -> 63.01 (drop 0.17, inside the 1.0 ratchet); lawn_fg 29.55 -> 29.6 (that crop is the front-fence
foreground lawn, outside item 2's scope). scatter_closeup extended: Wear_* width/height checks + wear_bag shot.
-All 13/13 PASS (20261213-104137), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 85). No C++
change. Nothing committed. NEXT owner item: 3. LAWN COLOUR (#8fa252 sunlit / yellower meadow tufts).

## R51 STATUS (bugs): PROP HIT WOBBLE NEVER MOVED ANYTHING - FIXED. AFSAreaBuilder::SpawnObject made every area mesh
Static, and the engine refuses SetRelativeLocation on a registered Static component in a game world, so the S6 hit
wobble on HeavyBag/StrikePost_1-3/WingChunDummy was dead and logged 220 "has to be 'Movable'" PIE warnings per -All
run. gas_target visuals now spawn Movable (plain decor stays Static) and AFSPropTarget::SetVisualComponent upgrades a
Static visual; new harness keys wobble_peak / visual_offset; unit test FS.GAS.PropWobble (negative control: 0.00 cm
with the fix off); gas_props asserts each prop's wobble_peak >= 2 (4.52 cm) and rest. Owner photo-likeness list is
unchanged: NEXT area item = 2. BARE-DIRT WEAR PATCHES.

## R50 STATUS (area, owner-notes 2026-12-13 10:00 photo-likeness list): item 1 GARDEN = DONE (first full pass).
Flat green box rows replaced by tended beds: dark furrow soil (soil_garden) + 8 cm mounded ridges + 24 real 3-D
crop-row scatters (Quaternius Crops, slots recoloured through the foliage shader: bean=Carrot_4 sunk 76 cm so the
root is underground, kale/lettuce/cabbage=Lettuce_2-4, sage=Corn_1-2, grain=Wheat_4), stakes + twine on the left
bean rows and a trellis at the right plot's upper-right end, a 5-row golden grain strip. Right plot yaw 45 / left
beds yaw 40 (ref row slope). refcam 63.08 -> 63.18; crops garden_beds 31.1 -> 37.4, crop_field 46.4 -> 47.4.
Remainder (optional, later): left-bed rows still thinner/more regular than the ref's bushy mass; kale reads a touch
teal; far-left band rows are tiny at refcam. NEXT owner item: 2. BARE-DIRT WEAR PATCHES (patch shader) under the
bag, at the dummy, deck step landings, gate path; exclude the lawn scatter there.

## R45 STATUS (area label, owner-notes FIGHTERS override): S9 (2c) remainder DONE - Guard_Idle +
## Walk_F/B wired data-driven. AbilityAnims.json gained "Ability.Guard" (Singles) + a "locomotion"
## section (walk_forward/walk_back); new UFSAbility_Guard (tag Ability.Guard, free, GuardDuration
## 0.6 s) plays the retargeted stance via the DefaultSlot montage; new "Guard" input (RMB / Y) grants
## + activates it; AFSCharacter::DriveLocomotionAnim (Tick) layers the walk cycles while moving on the
## ground, forward vs backward by view-relative velocity, restarted only on direction flip. Proof:
## BUILD OK + UNIT 21/21 (build-20261213-051308) incl. new FS.GAS.GuardWalk (bindings, guard count,
## walk-F-once / no-restart / walk-B-on-flip); DashCostsStamina granted-ability count 3 -> 4.
## Scenario gas_guard_walk.json (test_fighters): press Guard -> A_Guard_Idle_Manny >= 1; hold Move fwd
## -> A_Walk_F_Manny >= 1; hold Move back -> A_Walk_B_Manny >= 1 (all exactly 1 in the measures).
## Suite: -All 10/10 PASS (loop/runs/20261213-051422), VISUAL 63.86 == best (no area edit; ratchet
## safe), known_red empty, consoles clean, FSTuning.h +GuardDuration -> docs/build-log.md entry.
## Screenshot gas_guard_walk.png: Manny mid-stride (walk montage), Tom idle upright, correct
## proportions. REMAINING S9: nothing from the owner's (1)(2)(3) list - step (3) "scenario that plays
## each and asserts" now covers all 11 wired clips except the 2 unbound extras (A_Atk_K_2,
## A_Quickstep_B unused by design). Next fighters step if the owner wants: Tom-driven fighter round or
## Guard_Hit / grab clips; else back to yard polish (owner: only when S9 is blocked or done).
## R44 STATUS (build job): S9 (2c) part 1 DONE - VICTIM HIT REACTIONS wired data-driven. Content/Data/
## AbilityAnims.json gained a "reactions" section (hit_front -> A_Hit_F_Manny, hit_back -> A_Hit_B_Manny,
## parsed by FSAnimConfig alongside the ability bindings); UFSAbility_LightAttack now plays the react clip
## on every landed victim (front when dot(victim fwd, -push) >= 0, i.e. the attacker stands where the
## victim faces). New AFSCharacter::GetHitReactionAnim + debug key facing.yaw. Unit test FS.GAS.HitReaction
## (both directions, Manny skeleton, exact counts) and scenario gas_reactions.json (front hit on
## Dummy_Manny, then a back hit from a drift-absorbing teleport; Hit_F=1 + Hit_B=1, screenshot shows the
## dummy facing away). Suite: BUILD OK, UNIT 20/20 (build-20261213-045624), 9/9 PASS + VISUAL 63.86
## (== best, no area edit; loop/runs/20261213-045908), consoles clean. FSTuning.h untouched -> no
## build-log entry. REMAINING S9 (2c): Guard_Idle + Walk_F/B via ABP/locomotion, TomHollow retarget only
## if a Tom fighter round needs it. Nothing committed.
## R43 STATUS (area job): training_yard.py (+ area_refcam pins). Top-10 #1 hill-layer step landed: new
## hills_mid material (green-grey ridge tone) + 4 ridge spheres (Hill_9-12, 500-620 m out, tops v58-63)
## layered BETWEEN the pale far ridge and the dark Hill_6-8 tree line - the ref's "layered rolling
## hills" band. Score 63.42 -> 63.86 (+0.44, NEW BEST over 63.48; deterministic - both -All runs agree);
## proportions kept passing; suite 8/8 (loop/runs/20261213-044426), known_red empty. UNBLOCKING FIX:
## -All crashed at gas_basics (EXCEPTION_ACCESS_VIOLATION in PlayOneShot via UFSAbility_Dash) because
## R42's FSAnimConfig static cache holds RAW anim pointers GC can't see - a GC during an earlier
## scenario's map load purged the clips (dash-only crash; R42's single 8/8 run dodged GC timing).
## Fix: Resolve() now AddToRoot()s each loaded clip (matches the forever-lived cache). FSTuning.h
## untouched -> no build-log entry. Worst cells unchanged (0.46/0.40/0.39/0.36 - shape work is slow).
## Next area round: #1 disc rim (walk_chase horizon) or #5 ring pebble mesh swap. Nothing committed.
## R42 STATUS (build job): S9 (2b) remainder DONE - the 11-clip retarget is now WIRED into GAS data-driven.
## Content/Data/AbilityAnims.json (retargeted_dir + abilities{tag: combo[]/anim}) binds Ability.Melee.Light ->
## [A_Atk_P_1, A_Atk_P_2, A_Atk_K_1]_Manny and Ability.Dash -> A_Quickstep_F_Manny; AFSCharacter resolves + caches
## once (missing file/asset falls back to the legacy Manny anims), PlayOneShot counts plays -> new debug key
## anim.<Name>. New unit test FS.GAS.AnimWiring (bindings on Manny skeleton + activate-and-count) and scenario
## gas_anims.json (3-hit string plays all 3 clips, combo reaches 3, dash plays quickstep; 5/5 checks). Suite:
## BUILD OK, UNIT 19/19 (build-20261213-041830), 8/8 PASS + VISUAL 63.42 (best 63.48, ratchet safe), consoles clean.
## Next build round: S9 (2c) - Hit_F/B react montage on the victim in LightAttack, Guard_Idle + Walk_F/B (ABP),
## then a Tom-fighter round if needed. No FSTuning.h change -> no build-log entry. Nothing committed.
## R41 STATUS (review job): NO game code changed. Full suite loop/runs/20261213-040227: BUILD OK, UNIT 18/18,
## 7/7 PASS, VISUAL 63.42 (best 63.48, ratchet safe), console clean (engine DLL/Zen/font noise only),
## known_red empty. All 9 shots opened (compare/refcam/overview/smoke/walk_chase/walk_ring/proportions/
## gas_basics/fighters); worst cells unchanged vs R35 (upper-left 0.46, upper-centre-right 0.40,
## bottom-centre-right 0.39, bottom-centre-left 0.36 - all "colour close; shapes/layout differ"). Top-10
## rewritten below. Next build round: owner-notes NEXT JOB = S9 (2b) remainder - wire the 11 A_<Clip>_Manny
## montages into the GAS abilities data-driven + play-each scenario with screenshots.
## R37 STATUS (area job): training_yard.py only. Top-10 #1 first move landed: far mats pulled to the
## warm fog tone (foliage_far/hills) + the tree-line band made continuous by widening the EXISTING
## foliage_dark crowns x1.35 (same object count - R33's added-band lesson). Score 63.34 -> 63.42
## (two deterministic runs 024534/024711; best stays 63.48, floor safe); worst cells unchanged - the
## remaining horizon delta is SSIM-scale silhouette work (taller/layered hill shapes), next round.
## Reverted after A/B: added tree-band 63.11, garden+widen 62.09, flower-cap shrink 63.39.
## R35 STATUS (review job): no game code changed. Full suite green (loop/runs/20261213-020942): BUILD OK, UNIT 15/15, 6/6 PASS, VISUAL 63.48 (== best, ratchet safe), console clean, known_red empty. All 8 screenshots opened; top-10 rewritten below from compare.png worst cells (upper-left 0.46, upper-centre-right 0.40, bottom-centre-right 0.39, bottom-centre-left 0.36) + ground-level shots. Texture override (owner 2026-12-13) is COMPLETE; remaining delta is silhouette/geometry (hills, rocks, bushes) and the S6/S7 gameplay gap.
## S9 FIGHTER ASSETS (owner downloaded them 2026-12-13 into assets_src/; do after the S8 tree step, one per round)
(1) DONE R38 - TomHollow.glb imported headless (Content/Data/import_tomhollow.py, UE Interchange glTF path; GLB copied to Content/ThirdParty/TomHollow/, logged in docs/ASSETS.md) to /Game/Characters/TomHollow/TomHollow/ (mesh TomHollow + skeleton + physics asset + 11 anim sequences + palette material/textures); bounds 181 cm. Swappable test fighter = optional spawn `mesh` field (FFSAreaSpawn::Mesh; empty/bad path keeps Manny default); new unit test FS.Area.SpawnMesh + hand-written area test_fighters.json + scenario fighter_tom.json (Tom 170-190, Manny/player default). CAVEATS: gen_area.py (frozen) whitelists spawn keys class/name/pos/yaw and drops `mesh`, so test_fighters.json is maintained by hand; the GLB rig uses its own bone suffixes (head.x, spine_03.x), NOT plain UE5 Mannequin names - Manny's ABP may not drive him cleanly (ReadMe's retarget note applies to the upstream FBX variant).
(2) Import the 24 Brawler FBX clips from assets_src/brawler_animations/Animations (skeleton is their own Armature.fbx). (2a) DONE R39 - Armature.fbx -> /Game/Characters/Brawler/SK_Brawler (176 cm) + SK_Brawler_Skeleton (Unity/Mixamo rig: Hips/Spine/Chest/Neck/Head, Left/Right_* arms/legs, finger chains, toes, eyes); all 24 clips imported headless (Content/Data/import_brawler.py, FBXs copied to Content/ThirdParty/BrawlerAnimations/) as /Game/Characters/Brawler/Animations/A_<Clip>, ALL on the shared target skeleton; new unit test FS.Assets.BrawlerAnimSet (mesh + >=60 bones + 24 clips, same skeleton, nonzero length). UE 5.9 gotcha: FBX import routes through Interchange and the legacy FbxImportUI anim options are IGNORED - anim-only imports need an InterchangePipelineStackOverride (add_pipeline of a pipeline whose common_skeletal_meshes_and_animations_properties has skeleton=SK_Brawler_Skeleton + import_only_animations=True) as task.options. (2b) IN PROGRESS - part 1 DONE R40: UE 5.9 exposes the whole IK Rig/Retargeter pipeline to Python (IKRig plugin toolsets, meta=(PythonCallable)): Content/Data/import_retarget_brawler.py (headless, idempotent, result file in %TEMP%) builds IKRig_Brawler_Source + IKRig_Manny_Target + RTG_Brawler_to_Manny in /Game/Characters/Brawler/Retarget/ via IKRetargetEvaluationToolset.auto_generate_retarget_assets (Mixamo + Fortnite Humanoid templates - no manual bone mappings needed) and bakes the 11 GAS-wiring clips (Atk_P_1/2, Atk_K_1/2, Guard_Idle, Hit_F/B, Quickstep_F/B, Walk_F/B) as A_<Clip>_Manny on Manny's skeleton in /Game/Characters/Brawler/Retargeted/ via run_batch_retarget_with_results (overwrite on re-run); new unit test FS.Assets.BrawlerRetargetManny (11 copies on Manny skeleton, nonzero length, retargeter exists). REMAINING (2b): DONE R42 - GAS wiring data-driven: Content/Data/AbilityAnims.json (retargeted_dir + abilities keyed by tag: "combo"[] / "anim") binds Ability.Melee.Light -> A_Atk_P_1/P_2/K_1_Manny and Ability.Dash -> A_Quickstep_F_Manny; AFSCharacter resolves+ caches once (missing file/entry/asset falls back to the legacy Manny MM_Attack anims), PlayOneShot counts plays per clip -> new debug key anim.<AnimName>; unit test FS.GAS.AnimWiring + scenario gas_anims.json assert each clip ran. (2c) IN PROGRESS - part 1 DONE R44: victim hit reactions data-driven - AbilityAnims.json "reactions"
{hit_front: A_Hit_F_Manny, hit_back: A_Hit_B_Manny}; UFSAbility_LightAttack plays the react clip on the
victim (front when dot(victim fwd, -push) >= 0); AFSCharacter::GetHitReactionAnim + facing.yaw debug key;
unit test FS.GAS.HitReaction + scenario gas_reactions.json (Hit_F=1, Hit_B=1, shot checked). REMAINING
(2c): Guard_Idle + Walk_F/B via ABP/locomotion, TomHollow retarget only if a Tom fighter round needs it.
(3) MetaHuman base at C:/Users/Ubermoc/Downloads/mhc_base.mhpkg is a 482 MB MetaHuman Creator package: leave for the owner to import through the editor's MetaHuman plugin; do not unzip by hand.
## S8 TEXTURES (owner asked 2026-12-12; do this BEFORE more colour tweaks, plateau at ~62 shows flat colour is spent)
OWNER CONSENT GIVEN 2026-12-12 FOR ANY FREE DOWNLOAD (see PROMPT.md rules + docs/ASSETS.md). Preferred order: (a) download free CC0 PBR textures (Poly Haven / ambientCG: wood planks, roof shingles, fieldstone, grass, gravel, sand, bark/foliage) and free tree/prop meshes; (b) fall back to PROCEDURAL textures with Python/PIL (scripts/gen_textures.py -> Content/Textures/*.png) where nothing suitable exists: wood grain + plank lines, brown shingle rows, fieldstone, grass blades/noise, gravel, sand, foliage speckle.
Steps, one per round: (1) DONE R18 - generator at Content/Data/gen_textures.py (tools/ is frozen) writes 4 seamless
1024x1024 PNGs (T_Wood/T_Shingle/T_Grass/T_Stone) to Content/Textures/ + unit test FS.Textures.TilingPngs (size,
wrap-seam, non-flat); (2) DONE R20 - Content/Data/make_textured_material.py (headless editor-Python, idempotent)
creates /Game/Materials/M_FS_Textured: triplanar world-scale UVs (WorldPosition/TileSize projected XY/XZ/YZ,
blended by |normal| axis weights) + params BaseTexture (texture), Tint (vector, white), TileSize (scalar, 200 cm),
Roughness (scalar, 0.85); unit test FS.Assets.TexturedMaterial pins the parameter contract + MID round-trip;
(3) DONE R24 - area-JSON materials take optional "texture" (PNG name in Content/Textures, validated plain
identifier) + "tiling_cm"; FSAreaBuilder loads the PNG at runtime as a transient sRGB/wrap UTexture2D with a
linear-light box-filtered mip chain, instances M_FS_Textured (BaseTexture/Tint/TileSize/Roughness) with
Tint = color / mean(texture) so "color" stays the calibrated mean, falls back to flat colour if the texture or
material is missing; new measure key object.<Name>.textured; unit test FS.Area.TexturedMaterials; material
triplanar weights fixed to sharpened L1 (|N|^4 / sum) - L2 brightened non-axis faces up to 1.41x. Applied:
wood_cabin (T_Wood, 200 cm) on Cabin_Body/Gables/Gable_Wall_R, shingle (T_Shingle, 300 cm) on both roof
slopes + side-porch roof; area_refcam pins 4 x textured==1. Score 62.93 -> 62.87 (shingle 200 cm 62.83).
(4) STARTED R25 - downloaded CC0 Poly Haven sparse_grass -> T_GrassLawn (grass + pasture, 200 cm) and sand_01 ->
T_SandRing (sand ring, 150 cm), logged in docs/ASSETS.md; A/B 62.87 -> 62.95 (lawn) -> 62.99 (+ring) -> 63.00
(+pasture); area_refcam pins Yard_Lawn/Front_Lawn/Ground/SandRing textured==1. (4) DONE R26 - cabin walls
+ gables -> Poly Haven dark_planks rotated 90 deg (T_CabinSiding, vertical boards, 200 cm; 63.00 -> 63.02;
weathered_plank_siding 63.01), roof -> ambientCG RoofingTiles015A (T_RoofShingle, 290 cm; score flat 63.02,
finer tab grain); FS.Textures.TilingPngs now checks EVERY T_*.png (8-bit BGRA8, 1024^2, seam, not flat) and
that every area-JSON material "texture" names an existing PNG (proved: 16-bit probe + typo both fail it);
area_refcam pins Gable_R/Gable_L/SidePorch_Roof textured==1. (5) STARTED R27 - wood: deck + porch floor -> Poly Haven weathered_brown_planks as GREY high-pass (T_DeckPlanks, 180 cm; raw colour scan made a blue-brown camouflage), fence posts + striking posts -> old_planks_02 (T_FencePost, 200 cm), rails -> same rotated 90 (T_FenceRail); score 63.02 -> 63.02 (raw-colour deck 63.03); area_refcam pins Deck/Porch_Floor/Fence_Front_Post_1/Fence_Front_Rail_1_1/StrikePost_1 textured==1. DONE R28 - gravel drive -> Poly Haven gravel (T_GravelDrive, 200 cm), chimney -> Poly Haven rock_wall fieldstone (T_ChimneyStone, 200 cm); score 63.02 -> 63.10 (new best); area_refcam pins Chimney/GravelDrive textured==1. DONE R29 - porch/pergola timber: Poly Haven weathered_planks
(2 m, dark brown vertical boards, used RAW - even tone, no stain camouflage like the deck scan) -> T_PorchWood on
materials `wood` + `wood_sun` + `wood_porch` (porch posts/beams/rails/balusters, pergola posts/beams/slats/wall/
bench/table, gate, plum stumps, dummy arms, bag frame, climbing frame), tiling 200 cm; score 63.10 -> 63.11
(new best); area_refcam pins Porch_Post_1/Pergola_Post_1/Pergola_Slat_1/PlumPost_1/Gate/WingChunDummy_Arm_1
textured==1; Pergola_Wall went flat grey slab -> vertical boards (closer to the ref's timber pergola). DONE R30 -
tree/bush meshes for the sphere crowns: CC0 Quaternius "Ultimate Stylized Nature Pack" (SM_NormalTree_1/2/3 +
SM_Bush under Content/ThirdParty/QuaterniusStylizedNature, imported headless by Content/Data/import_nature_pack.py
to /Game/Meshes/Nature); mat carrying an asset path = StaticMesh override (FFSAreaObject::Mesh, shape mesh is
fallback); orchard rows cycle the 3 tree variants, willows use SM_NormalTree_2, bushes/lobes use SM_Bush with the
existing tints; score 63.11 -> 63.17 (new best); new unit test FS.Area.MeshObject. DONE R31 - hazy sky / hills
band: fog density 0.008 -> 0.012 with a pale-warm inscatter [0.87,0.85,0.78] fades the horizon band into the
ref's morning haze, and foliage_dark's B~G teal became olive [0.3,0.38,0.18] like the ref tree line; score
63.17 -> 63.21 (best 63.23 in the A/B run); the critic's 15 deg warm backlight was A/B'd and REVERTED (-1.75,
long shadows stripe the yard dark even with lux compensation - the R1/R3 sun-elevation lesson holds);
area_refcam gained Hill_4/Hill_6 onscreen pins + Hill_3 height + a final overview shot (new review angle).
DONE R32 - stone ring edge (the last untextured yard material; S8 apply list now complete: deck, fence/porch
wood, grass ground, ring, gravel, chimney): CC0 Poly Haven clean_pebbles (2 m scan) -> T_RingPebbles on
`stone_ring` (RingStone_1-56), tiling 200 cm; score flat 63.23 (== best; the grain is sub-refcam-pixel on 30 cm
stones - 60 cm tiling A/B'd and identical - it reads at ground level only, R27 lesson); area_refcam pins
RingStone_1/RingStone_28 textured==1. NEXT = rock meshes for the ring edge (geometry carries the band, not the
texture), then the sky/hill silhouette (ref sky is whiter than the engine's); then S9 fighters. Original text: DOWNLOAD real CC0 textures (Poly Haven api.polyhaven.com/files/<id> 1k png diffuse;
ambientCG 1K-JPG) -> Content/Textures/T_<Name>.png 1024 8-bit RGB (the loader rejects 16-bit), log in
docs/ASSETS.md; A/B each vs the procedural one. Then (5) apply to deck, fence/porch wood, grass ground, stone
ring edge, gravel drive, chimney (T_Stone - ref chimney is fieldstone, ours flat grey). Seen in R24: ref cabin
walls are warm brown VERTICAL board-and-batten, ours cool-grey horizontal planks; the triplanar is world-axis
so rows on 34 deg-yawed faces do not follow the eave (needs a per-material rotation or local-space UVs later).
Also free: tree / bush / rock meshes (replace the sphere trees) and a skybox or HDRI for the hazy morning sky.

## SPRINT (take the first line that is not DONE; one per round; rewrite a line when you split it)
- [ ] S1 Training Yard blockout matches the refcam composition: `area_refcam` scenario + `refcam` camera (elevated
      three-quarter, ~10 m up, ~27 deg down) and every big mass of docs/DESIGN.md in the right part of the frame (cabin
      left-centre, deck right of it, sand ring lower right, pergola + climbing frame right, plum posts + fences + gate
      foreground, gravel drive lower left). Proof: VISUAL SCORE rising, worst_regions shrinking.
      (R1: 28.25 -> 55.46 by fixing sun/exposure; next worst: upper-right garden shade, top-left trees vs sky,
      grass too yellow, cabin walls too dark.)
      (R2 DONE part: scenario key `screen.<Name>.<u|v|depth|onscreen>` + area_refcam now checks 7 masses land in
      their reference boxes: cabin, deck, heavy bag, sand ring, pergola, gate, path stone. REMAINING: the garden
      rows read too big / too close (they fill the centre-right band; in the reference they sit further back and
      smaller) -> add a screen check for Garden_Bed_1/2 against the reference garden band, then move/shrink them in
      training_yard.py; background tree crowns too big/dark vs sky in top-left.)
      (R3: palette+lighting pass per the critic - grey-brown cabin, pale fieldstone chimney, darker shingles,
      olive-green grass, 25 deg warm sun, sky fill + haze; score 55.5 -> 59.4, all worst cells now
      "colour close; shapes/layout differ". REMAINING is layout: garden band still too big/close, background
      crowns too round/blobby vs the reference's soft tree line, deck still reads like a slab, walk_yard camera
      faces the empty plane - FIXED in R4 (bugs round): the scenario data was the bug, not the camera; it now
      starts Manny inside the gate at player_start, walks the yard axis (yaw 34), and a screen.HeavyBag.onscreen
      check proves the chase shot faces the yard. See Round 4 in progress.md.)
      (R6 DONE part: garden band - two small plots (900/1100 cm, thin 45 cm rows on 100 cm spacing, soil bed a
      hand-width around them) back-projected onto the reference garden band + screen.Garden_Bed_1/2 u/v checks
      in area_refcam; score 59.47 -> 59.96, upper-right off the worst list. REMAINING: background tree crowns
      are round blobs and the hills grey spheres vs the reference's soft hazy tree line and layered hills
      (worst upper-left 0.40, upper-centre-left 0.36) -> flatten crowns, strengthen the distance haze (S5).)
      (R7 DONE part: palette-from-measurement pass - gravel darkened, porch/deck/canopy/hills lifted per
      patch-sampled render-vs-ref RGB, porch posts 24 cm in new wood_porch, willows 720 cm, ring stones
      close-set; +8 porch/willow screen checks in area_refcam; score 59.97 -> 61.47 (best run 61.56), every
      worst cell now "colour close; shapes/layout differ" with deltaE <= 7.7. REMAINING: primitive silhouettes -
      smooth sphere canopies/hills and slab-like deck/pergola need texture or shape work (S3/S5), and the
      engine's per-run non-determinism (top-10 #1) still adds score noise.)
      (R8 DONE part: top-10 #1 determinism. The engine spawned the pawn at two spots across runs (world
      origin at the deck corner in 2 of 3 R5 runs, player_start in 1), making refcam diffs noise. Fixed in
      two layers: AFSGameMode::ChoosePlayerStart returns the builder's PlayerStart, and the scenario
      subsystem snaps the possessed pawn to the area's player_start (pos + capsule half height, area yaw,
      velocity zeroed) once at possession - shared transform FFSAreaDef::GetPlayerSpawnTransform keeps
      marker and snap identical. area_refcam gained player.loc.x/y measures + 4 checks; FS.Player.
      DeterministicSpawn unit test; two fresh-process refcam runs now pixel-identical (max diff 2/255 vs
      11-31% of frame before) and all 52 measures equal; score 61.47 unchanged. REMAINING: S1 layout -
      deck plank lines, pergola open structure, fence thickness - now measurable since runs are identical.)
      (R9 DONE part: worst-region area pass - patch-sampled palette fixes (wood/wood_deck/fieldstone lifted
      toward the ref's warm weathered tones, hills/foliage_far toward the pale haze), slim chimney, chunkier
      striking posts / plum stumps / split-rail fences (top-10 #7), Dummy_Ring out of the sand ring
      (top-10 #8, offscreen check), clustered right-edge shrubs; score 61.47 -> 61.95 (full suite
      loop/runs/20261212-204219). A/B: tree-crown clustering and a warmer stone_light both cost ~0.2 global
      -> reverted with comments. REMAINING: pergola slat shadow bands still stripe the sand ring (worst cell
      bottom-centre-right 0.48), deck plank lines and crown/hill texture (S3/S5).)
      (R10 DONE part: residual run-to-run player.height noise in smoke (157.4/161.2/163.2 vs 175.6 idle)
      traced to the 40 sand-ring pebbles - the only decorative trim in the yard with collide=true. The
      walking player was shoved up 4.7 cm on them (loc.z 92.1 -> 96.9, height -> 157.4 at the contact
      frame), so any walk-path measurement landing on the stone line was corrupted. RingStone now
      collide=False (like SandRing/PathStone); new walk_ring scenario walks the stone line and pins
      height >= 160 + z <= 94 (red-validated: 157.36/96.86 pre-fix, deterministic; green post-fix).
      Rendering untouched: reprojection mean 4.3 px unchanged, refcam pixels unaffected.)
      (R12 DONE part: top-10 #1 - the hard shadow bands striping the sand ring. Attribution corrected:
       back-projection of the band pixels proves the casters are the three StrikePosts, not the pergola
       slats (slat shadows land ~300 cm past the ring). Data-side levers exhausted first: post pos/height
       are pinned by reprojection picks + scenario checks, sky fill 2.0 -> 3.0 A/B cost 1.7 (61.95 ->
       60.26, reverted, comment left in ENV), and a yaw sweep showed every ring-clearing sun yaw is >= 63
       deg away (a global lighting flip). Landed per-material shadow control instead: FFSAreaMaterial
       gained cast_shadow (default true, every existing area unchanged), parsed in FSAreaBuilder and
       applied via SetCastShadow at the ISM / static-mesh / procedural spawn sites; new wood_post /
       rope_post materials mirror wood_sun / rope albedo+roughness with cast_shadow:false and the posts
       use them. Refcam crop: the three hard bands are GONE - the ring is clean uniform sand with one
       soft diagonal shadow, matching the reference's clean ring. Score 61.95 -> 61.89 (floor 60.95 met),
       worst cell 0.4832 -> 0.47, full suite 6/6 + UNIT 9/9 (loop/runs/20261212-213216). REMAINING:
       deck plank lines, pergola open structure (top-10 #4/#8), crown/hill/orchard texture (S3/S5).)
      (R13 DONE part: worst cell bottom-centre-right foreground. The ref shows open mown grass with ONE dark
       leafy clump on the front fence line; our render had three big bright smooth ellipsoids on the near
       side. Replaced the three stray bush entries with two ~1 m "bush" spheres (new material 0.13,0.18,0.03
       dark yellow-green - "foliage" renders too bright, "foliage_dark" B~G so it renders teal) sitting on
       the fence line; stray at (740,745) deleted. Also new fence_wood material (0.44,0.32,0.2) on every
       fence line posts+rails (the desaturated shared "wood" rendered cool grey vs the ref warm weathered
       brown; cabin/porch keep "wood" untouched). A/B: 3-lobe ragged clump cost 0.09 (62.05 -> 61.96) and
       was reverted to the 2-sphere clump; final 61.89 -> 62.04 = NEW BEST (was 61.95), worst cell
       0.47 -> 0.46, bottom-centre-left 0.36 -> 0.35. Proof: 7 new area_refcam checks pin the clump
       (Bush_17/18 screen u/v + onscreen + height 90-115); full suite 6/6 + BUILD OK + UNIT 9/9
       (loop/runs/20261212-214541). Reprojection mean 4.3 px unchanged.)
       (R14 DONE part: top-10 #4 deck. Patch-sampled: the lit deck top rendered cool (133,143,145) vs ref
        (137,135,132) - hue, not brightness - and the top was a smooth slab. wood_deck albedo divided by the
        measured per-channel ratio -> (0.62,0.48,0.37) (lit top now (135,136,134)); new deck_seam material
        (0.3,0.23,0.16) and six Deck_Plank_i strips (494 x 4 x 1.5 cm, proud 0.75 cm, collide=False) along the
        deck's long axis (local x, parallel to the Front->R edge) = the ref's plank seams; the steps keep their
        picks and now read in the warm wood. A/B: albedo only 62.09; + strong 5 cm near-black seams 62.04
        (reverted); + soft 4 cm warm seams 62.12 = NEW BEST. 12 new area_refcam checks pin Deck_Steps_1/2 u/v
        + Deck_Plank_3 onscreen/u, measured within 1e-3 of the generator projection. Reprojection mean 4.3 px
        unchanged; full suite 6/6 + BUILD OK + UNIT 9/9 (loop/runs/20261212-215500). REMAINING: shaded deck
        faces/steps still cool (sky-fill cast, a lighting call per R12), porch read (#5), pergola open
        structure (#8), gravel edging (#9), crown/hill/orchard texture (S3/S5).)
        (R36 DONE part: pergola open structure (S1's last geometry item + top-10 #6). Ref crop shows: roof =
        dense slat mat with thin gaps (ours: 9 sparse slats, grass showed through), back wall ~half the post
        height with open space above (ours: 140 cm slab), seating = plank bench/stool on legs (ours: two solid
        crates) -> 17 slats at 22 cm width on the same pitch (near-solid mat), wall 108 cm, bench + stool = 8 cm
        seat slabs on legs. Second lever: the dense roof shaded its own bay cool/dark while the ref wall face
        and bench read sunlit, and the slat stripes were the overview zebra band (#6) - new wood_nocast material
        (wood albedo + T_PorchWood, cast_shadow:false per R12) on the slats kills both. A/B: geometry alone
        63.48 -> 63.34 (-0.14, denser roof = darker pixels; kept - explicit sprint item, build floor is 3.0);
        + nocast 63.34 flat, pergola interior now sunlit and overview shadow is one soft patch. 4 new
        area_refcam pins (Pergola_Wall.height <= 115, Pergola_Bench.height <= 50, Pergola_Slat_17 +
        Pergola_Stool onscreen); reprojection mean 4.3 px unchanged; full suite loop/runs/20261213-022642 +
        final -All below. REMAINING: shaded deck faces/steps + cabin walls cool (top-10 #3/#4), gravel edging,
        crown/hill/orchard texture (S3/S5).)
- [ ] S2 Proportions pass: `proportions` scenario measures player.height (~180) and named props against
      `loop/reference/training_yard.spec.json` (door ~200, porch rail ~95, fence 110-120, bag bottom ~90, deck ~40,
      plum posts 50-100, striking posts 120-180, ring 600-700 across). All within tolerance.
- [ ] S3 Materials / palette: grass, weathered grey-brown wood, brown shingles, fieldstone, pale sand, gravel; colours
      sampled from the reference regions (compare.png colour hints), linear RGB in the area JSON.
- [ ] S4 Lighting / fog mood: warm low sun from back-left, soft long shadows, light height fog / haze, pale hazy sky,
      fixed exposure. Proof: palette + lighting regions of compare.png, critic lighting score.
- [ ] S5 Background: vegetable-garden rows, orchard in rows, weeping willows, pasture fence lines, rolling hills, misty
      tree line (cheap shapes far away; instanced).
- [ ] S6 Functional training props as hit targets: heavy bag, wing-chun dummy, striking posts register hits through GAS
      (gameplay effect / tag), sand ring = sparring circle, plum posts = footwork course. Scenario per prop.
      DONE (R49): heavy bag / 3 striking posts / wing-chun dummy are GAS props (area JSON "gas_target" ->
      AFSPropTarget hit proxy; damage, hits_taken, wobble, health regen; gas_props scenario PASS). Remaining:
      sand ring sparring circle + plum-post footwork course.
- [ ] S7 Talent trees per WS-D in docs/PLAN.md: `Content/Data/Talents/{physical,chi,general}.json` +
      `UFSTalentComponent` (points per level, tier gate 3x(tier-1) points in the same tree, nodes grant GAS abilities /
      attribute mods, respec) + `FS.Talents.*` automation tests.

## Backlog / found problems
(round 11 review rewrote them as the Top-10 above; future review rounds replace that section)
(R22 bugs round: camera-ownership leak fixed via ReleaseCameraOwnership + FS.Scenario.CameraOwnership;
rendering unchanged, VISUAL 62.93 == best. R23 review: no code changes; top-10 rewritten above; the
plateau is confirmed at 62.93 - S8 steps 3-4 (builder texture consumption + per-material A/B) is the
next lever and nothing in the current data can move the worst cells further.)
