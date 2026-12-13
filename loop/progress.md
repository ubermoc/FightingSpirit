# Progress (one entry per round, newest last; the runner keeps the last 40, older ones move to loop/archive/)
Each entry starts with `## Round <n> (<job>)`: what was done, what the screenshots / compare.png showed, the visual
score before/after if any, what is next.

## Round 29 (review label -> textures per owner note 2026-12-13, which overrides round rotation)
- Job label was "review", but the owner note says TEXTURES ARE THE JOB NOW and overrides the round rotation
  regardless of label (same as R28), and the suite was 6/6 with a clean console (no known_red, no ENGINE errors).
  Continued S8 step (5): downloaded Poly Haven weathered_planks (Dario Barresi / Dimitrios Savva, 2 m) ->
  T_PorchWood (1024 8-bit RGB, used RAW - unlike the deck's weathered_brown_planks this scan is an even dark-brown
  tone, no grey/brown stain camouflage, so no grey high-pass needed); applied to materials wood + wood_sun +
  wood_porch (porch posts/beams/rails/balusters, pergola posts/beams/slats/wall/bench/table, gate, plum stumps,
  dummy arms, bag frame, climbing frame), tiling 200 cm; logged in docs/ASSETS.md. Poly Haven has no wood_porch /
  wood_sun ids (checked api.polyhaven.com/assets?t=textures first, per the R28 lesson).
- Proof: area_refcam extended with 6 pins (Porch_Post_1, Pergola_Post_1, Pergola_Slat_1, PlumPost_1, Gate,
  WingChunDummy_Arm_1 textured == 1; the first run failed only on a wrong pin name - the stumps are named
  PlumPost_1..12, PlumPost_Front0 is just the reprojection anchor key). tools\build.ps1 BUILD OK + UNIT 13/13
  (TilingPngs auto-picked T_PorchWood: 8-bit, 1024^2, seam + non-flat all pass); tools\test.ps1 -All 6/6 PASS
  (loop/runs/20261213-004318), VISUAL 63.10 -> 63.11 (new best); proportions unchanged (door 203, rail 125,
  fence post 115, bag bottom 90, Manny 175.5); reprojection mean 4.3 px unchanged.
- Looked: compare.png + R28-vs-R29 crops - Pergola_Wall went from a flat grey slab to vertical weathered boards
  (the ref's pergola is timber), bench/table picked up grain; smoke.png shows grain on the pergola posts/beams
  and the striking posts at ground level; walk_ring.png shows grain on the near post; the walk_yard/proportions
  gate boards read weathered. gas_basics cabin in the distance unchanged; no error lines in console.txt (only the
  usual profiler-DLL noise). Worst cells unchanged (bottom-centre-right 0.40, upper-left 0.39, bottom-centre-left
  0.35, upper-centre-right 0.34) - the +0.01 is small because the timber members are 1-4 px at refcam; the
  visible win is the pergola wall/bench and the ground-level grain.
- No FSTuning.h change -> no build-log entry. Next: free tree meshes (Poly Haven / Quaternius) for the sphere
  crowns (S8 "also free"), then the hazy sky / hills band.

## Round 30 (build): sphere crowns -> real tree/bush meshes (owner 2026-12-13: TEXTURES ARE THE JOB NOW)
- Job: S8 step (5) remainder - free tree meshes for the sphere crowns. Downloaded CC0 Quaternius "Ultimate
  Stylized Nature Pack" (Google Drive, folder ids in loop notes; first download was the WRONG pack - "Ultimate
  Nature Pack" - discarded): NormalTree_1/2/3.fbx + Bush.fbx + Bush_Large.fbx kept under
  Content/ThirdParty/QuaterniusStylizedNature/ (pack textures stay there too, unused - flat calibrated tints
  match the area palette better than the leaf PNGs), logged in docs/ASSETS.md.
- Import: new headless editor-Python importer Content/Data/import_nature_pack.py (AssetImportTask, replace_existing,
  FBXNIM_IMPORT_NORMALS, no collisions) -> /Game/Meshes/Nature/SM_NormalTree_1/2/3, SM_Bush, SM_Bush_Large.
  Measured bounds (extent x2): trees 405x274x687 / 455x279x656 / 504x288x528 cm, Bush 109x105x69, origins near ground.
- Integration: gen_area.py's frozen OBJ_KEYS whitelist only lets values ride in `mat`, so an asset-path mat
  ("/Game/...") is the mesh override - FSAreaBuilder parses it into FFSAreaObject::Mesh (shape mesh kept as
  fallback with a warning) and SpawnObject scales the mesh bounds onto Obj.Size exactly like a shape. training_yard.py
  now routes orchard rows (3 tree variants cycled), big foreground trees (cycled), willows (SM_NormalTree_2) and
  fence-line bushes + satellite lobes (SM_Bush) through mesh_mat() materials keyed by the asset path.
- Bugs found on the way: (1) trees rendered near-black - NormalTree has TWO material slots (bark + leaves) and
  SetMaterial(0, ..) left the leaves on WorldGridMaterial; fix = tint EVERY slot (Mesh->GetNumSections(0) loop).
  (2) FBXNIM_COMPUTE_NORMALS was also suspect but the pack's own normals (FBXNIM_IMPORT_NORMALS) are now used.
  (3) FString::ReplaceCharInline takes TEXT('/'), not TEXT("/") - two C2664 compile errors.
- Proof: new unit test FS.Area.MeshObject (parse sets Mesh from path mat, missing asset falls back to shape at
  spawn, mesh scales to size within 2 cm bounds tolerance; asset-load check per lesson) -> UNIT 14/14.
  tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-011312), VISUAL 63.11 -> 63.17 (new best, +0.06);
  area_refcam pins all pass (Willow_1 u 0.589 v 0.249, Bush_17 u 0.454 v 0.845 height 103.2); reprojection mean
  4.3 px unchanged; known_red empty. Screenshots: compare.png - orchard reads as a tree line with trunks +
  irregular canopies instead of green eggs, worst cells upper-left 0.47 / bottom-centre-right 0.40 (was 0.40/0.39);
  walk_chase.png - orchard rows are proper stylized trees with ground shadows; smoke/proportions - bushes are
  leafy card clusters (brighter than the old spheres in direct sun, still reads fine at distance); gas_basics -
  cabin-adjacent trees look like trees, no black artifacts anywhere.
- No FSTuning.h change -> no build-log entry. Nothing committed. Next: hazy sky / hills band, then rock meshes
  for the ring edge (S8 "also free" remainder).

## Round 31 (area): hazy sky / hills band - fog + olive tree line
- Job: fix_plan NEXT (critic fix #3, sun/fog/haze), area label - edit only training_yard.py, A/B each sub-change
  against area_refcam. Baseline 63.17; A/Bs kept: fog density 0.008 -> 0.012 with pale-warm inscatter
  [0.87,0.85,0.78] (+0.05, run 20261213-011908) and foliage_dark B~G teal [0.24,0.32,0.26] -> olive
  [0.3,0.38,0.18] (+0.01, the horizon band now reads olive like the ref tree line, run 20261213-012111,
  best 63.23).
- A/Bs reverted: fog density 0.03 washed the render out (59.5); darker fog colour [0.8,0.79,0.72] cost -0.2
  (63.02); field_far darkened -0.02 (63.21, flat - the remaining upper-left delta is shape/layout, albedo spent
  per R11); the critic's 15 deg warm sun pitch -25 -> -15 with lux-compensated intensity 23 cost -1.75 (61.47 -
  long shadows stripe the yard dark; the R1/R3 sun-elevation lesson re-confirmed).
- Scenario extension (contract 3b): area_refcam.json gained Hill_4/Hill_6 onscreen pins + Hill_3 height >= 60
  (locks the haze band against regression) and a final overview camera shot (new review angle).
- Proof: tools\build.ps1 BUILD OK / UNIT 14/14; tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-012325),
  VISUAL 63.17 -> 63.21 (best 63.23 in the A/B run, ratchet floor 62.17 safe); reprojection mean 4.3 px
  unchanged; known_red empty. Screenshots: compare.png - the dark teal horizon slab is gone, the band fades as
  soft olive haze into the pale sky; refcam.png same view clean, no artifacts; overview.png - yard layout intact
  from the new second angle (cabin, pergola, orchard tree line all read correctly).
- No FSTuning.h change -> no build-log entry. Nothing committed. Next: rock meshes for the ring edge, then the
  sky/hill silhouette (ref sky is whiter than the engine's).

## Round 32 (build): stone ring edge texture - the S8 apply list is complete
- Job: build; first not-DONE sprint item under the owner's texture override = S8 step (5)/(3) stone ring edge
  (deck/fence/porch/grass/gravel/chimney were done R25-R29; stone_ring was the last untextured yard material).
- Did: downloaded CC0 Poly Haven clean_pebbles (Charlotte Baglioni, 2 m scan; 1k diffuse JPG -> 1024 8-bit RGB
  PNG, logged in docs/ASSETS.md), pre-checked the TilingPngs seam formula in Python (col 6.2 / row 6.1 vs tol
  28.3), applied T_RingPebbles tiling 200 cm to stone_ring in training_yard.py, regenerated the JSON.
  A/B: tiling 60 cm gave a pixel-identical ring crop at refcam - the grain is sub-pixel on 30 cm stones (R27
  lesson) - so kept the scan-size 200 cm convention. area_refcam extended (contract 3b): RingStone_1 and
  RingStone_28 textured==1 pins.
- Proof: tools\build.ps1 BUILD OK / UNIT 14/14 at start; tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-013027),
  VISUAL 63.21 -> 63.23 (== the R31 A/B best; ratchet floor 62.23 safe); proportions keep passing (door 203,
  fence post 115, bag bottom 90); reprojection mean 4.3 px unchanged; known_red empty.
- Screenshots: compare.png - unchanged from R31 (worst cells upper-left 0.48 / upper-centre-right 0.40 /
  bottom-centre-right 0.39 are roof-brightness and layout, not the ring); refcam ring crop looks the same as
  before at this distance; walk_ring.png and smoke.png (ground level) - the ring stones now show pebble grain
  and warm mottling instead of flat blue-grey eggs, closer to the ref band; overview.png / gas_basics.png /
  proportions.png - no artifacts anywhere, yard intact. Score did not move: kept per the owner-note rule
  (texture program completeness + ground-level fidelity), not because the picture got measurably closer.
- No FSTuning.h change -> no build-log entry. Nothing committed. Next: rock meshes for the ring edge (geometry
  carries the band), then the sky/hill silhouette, then S9 fighters.

## Round 33 (area): left crop-row band - the missing mid-ground of the worst cell (upper-left)
- Job: area; worst cell upper-left (0.48, "render too bright" / layout). Owner texture override was
  already complete (R32), so normal area rotation: edited only Content/Data/Areas/training_yard.py.
- Reference vs render (zoomed 2x crops of the upper-left cell): the ref carries a THIRD crop-row band
  far left (full-res x ~170-560, y ~165-235) of green rows on pale soil behind the left fence; the
  render's left mid-ground was flat empty pasture. Added Garden_Bed_3 ((255,197), 6 rows x 2600 cm).
- A/Bs: (a) dense foliage_dark ridge band (45 px pitch, u 0..700) - visually closed the ridge gaps but
  cost 0.2 (63.03; top cells 0.26->0.29: the band occludes the ref's pale hazy hills more than it
  darkens the ridge) -> REVERTED. (b) the crop band alone: centred (330,200) 5x2000 was score-neutral
  (63.22, cell 0.48->0.47); widened + shifted left to (255,197) 6x2600 to span the ref band ->
  63.41 NEW BEST (rerun -All 63.40, run-to-run noise ~+-0.06).
- Scenario extension (contract 3b): area_refcam gained Garden_Bed_3 u/v pins (locks the band on screen,
  left third, above the cabin ridge). Lesson kept: new garden plots must be appended LAST - inserting at
  index 0 renamed Garden_Bed_1/2 and broke their pins (caught on the first run).
- Proof: build OK / UNIT 14/14 at start; tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-013956);
  VISUAL 63.23 -> 63.40 (ratchet floor 62.40 safe); proportions keep passing (door 203, post 115,
  bag bottom 90); reprojection mean 4.3 px unchanged; known_red empty. Screenshots: compare.png - the
  left mid-ground now shows the striped crop band like the ref, upper-left cell 0.48->0.46, deltaE
  8.44->7.77, edges 0.548->0.553; overview/proportions/smoke - yard intact, no artifacts, new band
  reads as a crop plot from above.
- No FSTuning.h change -> no build-log entry. Nothing committed. Next: rock meshes for the ring edge,
  then the sky/hill silhouette (ref sky whiter), then S9 fighters.

## Round 34 (bugs): parser hardening - required fields can no longer be silently missing
- Job: bugs. Starting state clean (BUILD OK, UNIT 14/14, 6/6 PASS, console clean, known_red empty, no
  broken screenshot behaviour found), so ran a very-thorough scan of all C++ + scenario JSONs + area data;
  it ranked candidates and resolved every false positive (dash cost >=, prism winding, exposure sign,
  combo window, timeout path, ProjectToScreen, all object/screen keys - all verified intended).
- The one genuine bug: ReadVec (FSAreaBuilder.cpp) only errored on a WRONG-LENGTH array, never on an
  ABSENT field, and the four required call sites (player_start.pos, cameras.*.pos, objects[].pos/size,
  spawns[].pos) ignored its return - a typo'd area JSON would build spawns/objects/cameras at the world
  origin (0,0,0) silently instead of failing parse. The explicit HasField check for "size" proved intent.
  No shipped JSON affected (all carry pos), so no scenario could show it - the unit test is the proof.
- Fix: ReadVec takes bRequired (default true) and sets "<ctx> missing <field>" on absence; the four
  required call sites return false on failure; rot stays optional (zero-rotation default). Second, found
  by the new test failing: Parse never reset OutError, so a reused error string tripped the
  camera/object/spawn "!OutError.IsEmpty()" guards - Parse now resets it at entry.
- Test: FS.Area.ParseJson extended - object missing pos/size, player_start/camera/spawn missing pos all
  rejected; missing rot accepted with zero defaults. First run 13/14 exposed the stale-OutError bug
  (fix above), then 14/14.
- Proof: tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-020627), console.txt clean, VISUAL 63.48
  (best, ratchet floor safe), proportions pins unchanged (door 203, post 115, bag 90/110, ring 650).
- No FSTuning.h change -> no build-log entry. known_red stays empty. Nothing committed. Next: rock meshes
  for the ring edge, then the sky/hill silhouette, then S9 fighters.

## Round 35 (review): no game code changed; top-10 rewritten, lessons compacted, needs-owner status.
- Job: review. Starting state: BUILD OK / UNIT 15/15. tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-020942),
  VISUAL 63.48 (== best; ratchet floor safe), console clean, known_red empty. All 8 screenshots opened.
- Screenshots seen: compare.png worst cells upper-left 0.46 / upper-centre-right 0.40 / bottom-centre-right 0.39 /
  bottom-centre-left 0.36, all "colour close; shapes/layout differ" - palette+texture spent, delta is silhouette/
  geometry. overview/refcam: yard reads correctly from above (cabin, deck, ring, pergola, fences, crop band) but the
  hill band is one hard dark strip under a white sky band, the right-edge bushes are bright, the deck/walls read cool
  grey vs the ref's warm brown, and the pergola casts a hard zebra shadow band on the lawn. smoke/walk_ring/
  proportions at ground level: SM_Bush renders as neon yellow-green shard piles, the "flowers" mounds show big pink
  caps, and the ground-disc rim is a visible straight horizon line. walk_chase: orchard rows bright lollipops, garden
  rows high-contrast green slabs. gas_basics: GAS plumbing fine, two mannequins on the plain.
- Wrote: fix_plan top-10 rewritten (R35 basis, 10 items each with a test idea: horizon/hills, shard bushes, deck,
  cabin walls, ring rocks, pergola shadow stripes, orchard, garden rows, flower caps, S6/S7 gameplay gap);
  lessons.md compacted 145 -> 147 lines (merged 3 duplicate/overlapping texture-API + gen_area bullets, added 2 new);
  needs-owner.md: status line (refcam pitch + wing-chun restyle still open; sign-off is the next owner/runner step;
  the 01:15 merge-conflict note is stale - merge done) + MetaHuman import reminder.
- Proof: no code/data change, so no scenario added; tools\test.ps1 -All re-run at the end of the round stayed 6/6.
  No FSTuning.h change -> no build-log entry. Nothing committed. Next: top-10 #1 (hills/haze/horizon) as an area
  round, or S9 fighter import per the sprint order.

## Round 36 (build): S1 remainder - pergola open structure (slat mat, half wall, plank bench/stool) + nocast slats.
- Job: build, first non-DONE SPRINT line = S1. Its remaining geometry item (R8/R12 REMAINING: 'pergola open structure',
  also top-10 #6 zebra band). Patch-sampled ref vs render first: perg slats/wall/post patches showed the interior in
  self-cast shadow (ren wall (54,57,54) vs ref (106,78,48)), and crops of both pergolas showed the real shape gap:
  ref = dense slat roof + ~half-height back wall + plank bench/stool on legs; ours = 9 sparse slats (grass through the
  gaps), a 140 cm wall slab, two solid crates -> read as a closed shed.
- Change (training_yard.py + regenerated JSON): 17 slats at 22 cm on the old pitch (near-solid mat), Pergola_Wall
  140 -> 108 cm, Pergola_Bench/Table crates -> 8 cm seat slabs + legs (Bench_Leg_1/2, Stool + legs); new wood_nocast
  material (wood albedo, T_PorchWood, cast_shadow:false - R12 lever) on the slats so the roof stops shading its own
  bay (ref wall/bench read sunlit) - one lever for both the cool interior and the overview zebra band.
- Screenshots seen: refcam pergola crop - roof now reads as a solid slat mat, open sides, bench/stool on legs, wall
  sunlit; compare.png - whole-yard composition unchanged, worst cells same four ('colour close; shapes/layout
  differ'); overview.png - the striped slat-shadow band on the lawn is gone, one soft shadow patch remains.
- A/B: baseline 63.48; geometry alone 63.34 (-0.14, denser roof = darker pixels; kept - explicit sprint item, build
  floor 3.0); + nocast 63.34 flat (022642 == 022846, deterministic). Slats' tone matches ref after the change
  (patch ratio ~1.0/0.93/0.93).
- Proof: area_refcam +4 pins (Pergola_Wall.height <= 115, Pergola_Bench.height <= 50 -> measured 8,
  Pergola_Slat_17/Pergola_Stool onscreen == 1); tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-022846),
  VISUAL 63.34, BUILD OK + UNIT 15/15 (build-20261213-022955); reprojection mean 4.3 px unchanged; no C++ change ->
  no unit test needed; no FSTuning.h change -> no build-log entry. known_red empty. Nothing committed.
  Next: S1 remainder = shaded deck faces/steps + cabin walls cool (top-10 #3/#4), then gravel edging.

## Round 37 (area): top-10 #1 first move - pale-warm far mats + continuous tree-line band (crowns x1.35).
- Job: area round, training_yard.py only. Baseline: BUILD OK + UNIT 15/15 (build-20261213-023307);
  area_refcam + proportions PASS, VISUAL 63.34 (20261213-023446), worst upper-left 0.46 / ucr 0.40 /
  bcr 0.39 / bcl 0.36, all 'colour close; shapes/layout differ'.
- Seen: compare.png + full-res upper-left crop - ref shows a CONTINUOUS dark tree-line band with the
  faint pale hill above it; ours showed gappy lollipops over a saturated blue-grey slab. Patch-sampled
  lawn boxes first: ref/ren means already match (e.g. lawn_front (129,121,63) vs (133,123,72)) -> the
  critic's grass items are not the scoring lever; delta is silhouette.
- A/B history (all vs 63.34 baseline): (1) gap-filling added crown band -> 63.11, REVERTED (R33 lesson
  re-confirmed: a new mid-ground band occludes the hills); (2) garden plot lengthening + row widening +
  willow 720->1250 cm -> 62.09, REVERTED; (3) foliage_far/hills pulled to warm fog tone alone -> 63.29
  (flat-within-noise, kept in combo); (4) + widening EXISTING foliage_dark crowns x1.35 (no new objects)
  -> 63.42 KEPT; (5) flower-cap shrink (top-10 #9) -> 63.39, REVERTED (neutral/negative).
- Result: 63.34 -> 63.42 (+0.08, two deterministic runs 024534/024711 identical); best stays 63.48,
  floor 62.48 safe. Worst cells unchanged - the band now reads continuous in crops, but the remaining
  horizon delta is SSIM-scale; next round needs taller/layered hill SHAPE work, not colour.
- Proof: area_refcam + proportions PASS (20261213-024711); gen_area reprojection mean 4.3 px unchanged;
  only training_yard.py + regenerated .json modified; no pins added/changed; no FSTuning.h change ->
  no build-log entry. Nothing committed.

## Round 38 (build): S9 step (1) - Tom Hollow imported + swappable test fighter (spawn mesh field).
- Job: build round, first non-DONE SPRINT line = S9 step (1) (owner-notes 2026-12-13). Baseline: BUILD OK +
  UNIT 15/15 (build-20261213-025623).
- Change: (a) Content/Data/import_tomhollow.py imports Content/ThirdParty/TomHollow/TomHollow.glb headless
  via UE Interchange (AssetImportTask, no FBX options) -> /Game/Characters/TomHollow/TomHollow/ (mesh +
  skeleton + physics asset + 11 anim sequences + palette material/textures); editor-python bounds 181 cm.
  (b) Source: FFSAreaSpawn::Mesh - optional spawn mesh skeletal-mesh override; empty keeps Manny default,
  a bad path logs a warning and keeps it. (c) hand-written area test_fighters.json (gen_area.py whitelists
  spawn keys and drops mesh) + scenario fighter_tom.json; PLAN.md 3a documents the field; ASSETS.md row
  updated; new unit test FS.Area.SpawnMesh (parse + builder swap + default kept + bone count).
- Screenshot seen (fighter_tom/fighters.png): Tom Hollow front-centre in A-pose - textured skin, black
  shorts, brown hair, bare feet on the grass with a long sun shadow; Manny (grey UE mannequin) visible at
  right-rear after the first shot had him fully occluded behind Tom (spawn offset y=300). Both stand
  ~1.75-1.88 m tall relative to each other; Manny stays the default fighter.
- Proof: tools\test.ps1 -All 7/7 PASS (20261213-030554): Tom height 187.8 in [170,190], Manny/player 175.4
  default; VISUAL 63.42 unchanged (no scored-area edit), worst cells same four. BUILD OK + UNIT 16/16
  (build-20261213-030513). No FSTuning.h change -> no build-log entry. known_red empty. Nothing committed.
  Caveat for S9 (2): the GLB rig's bones are NOT plain UE5 Mannequin names (head.x/spine_03.x suffixes,
  no pelvis node) - Manny's ABP poses him acceptably at rest but retargeting anims needs the FBX variant
  or the IK Retargeter step. Next: S9 (2) brawler clips.

## Round 39 (area): S9 step (2a) - Brawler pack imported headless: Armature mesh + 24 clips on one skeleton.
- Job label was 'area' but owner-notes (2026-12-13) override: NEXT JOB = FIGHTERS (S9); R38 did step (1)
  (Tom Hollow), so this round did step (2)'s first testable part - the FBX import. Baseline: BUILD OK +
  UNIT 16/16 (build-20261213-031105).
- Change: (a) FBXs copied to Content/ThirdParty/BrawlerAnimations/ (Armature.fbx + 24 clips);
  (b) Content/Data/import_brawler.py (headless editor-python, idempotent, result file in %TEMP%) imports
  Armature -> /Game/Characters/Brawler/SK_Brawler + SK_Brawler_Skeleton (176 cm, Unity/Mixamo rig with
  fingers/toes/eyes), then all 24 clips as /Game/Characters/Brawler/Animations/A_<Clip> on the SAME target
  skeleton (lengths 0.33-1.63 s); (c) new unit test FS.Assets.BrawlerAnimSet (mesh + >=60 bones + 24 clips,
  shared skeleton, nonzero play length). fix_plan S9 (2) split: (2a) DONE, (2b) = IK-Retargeter retarget
  to Manny/TomHollow + montage wiring + play-each scenario.
- UE 5.9 gotchas (probed via headless scripts): FBX import always routes through Interchange - the legacy
  FbxImportUI mesh options still work (armature imported) but ANIM-ONLY imports are ignored ('nothing to
  import') unless task.options is an InterchangePipelineStackOverride with add_pipeline of a pipeline whose
  common_skeletal_meshes_and_animations_properties.skeleton = target + import_only_animations = True (Epic
  staff recipe, forums 2025-07). Anim-only imports do NOT mirror the hierarchy (assets land at the flat
  destination path, unlike the GLB path). Skeleton.get_reference_bones() doesn't exist in python
  (get_reference_pose/get_bones unusable for counts) and UAnimSequenceBase has GetPlayLength(), not
  GetSequenceLength - the C++ test is the real proof.
- Proof: BUILD OK + UNIT 17/17 (build-20261213-033554); tools\test.ps1 -All 7/7 PASS (20261213-033636),
  VISUAL 63.35 (no area edit - noise band, best 63.48, floor 62.48 safe). No FSTuning.h change -> no
  build-log entry. known_red empty. Nothing committed. Next: S9 (2b) retarget + wiring.

## Round 40 (bugs): S9 step (2b) part 1 - Brawler clips retargeted to Manny's skeleton, headless.
- Job label was 'bugs' but owner-notes (2026-12-13) override: NEXT JOB = FIGHTERS (S9 step 2b). Baseline:
  BUILD OK + UNIT 17/17 (build-20261213-034546).
- Change: (a) Content/Data/import_retarget_brawler.py (headless editor-python, idempotent, result file in
  %TEMP%) builds IKRig_Brawler_Source / IKRig_Manny_Target / RTG_Brawler_to_Manny in
  /Game/Characters/Brawler/Retarget/ via UE 5.9's IKRig toolsets (IKRetargetEvaluationToolset.
  auto_generate_retarget_assets - Mixamo + Fortnite Humanoid templates, zero manual bone mappings) and
  bakes the 11 GAS clips (Atk_P_1/2, Atk_K_1/2, Guard_Idle, Hit_F/B, Quickstep_F/B, Walk_F/B) as
  A_<Clip>_Manny on Manny's skeleton via run_batch_retarget_with_results (lengths 0.33-1.13 s);
  (b) new unit test FS.Assets.BrawlerRetargetManny. fix_plan S9 (2b) split: retarget part DONE, remaining
  = GAS montage wiring + play-each scenario.
- UE 5.9 gotchas: the IKRig plugin (enabled by default) exposes rig/retargeter creation + batch retarget
  to Python via toolsets with meta=(PythonCallable) - no manual chain mapping needed for Unity->UE5 rigs;
  python renders enums as "<IKRetargetBatchAssetStatus.RETARGETED: 0>" (match on uppercased substring);
  delete_asset leaves the name cached until GC (create_asset then fails) - reuse loaded assets instead;
  auto_generate_retarget_assets refuses non-empty rigs - catch 'already set up' as OK for idempotency.
- Proof: BUILD OK + UNIT 18/18 (build-20261213-035717); tools\test.ps1 -All 7/7 PASS (20261213-035759),
  VISUAL 63.42 (no area edit - noise band, best 63.48, floor safe). No FSTuning.h change -> no build-log
  entry. known_red empty. Nothing committed. Next: S9 (2b) remainder - GAS montage wiring + scenario.

## Round 41 (review): no game code changed.
- Full suite: BUILD OK + UNIT 18/18 (build-20261213-040155); tools\test.ps1 -All 7/7 PASS
  (loop/runs/20261213-040227), VISUAL 63.42 (best 63.48, ratchet safe), known_red empty, console clean
  (engine DLL/Zen/font noise only). No FSTuning.h change -> no build-log entry. Nothing committed.
- All 9 shots opened (compare/refcam/overview/smoke/walk_chase/walk_ring/proportions/gas_basics/
  fighters). Worst cells unchanged vs R35: upper-left 0.46, upper-centre-right 0.40,
  bottom-centre-right 0.39, bottom-centre-left 0.36 - all "colour close; shapes/layout differ"
  (score.json deltaE 4.2-7.8). What I see: a dark olive tree strip with a crisp top edge and the
  ground-disc rim as a straight horizon line in every ground shot; SM_Bush clumps on the right are
  neon yellow-green card shards at ground level; the deck/porch still read cool grey-blue; cabin walls
  cool grey with pale gables; the ring edge is white round pebbles; garden rows are bright slabs on tan
  soil; pink/purple flower caps at the beds; the grass tiling repeat reads as a regular cross-hatch in
  the overview. Good: pergola zebra band gone (R36), textures read correctly on every pinned object,
  fighters.png shows Tom (187.8 cm measured) and Manny side by side standing correctly.
- fix_plan.md: R41 status at the top + Top-10 rewritten (1 horizon/hills/disc rim, 2 neon bushes,
  3 deck cool, 4 cabin cool, 5 ring pebble geometry, 6 garden slabs, 7 flower caps, 8 orchard
  lollipops, 9 grass tiling repeat, 10 gameplay gap S6/S7/S9). lessons.md compacted 158 -> 149 lines
  (merged palette-done x2, sun-lux x2, texture-grain x2, tree-band x3, parser x2, garden x2; dropped
  the critic-vs-scorer dup covered by the R37 patch-sample lesson). needs-owner.md: status line
  appended, no new judgement calls.
- Next: per owner-notes, S9 (2b) remainder - wire the 11 A_<Clip>_Manny montages into the GAS
  abilities data-driven + a scenario that plays each and asserts it ran.

## Round 42 (build): S9 (2b) remainder - retargeted Brawler clips wired into GAS, data-driven.
- Content/Data/AbilityAnims.json: retargeted_dir + abilities{tag -> "combo"[] / "anim"}; binds
  Ability.Melee.Light -> [A_Atk_P_1, A_Atk_P_2, A_Atk_K_1]_Manny (LightComboLength=3) and Ability.Dash ->
  A_Quickstep_F_Manny. AFSCharacter::GetAttackAnim prefers the bound combo, GetDashAnim the bound single;
  loader resolves "dir/name.name" once (function-local static cache) and a missing file/entry/asset falls
  back to the legacy Manny MM_Attack anims. PlayOneShot counts per clip -> new debug key anim.<Name>
  (scenario-checkable "montage ran" without pixels). UFSAbility_Dash plays its clip after the launch.
- Proof: BUILD OK + UNIT 19/19 (build-20261213-041830) incl. new FS.GAS.AnimWiring (all 4 bindings on Manny's
  skeleton, nonzero lengths, activate-and-count 1/1/1 + quickstep >= 1). tools\test.ps1 -All 8/8 PASS
  (loop/runs/20261213-041910) incl. new gas_anims.json - 5/5 checks: P_1/P_2/K_1 each played exactly once,
  combo reached 3, quickstep played. VISUAL 63.42 == previous (no area edit; best 63.48, ratchet safe),
  known_red empty, zero Error lines in any console.txt. Screenshots opened: gas_anims.png + gas_basics.png
  show Manny standing/idle in the field past the fence with the cabin and pergola behind - normal idle pose
  after the 0.3 s dash settle, no broken/stretching pose, no regression vs R41; compare.png unchanged
  (same worst cells: upper-left 0.46, upper-centre-right 0.40, bottom-centre-right 0.39, bottom-centre-left 0.36).
- No FSTuning.h change -> no build-log entry. Nothing committed. Next: S9 (2c) - Hit_F/B victim react in
  LightAttack, Guard_Idle, Walk_F/B via ABP (then a Tom-fighter round if the owner wants Tom driven).

## Round 43 (area): horizon ridge layer - Top-10 #1 hill layers landed, 63.42 -> 63.86 (new best).
- training_yard.py: new material hills_mid (linear [0.42, 0.5, 0.38], green-grey between foliage_far
  and foliage_dark) + 4 ridge spheres Hill_9-12 (same hill() recipe as the dark line: tops v58-63,
  500-620 m out, width 50-72 km-projection units) layered in FRONT of the palest far ridge
  (Hill_1/2/3/5) and BEHIND the dark Hill_6-8 tree line. Measured from ref rows first: the ref horizon
  band carries a green-grey mid ridge (v66-90 rows read greener than the pale ridge tops) while our
  render had ONE flat pale sheet v46-62 - the "layered rolling hills" delta. R33/R37 respected: no new
  objects IN the tree band (ridges sit behind the crowns), no sun change, generator regenerated via
  tools\gen_area.py (425 objects, reprojection mean 4.3 px unchanged).
- area_refcam.json: 4 new pins (Hill_9/Hill_11 onscreen, Hill_9/Hill_12 height >= 600).
- Score: 63.42 -> 63.86 (+0.44, NEW BEST; above old best 63.48 and far above the 62.48 floor; both
  -All runs read 63.86 exactly). proportions kept passing (door 203, rail 125/95-ish, fence 115, bag
  90/110). Worst cells unchanged (0.46/0.40/0.39/0.36, "colour close; shapes/layout differ") - the
  score gain is whole-band SSIM; cell deltas move slowly. compare.png opened: mid ridge visible at the
  horizon like the ref.
- UNBLOCKING crash fix (Source, outside the area scope - required for the all-green rule): -All
  crashed at gas_basics twice (EXCEPTION_ACCESS_VIOLATION 0xffffffffffffffff in
  AFSCharacter::PlayOneShot via UFSAbility_Dash::ActivateAbility). Diagnosis: R42's FSAnimConfig
  static cache stores RAW UAnimSequenceBase* pointers - invisible to GC; test.ps1 runs all scenarios in
  ONE process, so a GC during an earlier scenario's map load purged the unrooted clips and the next
  dash dereferenced freed memory. gas_basics alone passed (first scenario, no GC yet). Fix: Resolve()
  AddToRoot()s every loaded clip (root lifetime == cache lifetime). Rebuild BUILD OK + UNIT 19/19
  (build-20261213-044346); -All 8/8 PASS (loop/runs/20261213-044426), known_red empty.
- No FSTuning.h change -> no build-log entry. Nothing committed. Next area round: #1 disc rim
  (straight ground-disc horizon in walk_chase/smoke) or #5 ring pebble mesh swap (bottom-centre-right).

## Round 44 (build): S9 (2c) part 1 - victim hit reactions (Hit_F/Hit_B) landed, 9/9 pass, visual 63.86.
- Owner-notes NEXT JOB = FIGHTERS overrides the build label; S9 step (2c) first part = the VICTIM reacts.
  Content/Data/AbilityAnims.json gained "reactions" {hit_front: A_Hit_F_Manny, hit_back: A_Hit_B_Manny}
  (parsed by FSAnimConfig next to the ability bindings, same Resolve+AddToRoot rooting); UFSAbility_LightAttack
  plays the react clip on every landed victim: front when dot(victim fwd, -push) >= 0 (attacker stands where
  the victim faces). New AFSCharacter::GetHitReactionAnim(bool) + harness debug key facing.yaw.
- Proof: BUILD OK + UNIT 20/20 (build-20261213-045624) incl. new FS.GAS.HitReaction (front/back pairs,
  clips on Manny's skeleton, exact play counts 1/0 both ways). Scenario gas_reactions.json (test_fighters
  area): front hit on Dummy_Manny -> anim.A_Hit_F_Manny >= 1, hits_taken, health <= 960; then a back hit
  from a teleport that absorbs the knockback drift -> anim.A_Hit_B_Manny >= 1. First run FAILED the Hit_B
  check: I had assumed the knocked-back dummy turns to its drift - it does NOT (an unpossessed dummy keeps
  its spawn yaw; facing.yaw measured -150 after the launch), so the 2nd swing was also front. Fixed by
  teleporting to (767,367) yaw 210 (behind the dummy's SPAWN facing, drift-absorbing margin); re-run PASS
  (Hit_F=1, Hit_B=1, dummy back at 649,300 after the opposing knockback).
- tools\test.ps1 -All 9/9 PASS (loop/runs/20261213-045908), VISUAL 63.86 == best (no area edit, ratchet
  safe), known_red empty, console clean (DLL/UnifiedErrorTest noise only). Screenshots opened:
  gas_reactions.png - player Manny stands BEHIND the dummy with its back to the camera (consistent with
  the Hit_B just played), Tom idle ahead, both upright, no broken pose; gas_anims.png unchanged (Manny
  idle in the field, no regression). No FSTuning.h change -> no build-log entry. Nothing committed.
  Next: S9 (2c) remainder - Guard_Idle + Walk_F/B via ABP/locomotion (then a Tom-fighter round if wanted).

## Round 45 (area label -> owner-notes FIGHTERS override): S9 (2c) remainder - Guard_Idle + Walk_F/B wired.
- Owner-notes NEXT JOB = FIGHTERS overrides the round label (latest note on top). Step (2)'s last clips:
  guard stance + walk cycles. Data-driven like the rest: Content/Data/AbilityAnims.json gained
  "Ability.Guard" (anim A_Guard_Idle_Manny -> FSAnimConfig Singles) and a "locomotion" section
  (walk_forward/walk_back -> A_Walk_F/B_Manny -> new FSAnimConfig::Locomotion map).
- Source: new TAG_Ability_Guard (+ini) and UFSAbility_Guard (free, CommitAbility, PlayOneShot
  GetGuardAnim, EndAfter GuardDuration 0.6 s - new FSTuning constant -> docs/build-log.md);
  granted in InitAbilitySystem; new "Guard" input action (RMB / Gamepad Y, diag table + hint updated);
  new AFSCharacter::GetGuardAnim/GetWalkAnim + DriveLocomotionAnim (Tick): while grounded and
  speed >= 0.4*WalkSpeed, layers the walk cycle over ABP locomotion via the DefaultSlot montage,
  forward vs backward by dot(velocity, view forward), restarted ONLY on direction flip (one play per
  bout, so the anim.<Name> counts stay clean). No ABP edit needed (Blueprints are off-limits anyway).
- Proof: BUILD OK + UNIT 21/21 (build-20261213-051308). New FS.GAS.GuardWalk: all three bindings on
  Manny's skeleton, guard tag activation counts A_Guard_Idle_Manny x1, forward velocity plays Walk_F
  x1 and does NOT restart on the second drive, flipped velocity plays Walk_B x1. Two fixes needed:
  DashCostsStamina's granted-ability count 3 -> 4 (Guard added - honest count update, not weakened),
  and the walk test must set CMC Velocity + MOVE_Walking directly because LaunchCharacter only queues
  PendingLaunchVelocity until a physics tick. New scenario gas_guard_walk.json (test_fighters):
  press Guard + hold Move fwd/back -> all three counts >= 1 (measured exactly 1/1/1), PASS.
- tools\test.ps1 -All 10/10 PASS (loop/runs/20261213-051422), VISUAL 63.86 == best (no area edit,
  ratchet safe), known_red empty, console clean. Screenshot gas_guard_walk.png opened: Manny mid-stride
  (leg lifted, arm up - the walk montage caught at the shot) with Tom Hollow idle upright behind him,
  both correctly proportioned on the flat test ground, no broken poses.
- Nothing committed. Next: owner's fighters list is now fully wired (attack/guard/hit/quickstep/walk);
  if another FIGHTERS round comes, candidates are a Tom-driven playable fighter or Guard_Hit/grab
  clips - otherwise back to yard polish per the owner note.

## Round 46 (bugs): Top-10 #2 root cause fixed - mesh_mat() first-caller-wins pinned the SM_Bush tint.
- Startup: clean tree, latest suite 20261213-051422 10/10 PASS, console clean, known_red empty,
  BUILD OK + UNIT 21/21 -> the bug had to be visual; opened all 12 screenshots of the latest run and
  picked top-10 #2 (neon shard bushes; smoke/walk_ring/proportions).
- Root cause (measured): lit piles in smoke.png (183,187,108) vs ref lit clumps at the same bed
  pixels (100-150, 93-150, 37-80). training_yard.py's mesh_mat() registers a mesh-path material key
  on its FIRST caller only, so the right-edge 'foliage' bed ([0.33,0.4,0.1]) silently pinned the
  SM_Bush tint for all 12 mounds - the R13 dark fence-line clumps never applied. The frozen
  gen_area OBJ_KEYS whitelist carries one tint per mesh path by design (obj mat doubles as the path).
- Fix: register MATERIALS['/Game/Meshes/Nature/SM_Bush'] = [0.16,0.2,0.04] explicitly in the
  generator (sRGB ratio of ref-lit vs neon ~0.72/0.74/0.68 -> ~0.5x linear foliage albedo) before
  any mesh_mat call; regen via tools/gen_area.py (425 objects, anchor errors unchanged).
- Proof: new FS.Area.ShippedBushTint pins the shipped JSON (key present, != foliage, every channel
  < 0.65x foliage) - BUILD OK + UNIT 22/22 (build-20261213-053358). smoke.json extended: teleport
  to the bed + object.Bush_1.height > 100 (measured 160) + bush_closeup shot; lit pile pixels now
  (148,152,71), inside the ref band; closeup + ref crop opened (darker, green-dominant - the
  remaining paper-card shape is the .uasset's leaf cards, mesh-side, left open).
- tools\test.ps1 -All 10/10 PASS (loop/runs/20261213-053532), VISUAL 63.99 > best 63.86 (ratchet
  safe; worst cells unchanged 0.46/0.40/0.40/0.38), known_red empty. No FSTuning.h change -> no
  build-log entry. Nothing committed.
- Next: top-10 #1 (hill layers + disc rim), then #2's mesh-side card scale/desat (.uasset work).

## Round 47 (review) - 2026-12-13
- Owner-notes overrides verified DONE in-tree before starting: TEXTURES (10 CC0 T_*.png in
  Content/Textures, texture+tiling_cm fields on cabin/roof/deck/fence/ground/ring/gravel, Quaternius
  trees R24-R32) and FIGHTERS S9 (combo/dash/hit-reactions/guard/walk, R42-R46). Round ran as its
  stated REVIEW job: no game code touched (Source/ and Content/Data/ untouched this round).
- tools\build.ps1: BUILD OK (3 s) + UNIT 22/22 (loop/runs/build-20261213-054114).
- tools\test.ps1 -All: 10/10 PASS (loop/runs/20261213-054234, 85 s), VISUAL 63.99 == best 63.99
  (ratchet safe; noise-scale repeat of 053532 confirms the score is stable), known_red empty.
  Worst cells: upper-left 0.46, bottom-centre-right 0.40, upper-centre-right 0.40, bottom-centre-left
  0.38 - all "colour close; shapes/layout differ". Console: engine plugin/self-test noise only.
- All 13 screenshots opened (compare/overview/refcam/fighters/gas_anims/gas_basics/gas_guard_walk/
  gas_reactions/proportions/smoke/bush_closeup/walk_ring/walk_chase): render still shows the hard
  dark tree-line vs ref's hazy layered hills, visible ground-disc rim in ground shots, pale round
  ring pebbles, cool-grey deck/cabin walls vs ref warm brown, bright slab garden rows, big pink
  flower caps, lollipop orchards; gameplay shots (gas_*) show correct Manny poses/height, hit
  reactions and walk montages all live.
- Docs only: fix_plan.md top rewritten as the R47 top-10 (horizon/disc rim, bush mesh cards, ring
  pebble geometry, deck warmth, cabin warmth, garden rows, orchard, flower caps, grass tiling,
  S6/S7 gameplay gap - S9 now DONE); lessons.md compacted 171 -> 103 lines (all still-true gotchas
  kept, stale/duplicate entries merged away); needs-owner.md dated status appended (no new
  judgement calls; overrides (e) closed). Nothing committed.

## Round 48 (build) - 2026-12-13
- Job = first not-DONE SPRINT line (S1); took R47 top-10 #1 (hard horizon / flat hill band / disc rim,
  worst cells upper-left 0.46 + upper-centre-right 0.40). Baseline verified first: build.ps1 BUILD OK
  (3 s) + UNIT 22/22 (build-20261213-055300).
- A/B, lever 1 (add ridge layers): a pale hills_haze material + 4 Hill_13-16 spheres at 700-850 m,
  tops v66-71 under the hills_mid line -> score 63.99 FLAT and the horizon crop was pixel-identical:
  the nearer hills_mid bodies cover every row below their tops, so a lower ridge behind them cannot
  show. REVERTED (hills + material; JSON back to 425 objects / 45 materials). The visible 'disc rim'
  in ground shots is the flat hills_mid top edge from ground level, not the 6 km plane edge - no disc
  change needed.
- A/B, lever 2 (what the ref ROWS actually differ on): ref u22-300 stays pale to v~77 (tree line
  starts v78-80) while our two leftmost foliage_dark crowns topped at v55/v60 and darkened v55-77.
  Lowered those two tops 60->78 / 55->80 in training_yard.py (widths kept, R37 overlap intact, no new
  objects). area_refcam + proportions PASS, VISUAL 64.10 (+0.11 > noise 0.06) = NEW BEST; horizon crop
  confirms the left edge now exposes the pale haze rows above the lowered crowns, matching ref.
- Full suite tools\test.ps1 -All: 10/10 PASS (loop/runs/20261213-060354, 57 s), VISUAL 64.10 (ratchet
  safe), proportions green (door 203, rail 125 max_z, fence 115, bag 90-200), known_red empty.
  build.ps1 BUILD OK (2 s) + UNIT 22/22 (build-20261213-060504). Reprojection mean 4.3 px unchanged.
  Worst cells: upper-left 0.46, bottom-centre-right 0.40, upper-centre-right 0.40, bottom-centre-left
  0.38 (remaining upper-left delta = near-horizon sky/fog tone, a lighting call).
- Docs: fix_plan.md #1 annotated (ridge-layer lever exhausted; #1 remainder = fog tone); lessons.md
  appended. No C++ touched; no FSTuning.h change -> no build-log entry. Nothing committed.
- Next: top-10 #2 (SM_Bush leaf-card .uasset work) or #3 (ring pebble mesh swap, data-side, cheap).

## Round 49 (gameplay) - 2026-12-13
- Job per owner-notes ("S6 gameplay beats everything else"): training props now register hits through GAS.
  New AFSPropTarget (FSPropTarget.h/.cpp): AActor + IAbilitySystemInterface, own ASC + UFSAttributeSet,
  invisible QueryOnly capsule with CollisionObjectType = ECC_Pawn (SweepMultiByObjectType matches object
  type, NOT channel response - the first run's "no hits" was WorldDynamic default), Setup(health, size),
  OnHitTaken(dir), tick wobble (damped 6 cm / 0.35 s on the linked visual component) and health regen
  (400 hp/s after 2 s quiet). bCanEverTick must be set explicitly - bStartWithTickEnabled alone never ticks.
- Wiring: FFSAreaObject gains GasTarget (-1 default), parses "gas_target" from area JSON; builder spawns one
  prop per named gas_target object at the object centre, links the NamedObjects visual, registers in
  NamedActors (so actor.<Name>.* resolves). LightAttack sweep needed no change (ECC_Pawn + ASC filter +
  per-actor Done set) - added an AFSPropTarget branch mirroring the victim path (OnHitTaken, no knockback/
  anim). FSScenarioSubsystem ResolveNumber: actor.<Name>.<key> casts to AFSPropTarget -> its own
  GetDebugNumber (hits_taken, attr.Health, attr.MaxHealth, loc.*).
- Data: training_yard.json hand-patched "gas_target" (HeavyBag 400, StrikePost_1..3 300, WingChunDummy 500)
  because the frozen gen_area.py OBJ_KEYS whitelist drops unknown keys; comment added to training_yard.py.
  New scenario Content/Data/Scenarios/gas_props.json: per prop teleport 80 cm in front, Attack,
  wait_until hits_taken >= 1, check Health < initial; after 3.5 s quiet check every Health == initial.
- FSTuning.h: +PropWobbleAmp 6, +PropWobbleDuration 0.35, +PropRegenDelay 2, +PropRegenPerSecond 400
  (build-log entry). Unit test FS.GAS.PropTargets (parse + damage 400->360 + counter + max untouched).
- Runs: build OK + UNIT 23/23 (build-20261213-063344); gas_props PASS (20261213-063533); -All 11/11 PASS
  (20261213-063611), VISUAL 64.10 == best (no area geometry touched; the hit proxies are invisible and
  QueryOnly/Pawn-only). Two failures on the way, both fixed: sweep missed the proxy (object type), regen
  never ran (never-tick). Nothing committed.
- Next: S6 remainder (sand ring sparring circle, plum-post footwork) or S7 talent trees (WS-D).

## Round 50 (area) - 2026-12-13
- Job per owner-notes 10:00 photo-likeness list, item 1 GARDEN (crops garden_beds 31.1 / crop_field 46.4 were
  among the worst). training_yard.py build_garden rewritten: Garden_Bed_1..3 kept (scenario pins) as dark
  furrow-soil planes; the 45 cm green box rows are gone; every planted row = a low soil ridge + a "rows" scatter
  of real Quaternius crop meshes with per-slot recolours through the foliage shader (new mats soil_garden,
  soil_ridge, stake, twine, crop_bean/kale/sage/lettuce/cabbage/grain). Left beds yaw 40, 1100 cm, rows
  bean,bean,kale,sage,lettuce (Crop_Lettuce_Demo = front row) + stakes/twine on the bean rows; right plot yaw 45
  (ref row slope ~0.28 px/px vs 0.54 at yaw 34), 14 rows @45 cm incl. 2 bare furrows, kale/cabbage block,
  4-stake trellis at the upper-right end, 5-row Wheat_4 grain strip beyond the last row; far-left band = rows too.
- Iterations: v1 62.25 (kale icy blue, lettuce lime, Tomato_3/4 read as bare stalks, grain too tall/bright) ->
  v2 63.14 (darker tints, Carrot_4 bushy rows, shorter grain) -> v3 63.16 (kale de-teal, bean darker) -> v4 63.18:
  the crop_row close-up showed Carrot_4's carrot ROOT (recoloured green) standing above the soil as a big bulb;
  measured in Blender (root = bottom 48% of the mesh) and fixed with height 150-170 + z_offset -76.
- Screenshots: refcam shows planted rows in both plots and the far-left band (dense dark-green rows, grey-green
  kale block with purple cabbages, pale grain strip, thin stakes); garden_plot close-up (new shot) shows lettuce,
  onion-like sage, bare furrows, bushy beans, cabbage/kale heads and wheat in brown soil; crop_row shows leafy bean
  rows on stakes, roots hidden. Remaining gap vs ref: left beds less bushy/irregular, kale slightly teal.
- Scores: VISUAL 63.08 -> 63.18 (new best); garden_beds 31.1 -> 37.4, crop_field 46.4 -> 47.4.
  scatter_closeup extended (Crop_1_1 >= 25, Crop_2_11 >= 20, Crop_Grain >= 200, Crop_3_1 >= 40 + garden_plot shot).
  Full suite -All 13/13 PASS (loop/runs/20261213-101020), proportions green, console has no slot/FSArea warnings.
  No C++ / FSTuning.h change. Nothing committed.
- Next: owner item 2, bare-dirt wear patches (patch shader) under the bag / dummy / step landings / gate path.

## Round 51 (bugs) - 2026-12-13
- Bug: the S6 prop hit reaction never moved anything. R50's -All console had 220 PIE warnings "FSAreaBuilder_0 :
  HeavyBag/StrikePost_1..3/WingChunDummy has to be 'Movable' if you'd like to move" (44 each). Cause:
  AFSAreaBuilder::SpawnObject makes every area mesh Static, and USceneComponent::CheckStaticMobilityAndWarn refuses
  SetRelativeLocation on a registered Static component in an initialized game world, so AFSPropTarget's wobble was
  dead (health/regen worked, the visuals stayed frozen).
- Fix: SpawnObject spawns gas_target visuals Movable (all other decor stays Static); AFSPropTarget::SetVisualComponent
  upgrades a Static visual (SetMobility re-registers safely). Wobble moved into public TickHitReaction(); new harness
  keys wobble_peak (largest cm the visual REALLY moved, read back from the component) and visual_offset.
- Proof: unit test FS.GAS.PropWobble (builder: gas_target Movable, decor Static, wobble >= 2 cm then back at rest;
  hand-linked Static visual upgraded + moves). Negative control with both fixes disabled: test FAILS, "moved 0.00 cm";
  restored. gas_props extended: per prop wobble_peak >= 2 (actual 4.52) + visual_offset <= 0.01 (0.0); a run on the
  stale unfixed binary failed exactly those 5 checks (actual 0), the fixed one passes.
- Runs: BUILD OK + UNIT 27/27 (build-20261213-102039); gas_props PASS (20261213-102124); -All 13/13 PASS
  (20261213-102205), VISUAL 63.18 == best (Movable mobility does not change the render); "has to be 'Movable'"
  warnings 220 -> 0. Screenshots: gas_props shows Manny at the Wing Chun dummy beside the cabin, heavy bag on its
  A-frame at right, everything at rest; refcam unchanged from R50 (bag, dummy, posts, shadows in place).
- No FSTuning.h change -> no build-log entry. Nothing committed.
- Next: owner photo-likeness item 2, bare-dirt wear patches (area round).

## Round 52 (area) - 2026-12-13
- Job: owner-notes item 2, BARE-DIRT WEAR PATCHES (brief s4 "wear", photo-confirmed): trodden dirt under the bag
  stand, the Wing Chun dummy, the deck step landings and along the gate path; lawn scatter excluded there.
- Change (Content/Data/Areas/training_yard.py only): new "wear_dirt" material (shader "patch", T_MudLeaves,
  tiling_cm 90, macro_cm 260, edge_softness 0.5, tint [0.26,0.20,0.13] - between the photo's dummy-ground
  (125,112,89) and gate-path (203,171,136) samples; first tint [0.33,0.24,0.14] read pink under the warm sun,
  lowered one notch). build_wear() places six 0.6 cm planes at z 1.3 (lawn top 1.0): Wear_Bag 500x400 on the
  beam midpoint/yaw, Wear_Dummy 340x300 at the dummy yaw, Wear_Deck_1/2 280x240 ~75 cm outward from the two
  SM_SideDeck step boxes (deck yaw), Wear_Path_1/2 460x280 + 360x260 along gate->PathStone_Start->PathStone_7.
  No scatter wiring needed: the patch footprints (bottom <= 25 cm, >= 0.1 m2) feed grass_exclusions() themselves.
- Proof: area_refcam + proportions PASS, then -All 13/13 PASS (loop/runs/20261213-104137). VISUAL 63.18 -> 63.01
  (drop 0.17, inside the 1.0 ratchet; the patches are mid-ground detail at refcam scale). Crops: lawn_fg 29.55 ->
  29.6 (front-fence foreground lawn, outside item 2), bag_stand 41.8, side_deck 38.7. scatter_closeup extended
  (7 Wear_* measures + 7 checks + wear_bag shot): wear_bag.png shows the dirt slab under the A-frame with
  macro-broken edges and zero tufts on it; lawn_closeup.png shows the gate-side patch with tufts stopping at the
  boundary. proportions green (door 203.5, rail 140, fence 115.2, bag bottom 85 vs 175.4 Manny).
- No C++ / FSTuning.h change. Nothing committed.
- Next: owner item 3, LAWN COLOUR (sunlit yellow-green #8fa252; longer yellower meadow tufts on fields/slopes).

## Round 53 (review) - 2026-12-13
- No game code changed. BUILD OK + UNIT 27/27 (build-20261213-104934); -All 13/13 PASS
  (loop/runs/20261213-105006), VISUAL 63.01 == R52 (deterministic), known_red empty, console clean
  (52 editor widget-factory warnings only; no "Movable" warnings - the R51 fix holds).
- Opened all 22 screenshots + compare.png. What I saw: refcam is close to the reference (layout, palette,
  real meshes all read); worst cells upper-left 0.47 "render too bright" + upper-centre-left 0.42 "too
  blue/cool" = light tan roof + blue-grey sky + the lumpy stone-disc chimney standing too tall; wear_bag.png
  and lawn_closeup.png show the R52 dirt patches as a PINK-PURPLE mottled slab (wrong hue at ground level);
  the pergola casts a hard triangular shadow across the sand ring (refcam/overview/walk_ring); smoke/
  walk_ring/proportions confirm the neon shard bushes at ground level; garden_plot.png shows pale teal
  cabbages + pink flower blobs between the cabbage rows; overview shows the lawn cross-hatch + slab-flat
  gravel; gas_*/fighter_tom/yard_meshes all healthy (props at rest, Tom 187.8 cm, Manny 175.4).
- fix_plan top-10 rewritten from these observations (R53 status on top); lessons.md compacted to 109 lines
  (merged R12/R21 shadow-flag, R43/R48 ridge-layer and R52 patch duplicates); no stale lessons dropped.
- needs-owner: appended a status line (no new judgement calls; noted the two competing "NEXT JOB" owner
  notes - the top note's own precedence clause resolves it to photo-likeness until critic 8.5).
- Next: owner photo-likeness item 3, LAWN COLOUR (#8fa252 sunlit / yellower meadow tufts), as an area round.

## Round 54 (area) - 2026-12-13
- Job: owner-notes item 3, LAWN COLOUR (sunlit yellow-green, brief #8fa252) + MEADOW (longer, yellower tufts on
  the far fields/slopes, brief #a7aa66).
- Method (R37/R46 first): patch-sampled the R53 refcam (20261213-105006) against the photo - fg lawn ref
  (103,102,50) vs render (131,128,65) = x0.79/0.79/0.77, yard lawn x0.88-0.93, meadow band right x0.92/0.99/0.75,
  pasture far right x1.48/1.30/1.15 (too dark/blue there). Scaled the calibrated means per channel.
- Change (Content/Data/Areas/training_yard.py only): grass [0.21,0.21,0.055] -> [0.181,0.185,0.046], pasture ->
  [0.187,0.202,0.04] (blue cut x0.72), field_far -> [0.213,0.276,0.072]. New Meadow_Fields scatter: SM_MeadowTuft_A
  (the 20-40 cm generator tuft, imported since R47-ish but never scattered) 0.5 + SM_Grass_Common_Tall/Wispy_Tall
  0.25 each, density 1/m2, height [20,40], scale_z_jitter 0.3, tint_jitter 0.15, dry_jitter 0.55 (straw DryColor
  pushes each tuft yellow), cull [16000,21000] cm (the 60 m lawn cull cannot see the 105-195 m band), cast_shadow
  false, region 130x200 m east of the yard, Garden_Bed_3 + Field_2 excluded (plantings/bare soil stay).
- Proof: area_refcam + proportions PASS (20261213-110854): VISUAL 62.94 -> 62.99; crops lawn_fg 29.6 (colour
  0.752, shapes still differ), stump_field 35.84 -> 35.0; resampled patches: fg lawn render (126.5,124.8,62.2)
  (was 131,128,65), meadow band right (97.8,102.3,62.9) (was 102.9,105.3,66.9). scatter_closeup extended
  (Meadow_Fields >= 8000 / <= 60000 + meadow_band shot from (3000,0,300)): 24,607 instances spawned (console
  "26000 candidates"), meadow_band.png shows the taller straw-tipped tuft band reading yellower than the mown
  lawn beyond the fence. -All 13/13 PASS (20261213-111156), proportions green (door 203.5, rail 140, fence 115.2,
  bag bottom 85 vs 175.4 Manny). No C++ / FSTuning.h change. Nothing committed.
- Next: top-10 #1 - upper band too bright/cool (roof tint + sky) and the too-tall chimney totem.

## Round 55 (build) - top-10 #1 GEOMETRY: roof pitch 36 -> 29 deg + chimney ~1.2 m over the ridge
- BUILD OK + UNIT 27/27 first (build-20261213-111933). owner item 6 / top-10 #1: ref roof + chimney sat
  ~50-75 px too high (36 deg ridge 6.2 m + chimney to 8.0 m). Patch-sampled R54 refcam vs the photo first:
  roof FRONT tint ratio ~1.0 (already right - left alone), sky bands 0.82-0.95 (darker, deferred to the
  sky half of top-10 #1).
- scripts/blender/arch/cabin.py: PITCH = 29 deg (ZR rides the porch beam top 2.60 m, so the ridge falls to
  ~5.5 m with the pitch) and CH_TOP = ZR + TH_V + 1.20 (was +1.50). Headless Blender re-export (SM_Cabin
  1177.0 x 1017.6 x 684.4 cm, was 800.3) + UE headless re-import via Content/Data/import_yard_meshes.py
  (report PASS, ratio 1.0, slots match); preview eyeballed - shallower gable, chimney no longer a totem.
- Content/Data: training_yard.py ARCH_BOUNDS[SM_Cabin] -> new measured min/max, CABIN_FEATS Apex_R z 625 -> 550
  and Chimney_Top z 775 -> 670 (expect() pins), comments updated; area JSON regenerated (gen_area.py). Pins
  re-derived to measured values: area_refcam object.Cabin_Body.height 760/840 -> 674/695, yard_meshes
  Prev_SM_Cabin.height 790/812 -> 674/695, yard_meshes_preview.json Prev_SM_Cabin size/pos z -> 684.4/341.3.
- Proof: area_refcam + proportions + yard_meshes PASS (20261213-112902/113003): VISUAL 62.99 -> 65.07 (above
  the old best 64.10); reprojection residuals Cabin_Apex_R ~45 -> 24 px, Chimney_Top ~75 -> 31 px (verify()
  n=40 mean 10.5). compare.png + refcam.png opened: the roof plane is shallower and the chimney ends just
  above the ridge like the photo; worst cells are now the pre-existing upper-left brightness + layout diffs,
  no new cabin artefacts. -All 13/13 PASS (20261213-113043), proportions green (door 203.5, rail 140, fence
  115.2, bag bottom 85 vs 175.4 Manny). No C++ / FSTuning.h change. Nothing committed.
- Next: top-10 #1 sky half - the upper bands render ~15% dark/cool vs the photo's pale warm haze (ENV
  skylight/fog, NOT the roof tint).

## Round 56 (area) - top-10 #1 sky half: far-haze albedo lift (fog + hills_mid A/B reverted)
- BUILD OK + UNIT 27/27 first (build-20261213-114016). owner item 4 (hills+haze) / top-10 #1 sky half.
- Patch-sampled the R55 refcam vs the photo in 20-row bands (rows 0-180): sky 0-60 renders 0.82-0.87x
  (dark/cool; only SkyAtmosphere reaches it - C++, deferred), horizon 60-140 0.75-0.98 (B channel worst,
  left third 0.66), foreground 140-180 ALREADY 1.16-1.19x too bright (worst cells: "render too bright").
- A/B 1 REVERTED: fog_density 0.012->0.018 lifted rows 60-140 to ~1.0 but pushed the foreground to
  1.22-1.32 -> 64.65 (-0.42); 0.015 -> 64.97 (-0.10). Height fog cannot separate horizon from foreground.
- A/B 2 REVERTED: hills_mid ridge albedo (0.42,0.5,0.38) -> (0.52,0.58,0.48) -> 65.02 (-0.06); the dark
  rows are a tree-band + mid-ridge mix and lifting flattens the R43 layering.
- KEPT: foliage_far (0.73,0.76,0.73) -> (0.85,0.87,0.84) + hills (0.81,0.82,0.77) -> (0.90,0.91,0.87) -
  the far ridge albedos toward the photo's pale warm haze. JSON regenerated (gen_area.py). VISUAL solo 65.08
  (20261213-114537, reproduced 114912 with the new pins), -All 65.06 (20261213-114950) vs best 65.07
  (drop 0.01, inside the 1.0 ratchet).
- Crops (tools/crops.py vs R55 worst list): chimney 31.69 -> 40.9 (the pale far backdrop behind the stack
  now matches the photo), stump_field 34.96 -> 35.7, lawn_fg 29.64 -> 29.7 (tuft geometry, untouched),
  side_deck 39.0. compare.png opened: the far band reads hazier, no new artefacts; worst cells unchanged
  (upper-left brightness + layout diffs).
- area_refcam extended: screen.Hill_1 / screen.Hill_5 onscreen == 1 (the lifted haze layers stay in frame).
  -All 13/13 PASS (20261213-114950), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 85
  vs 175.4 Manny). No C++ / FSTuning.h change. Nothing committed.
- Next: sky band rows 0-60 still ~0.85x dark (SkyAtmosphere tint = C++, review/build round), or worst crop
  lawn_fg tuft geometry / stump_field wood tone.

## Round 57 (bugs) - top-10 #2: wear patches rendered pink-mauve (tint over-boost of B)
- NOTE: AGENTS.md does not exist anywhere in this worktree (checked repo root + all dirs); proceeded from
  owner-notes/plan per instructions.
- BUILD OK + UNIT 27/27 first (build-20261213-115819); 20261213-114950: 13/13 PASS, VISUAL 65.06, known_red
  empty. Bug picked from fix_plan top-10 #2, confirmed in wear_bag.png + lawn_closeup.png: R52 dirt patches
  render pink-purple mottled slabs, not trodden warm brown.
- ROOT CAUSE (numerically confirmed): FSAreaBuilder::TextureTint = colour / mean(texture), per linear
  channel. T_MudLeaves mixes warm soil with GREEN weeds -> mean (0.139,0.100,0.036); the wear_dirt target
  (0.26,0.20,0.13) then needs tint (1.87, 2.00, 3.60): B boosted 3.6x. A soil pixel (117,82,61) rendered
  (156,114,114) grey-pink vs the photo's dirt (125,112,89)..(203,171,136). The mean albedo was ALWAYS right
  (mean(tex*tint) == colour by construction) - only the per-pixel hue was wrong.
- FIX (Content/Data only): Content/Data/fix_mudleaves.py re-hues EVERY pixel to the dominant soil brown
  (117,82,61) preserving per-pixel luminance - unambiguous warm, wrap-adjacent so the tile stays seamless,
  1024^2 8-bit preserved for FS.Textures.TilingPngs + the C++ loader. New linear mean (0.173,0.082,0.045)
  -> TEX_MEAN in import_yard_meshes.py updated; tint now (1.50,2.44,2.88); soil renders (141,125,103),
  between the photo samples. wear_dirt colour + all six Wear_* patches unchanged; JSON regen byte-identical
  (comments only). (The soil mesh slot is the pot-dirt face only - no headless re-import needed.)
- REGRESSION: new unit test FS.Textures.WearPatchWarm reads the real training_yard.json wear_dirt + texture
  and fails if <98% of pixels render warm (R>G>B) under the true tint (old texture: ~45% failed). scatter_
  closeup extended with screen.Wear_Bag.onscreen == 1 so the exposing shot can never silently drop.
- VERIFICATION: BUILD OK + UNIT 28/28 (build-20261213-120549). scatter_closeup PASS (20261213-120637).
  A/B crops of wear_bag.png (temp wear_before/after.png) opened: before = mauve mottled slab, after = even
  trodden grey-brown with soft worn edges; lawn_closeup path patch now brown, gas_props + compare.png clean.
  -All 13/13 PASS (20261213-120759), VISUAL 65.07 vs best 65.08 (-0.01, bug ratchet 3.0), proportions green
  (door 203.5, rail 140, fence 115.2, bag bottom 85). No FSTuning.h change -> no build-log entry. Nothing
  committed.
- Next: top-10 #3 neon shard bushes (mesh-side leaf-card darkening) or #4 pergola shadow triangle (data-side
  cast_shadow:false - cheap).

## Round 58 (area) - owner item 7: WING CHUN DUMMY + HEAVY BAG re-check vs the photo
- BUILD OK + UNIT 28/28 first (build-20261213-121448). Item picked from the owner's photo-likeness order:
  items 1-4, 6 done in R50-R56, so item 7 ("dummy and heavy bag read too small against the photo") is next.
- MEASUREMENT (aligned refcam crops, same zoom both halves): wing_chun ref dummy 210 sheet px tall (trunk top
  at the deck board line) vs render 170 px (trunk top ~40 px below it) -> x1.24; bag_stand: pin-derived scale
  (beam top row 337 @ z260, bag bottom row 425 @ z90 -> 1.93 cm/px at bag depth) puts the ref bag at ~122 cm
  = the current 123.6, i.e. the LENGTH is right and at the proportions cap (<=125); the ref bag only hangs
  lower (bottom z90 per PICKS/brief, was 85).
- CHANGE (Content/Data only, training_yard.py + regen via tools/gen_area.py): WingChunDummy place_mesh
  scale x1.25 (178 -> 222.4 cm; no proportions check covered it); HeavyBag BAG_BOTTOM 85 -> 90 (rope re-span);
  proportions.json extended with object.WingChunDummy.height >= 200 and object.HeavyBag.min_z >= 88.
  GOTCHA: `python Content/Data/Areas/training_yard.py` (the round prompt's regen command) only prints the
  reprojection table - the JSON writer is tools/gen_area.py; first test run measured the old sizes until I
  caught it.
- PROOF: area_refcam + proportions PASS (20261213-122650); crops wing_chun 39.3 -> 41.1, bag_stand 42.1 ->
  42.2; opened wing_chun sheet: render dummy now reaches the ref's trunk-top height beside the deck step,
  stand legs read at the ref's spread. -All 13/13 PASS (20261213-122741), VISUAL 65.07 vs best 65.08 (inside
  the 1.0 ratchet), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 90, dummy 222.4, Manny
  175.4). known_red empty. No C++ / FSTuning.h change -> no build-log entry. Nothing committed.
- Next: bag canvas CONSTRUCTION (cream skirt + visible rope hang, critic bag_stand 4.0) or worst crop lawn_fg
  tuft geometry; sky band rows 0-60 stays C++ for a review/build round.

## Round 59 (review) - NO game code changed.
- BUILD OK + UNIT 28/28 (build-20261213-123518); -All 13/13 PASS (20261213-123551), VISUAL 65.07 vs best 65.08
  (-0.01, ratchet safe), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 90, dummy 222.4),
  known_red empty, console clean (engine/plugin/profiler noise only). All 23 screenshots opened.
- SEEN: worst cells upper-left 0.46 "render too bright" (roof/sky cell), lower-centre-left 0.43, lower-left
  0.43 (foreground flower bed: lavender spikes + white hydrangea clumps), upper-right 0.37 (garden). Confirmed
  still open: neon SM_Bush shard piles (smoke/walk_ring/bush_closeup/overview), hard triangular wedge on the
  sand ring, ground-disc edge + dark band + flat pale far sheet in every ground shot (walk_ring/walk_chase/
  gas_basics/gas_anims/fighters), pale grey-teal cabbages + pink caps between rows (garden_plot/crop_row),
  pale cool-grey deck (gas_props), white ring pebbles (walk_ring), lawn cross-hatch + slab gravel (overview).
  Working: wear patches trodden brown (wear_bag), 3D furrows + stakes + trellis (crop_row), meadow band
  present (meadow_band), cabin/deck/props/fences read as real meshes (yard_meshes).
- Top-10 rewritten at the top of fix_plan.md from this evidence (old round-53 list removed); lessons.md is
  114 lines (<=150 cap), merged the duplicated gen_area stale-JSON lesson (R28/R58). No C++/FSTuning.h change
  -> no build-log entry. Nothing committed. NEXT: top-10 #1 sky band (C++ SkyAtmosphere) or #2 bush mesh
  leaf-card darkening (both inside the owner's photo-likeness window until critic 8.5).

## Round 60 (area) - mulched fence-line planting strip + lawn flowers (owner addendum B).
- training_yard.py: new "mulch" material (desaturated dark bark-brown patch shader, T_MudLeaves tiling 60,
  edge_softness 0.5) as two ground-hugging plane bands right of the gate; build_fence_bed() places the strip
  plants from the imported MegaKit vegetation (SM_Bush_Common shrubs, SM_Plant_1 spiky clumps, SM_Fern_1,
  SM_Clover_2) at scaled bounds, flat foliage tints (NOT the native MI_Veg_*: the pack's Leaves_TwistedTree_C
  texture is a flat RED placeholder and Leaves.png mixes colour variants with white alpha halos - first
  render read maroon bush + white rims), and 12 SM_BlackEyedSusan dots on the mown grass beyond the fence.
- Iterations: (1) native mats -> red/white; (2) flat tints but pivots a few px FAR side of the fence line so
  the rails crossed in front of every plant + pack meshes at real size (bush 1.6 m, clover 1.3 m!) oversized;
  (3) pivots moved onto the mulch band (fence v + 8-15 px), scales cut to ref apparent size; (4) shrubs 0.85/
  0.7 so they stand over the pinned dark Bush_17/18 spheres (at 0.7 the 94 cm shrub tops sat under the 103 cm
  spheres and their smooth dark silhouettes dominated the clump); mulch 170 -> 95 cm wide.
- PROOF: area_refcam + proportions PASS (20261213-131044); crops lawn_fg 29.74 -> 30.8 (colour 0.718 ->
  0.779), opened lawn_fg sheet before/after + compare.png of the kept run (20261213-131145): strip reads on
  the near side with shrub mass, spiky clumps, mulch band, yellow dots. VISUAL 64.92 vs best 65.08 (inside
  the 1.0 ratchet), proportions green (door 203.5, rail 140, fence 115.2, bag bottom 90, dummy 222.4, Manny
  175.4). -All 13/13 PASS (20261213-131145). known_red empty. No C++ / FSTuning.h change -> no build-log
  entry. Nothing committed.
- Next: top-10 #1 sky band (C++ SkyAtmosphere/exposure) or #2 neon SM_Bush shard piles; lawn_fg residual is
  shrub MASS texture (flat tint cards vs the ref's dense lit foliage) - a mesh-side leaf-density pass.

## Round 61 (build) - top-10 #1 remainder: SkyAtmosphere C++ levers landed, sky lift measured COUPLED (reverted to neutral).
- Source: FFSAreaEnv gains sky_luminance (USkyAtmosphereComponent::SkyLuminanceFactor, default white = old
  behaviour) + sky_multi_scatter (SetMultiScatteringFactor, default 1.0); parsed in FFSAreaDef::Parse, applied in
  SpawnEnvironment before component registration; FS.Area.ParseJson extended (values + defaults) - UNIT 28/28.
- A/B (patch-sampled refcam rows vs photo): baseline sky rows 0-60 = 0.82-0.86x, fg rows 140-180 = 1.08-1.12x.
  [1.6,1.6,1.8]: sky -> 0.87-0.89 BUT fg -> 1.17-1.37, VISUAL 61.5 (-3.6, outside ratchet). [1.25,1.25,1.45] +
  sky_intensity 1.8: sky 0.85-0.87, fg 1.10-1.22, VISUAL 63.89 (-1.19). Both REVERTED: SkyLuminanceFactor feeds
  the captured skylight and the tonemapper compresses the linear lift, so a sky-only lift is not reachable with
  this knob. Final: neutral [1,1,1] + sky 2.0 -> VISUAL 64.92/64.96 (baseline, ratchet safe).
- -All 13/13 PASS (20261213-132958); proportions green (door 203.5, rail 140, fence 115.2, bag bottom 90, dummy
  222.4, Manny 175.4). SEEN in compare.png + smoke.png: identical to the round-60 baseline (upper-left 0.46 roof/
  sky cell, neon SM_Bush piles right, hard-edged shadows, flat pale far sheet) - the neutral fields change no
  pixels, as intended. No FSTuning.h change -> no build-log entry. Nothing committed.
- Next: top-10 #1 needs a DECOUPLED sky knob (sky+AP luminance factor vs skylight capture, or a sky-only PP
  tint) before rows 0-60 can move; meanwhile #2 neon SM_Bush leaf-card darkening is the best untouched item.

## Round 62 (area) - top-10 #2 neon shard bushes (SM_Bush): mesh-side native foliage material landed.
- Mechanism (mesh side per R35, NOT the area tint): import_nature_pack.py now creates
  /Game/Materials/MI_Bush = M_FS_Foliage parent x WhiteSquare BaseTexture x flat Tint (0.11,0.105,0.02),
  VertexColorAmount 0 (pack byte vertex colours ignored), Roughness 0.9 - the repo's proven flat-foliage
  recipe - and assigns it to SM_Bush's ONLY static material slot ('Bush_Leaves', whose interface the FBX
  re-import leaves null: assigning the MI to every existing slot is mandatory or native rendering falls
  back to the default material). training_yard.py registers the mesh-path key with "native": true so
  ApplyMeshMaterials (bNative path) keeps the mesh slot instead of stamping the flat BasicShapeMaterial
  MID; the JSON tint stays as the R46 calibration mirror. FS.Area.ShippedBushTint extended with a bNative
  assertion (UNIT 28/28, build-20261213-140650).
- A/B (fixed patch on the pile, bush_closeup): neon (172,173,77) -> (152,136,59); ref lit clumps
  (138,120,58), hue matched (R/G 1.12 vs 1.15). Second pass x(0.80,0.75,0.96) hit the clump sample
  dead-on but VISUAL 64.37 (-0.43 vs pass 1) -> REVERTED per R7; kept (0.11,0.105,0.02).
- PROOF: area_refcam + proportions PASS (20261213-140735), smoke PASS (20261213-140858 / 141126 / 141309);
  crops lawn_fg 30.8 flat (sheet pixel-identical to round-060 baseline - the pale flat slab top-left is
  pre-existing, not SM_Bush); worst cells unchanged (0.46/0.43/0.43/0.37). -All 13/13 PASS
  (20261213-141309), VISUAL 64.8 vs best 65.08 (ratchet -0.28, safe), proportions green (door 203.5, rail
  140, fence 115.2, bag bottom 90, dummy 222.4, Manny 175.4). known_red empty. No C++ tuning / FSTuning.h
  change -> no build-log entry. Nothing committed.
- Next: #1 decoupled sky knob; lawn_fg residual is leaf-card DENSITY (flat tint cards vs the ref's dense
  lit foliage mass), a mesh-side leaf pass on the same MI/mesh family.

## Round 63 (bugs) - top-10 #3 ground half: ground-disc hard edge fixed by plane extension; +-24 km ceiling measured.
- Bug: the 6 km Ground plane ended in a hard straight edge against the sky with a dark green grazing-angle
  band in EVERY ground-level shot (walk_ring/walk_chase/gas_*/proportions) - the far hills are metres tall at
  0.3-2.6 km (sub-pixel), so the disc edge WAS the visible horizon (brief 7/8.7 "no visible ground-disc edge").
- Fix: training_yard.py build_ground() Ground plane 600000 -> 4800000 (6 km -> 48 km across), so the edge
  sits far inside the height fog and the ground fades to haze before it ends. Triplanar tiling_cm keeps the
  texture world-scaled (no stretch). No ridge meshes: refcam rows 5-45 are pure white sky in the ref, so any
  ridge would print against the sky.
- Ceiling is MEASURED, not guessed: +-60 km and +-36 km both produced a NEW worse bug - a sharp straight
  black band on the horizon (walk_ring + refcam; refcam crashed 65.08 -> 57.66/57.89, overview camera black
  beyond ~100 m) - i.e. past some size between 24 and 36 km the huge plane simply stops rendering. +-12 km
  and +-24 km render clean; kept +-24 km (largest clean extent; refcam 64.73).
- Ruled out on the way: material triplanar distance features (make_textured_material.py is distance-agnostic),
  self-shadowing (cast_shadow:false on pasture left the band unchanged AND scored identically at 24 km -
  reverted, diff is now plane-only), camera far plane (UE5.9 fixed), hill shadow geometry (16 m max).
- PROOF: walk_ring extended with regression check object.Ground.width >= 4000000 (guards against a future
  shrink back to the disc edge); walk_ring + proportions PASS (20261213-145256, door 203.5 / rail 140 /
  fence 115.2 / bag 90 / dummy 222.4 / Manny 175.4 all unchanged); screenshots opened - hazy flat horizon,
  no band, no edge. -All 13/13 PASS (20261213-145334), VISUAL 64.73 vs best 65.08 (ratchet-safe, floor
  62.08). BUILD OK + UNIT 28/28 (build-20261213-145528). known_red empty. No C++ / FSTuning.h change ->
  no build-log entry. Nothing committed.
- Next: #1 decoupled sky knob; #3 remainder (ridge layers/valley mist) is only viable as ground-plane haze
  work - ridge meshes are ruled out of the refcam view by the white-sky rows.

## Round 64 (area) 2026-12-13 - deck warm tint (top-10 #7 / owner addendum C): PARTIAL, score FLAT 64.73
- Owner's 14:25 "LIGHTING IS NEXT" note is BLOCKED: the C++ env fields it needs (sun_source_angle,
  skylight_intensity, sun_shadow_amount) do not exist yet (grep of Source/: only exposure_ev); R63 was bugs,
  the prerequisite build round never ran. So this round took the next best item: #7 deck reads cool pale
  grey vs ref's warm weathered brown (side_deck was also the 2nd-worst crop, 39.03).
- Measured first: deck-top patch medians (r64-deck2.py, ref 1344x756 vs render 1280x720 @0.9524) ref
  (107.5,105,102) vs render (98,105,107) -> per-channel ratio (1.097,1.0,0.953). arch_wood_deck tint
  rotated warm (0.56,0.47,0.38) -> (0.61,0.47,0.36) and PINNED by new unit test FS.Area.ShippedDeckTint
  (Source/FightingSpirit/FSTests.cpp): asserts the calibrated colour AND R > 1.5xB so a regen can't
  silently ship the cool tint again. BUILD OK + UNIT 29/29 (build-20261213-150619).
- But the A/B showed the tint moved the deck ~1/255 on screen (mean abs diff R +1.08, B -0.68 over the deck
  patch): the deck sits in the cabin's shadow where albedo is nearly clipped out, so the warm ratio cannot
  bite at refcam distance. Score 64.73 -> 64.76 (flat, +/-0.06 noise).
- Second attempt (same round, R7 A/B): revived the R14 deck_seam strips (defined-but-unused since the deck
  became a mesh) because T_DeckPlanks seams minify under ~1 px there. BOTH variants cost: 16 proud 3 cm
  strips (2.5 cm over the top) zebra'd - lit ridge + cast-shadow band, side_deck 39.0 -> 31.9, score
  -0.30 (20261213-151008); flush 1 cm strips still read as hard zebra lines, side_deck 35.8, score
  -0.11 (20261213-151200). Strips REVERTED per R7 (the verdict lives on as a comment in training_yard.py);
  kept tree = warm tint + pin only, final 64.76/64.73 across two runs = flat vs baseline.
- Verdict for #7: the deck's cool-grey read is SHADOW/LIGHTING + distance minification, not tint or missing
  seams - blocked on the owner's lighting build round (owner-notes 14:25 lists the three env fields).
- PROOF: -Scenario area_refcam,proportions PASS (20261213-151258, VISUAL 64.76); -All 13/13 PASS
  (20261213-151344, VISUAL 64.73 vs best 65.08, ratchet floor 64.08 - safe); compare.png opened (deck still
  a pale slab - worst cells unchanged, consistent with the shadow verdict); crops: side_deck 39.0 flat
  (tint) after strip revert. BUILD OK + UNIT 29/29. known_red empty. No FSTuning.h change -> no build-log
  entry. Nothing committed.
- Next: the lighting build round (sun_source_angle, skylight_intensity, sun_shadow_amount C++ env fields +
  unit pins) is now the unblocked prerequisite for BOTH #7's finish and the owner's LIGHTING IS NEXT note.

## Round 65 (review) - no game code changed; top-10 rewritten around the lighting prerequisite.
- BUILD OK + UNIT 29/29 (build-20261213-152154). -All 13/13 PASS (20261213-152311), VISUAL 64.73 vs best
  65.08 (ratchet-safe), known_red empty, console clean (only editor-plugin MCP port-8000 bind noise +
  engine DLL probes - pre-existing, not game code).
- Opened every screenshot + compare.png (23 shots). Plain reads: worst cells unchanged - upper-left 0.47
  "render too bright" (ref (108,107,72) vs render (136,131,91) sky/tree-line band), lower-left 0.43 +
  lower-centre-left 0.42 (saturated lavender/white flower-bed clumps vs the photo's low green edging),
  upper-right 0.37 (pale grey-teal cabbages + magenta caps). Also visible: a dark triangular shadow wedge
  over ~a quarter of the sand ring (overview); hard dark fence/post shadows (meadow_band/walk_chase);
  saturated ground-level blue sky vs the photo's pale haze; pale cool deck slab; white ring pebbles; smooth
  cream bag capsule; lawn_fg leaf-card shard piles; overview lawn cross-hatch + slab-flat gravel.
  proportions/gas/scatter measures all green (door 203.5, rail 140, fence 115.2, bag 90, dummy 222.4,
  Manny 175.4; scatter counts present).
- fix_plan top-10 rewritten (round 65 review): #1 is now the LIGHTING prerequisite (owner-notes 14:25
  overrides) - build half adds sun_source_angle / skylight_intensity / sun_shadow_amount env fields + unit
  pins (defaults = old behaviour), area half tunes soft shadows (~2-4 deg source angle), lower-right
  2-3x-post-height shadow direction, warm sun and an exposure_ev foreground pull-down vs the photo; the
  deck (#6) is explicitly blocked on #1 per R64's verdict. Then sky band, flower bed, cabbages, ring wedge,
  deck, ring pebbles, overview lawn/gravel, lawn_fg leaf cards, gameplay gap + bag canvas.
- lessons.md verified at 130/150 lines - compaction NOT needed, left untouched. needs-owner.md: one dated
  status line appended (all standing items unchanged; no new judgement calls).
- No game code changed; nothing committed. Next: the lighting BUILD round (C++ env fields + unit tests),
  then the area round that tunes them vs the photo.

## Round 66 (area) - golden-hour lighting tune (owner 14:25/15:30 LIGHTING IS NEXT), env fields now pinned.
- ENV in Content/Data/Areas/training_yard.py: sun_source_angle 0.5357 -> 3.0 (soft penumbra, photo band 2-4),
  sun_shadow_amount 1.0 -> 0.85 (lifts shadow interiors ~15%), sun_color G/B 0.93/0.83 -> 0.90/0.78 (warmer
  late-afternoon), exposure_ev 0.6 -> 0.5 (foreground pull-down). sun_yaw 135 kept: ref post shadows already
  fall camera-right at 135 (verified vs stump_field crop). JSON regenerated via tools\gen_area.py (R28/R58).
- A/B trail (comments kept in the ENV block): exposure_ev 0.4 A/B'd out at -0.17 (64.91 vs 65.08;
  -154221 vs -154106) - the fg overbright the owner saw is shadow-lift-compensated, 0.5 kept.
- Proof: scenario extension - new env.<key> measure keys (FFSAreaEnv::Number, pure + unit-tested) and area_refcam
  now checks sun_source_angle in [2,4], sun_shadow_amount in [0.7,0.9], exposure_ev >= 0.45, sun_yaw == 135.
  Build: BUILD OK + UNIT 29/29 (build-20261213-155232). -Scenario area_refcam,proportions PASS (20261213-155314):
  VISUAL 65.09 vs best 65.08 (+0.01, flat), baseline 64.76 -> +0.33; proportions green (door 203.5, rail 140,
  fence 115.2, bag 90, Manny 175.4).
- Crops (r66-before -> r66-after): stump_field 39.5 -> 40.3, strike_posts 50.1 -> 51.0, front_fence_gate 42.5 ->
  42.4 (flat), side_deck 39.0 -> 38.8 (flat, deck pale-read still blocked per R64 verdict). Opened compare.png +
  stump_field + side_deck crops: shadow edges soft (was hard-edged), shadow interiors lifted, warm grade close
  to ref; worst cell stays upper-left 0.48 "render too bright" = the R61 sky-band blocker, not lighting.
- Gotcha (lessons.md): FMath::IsNearlyEqual(V, 0.7) with default tolerance returned false for V=0.699999988
  (diff 1.2e-8, tol 1e-4) inside the automation test; explicit 1e-6 tolerances added + comment pinning why.
- -All 13/13 PASS (20261213-155352), VISUAL 65.08 = best kept (65.09/65.08 across runs = noise band), baseline 64.76 -> +0.32; known_red empty, proportions + gas + scatter measures green. Nothing committed - runner commits on loop.

## Round 67 (build) - PBR textures: normal + roughness maps on M_FS_Textured (owner modernisation item 1).
- Maps (docs/ASSETS.md, 2 new rows): Poly Haven dark_planks + weathered_brown_planks nor_dx + rough @2k ->
  1024 8-bit RGB PNG (Content/Textures/T_CabinSiding_NM/_R.png, T_DeckPlanks_NM/_R.png). Cabin maps rotated
  90 deg CCW to match the T_CabinSiding albedo rotation (verified by MAD 1.41 vs 30.3/27.4 for other
  directions); deck maps NOT rotated (albedo's grey/high-pass is colour-only). nor_dx = UE convention, no flip.
- Generator (Content/Data/make_textured_material.py): +4 params - NormalTexture/RoughnessTexture (texture,
  default none), NormalStrength/RoughnessMix (scalar, default 0 = flat); same triplanar UVs as albedo;
  N = tex*2-1, lerp((0,0,1), N, NormalStrength), normalize -> MP_NORMAL; rough = lerp(Roughness, texR,
  RoughnessMix) -> MP_ROUGHNESS. /Game/Materials/M_FS_Textured regenerated headless (6 params, 3 outputs).
- C++ (FSAreaBuilder): FFSAreaMaterial.NormalTexture/RoughnessTexture; JSON fields normal_texture/
  roughness_texture (plain-name validated, require 'texture'); LoadTilingTexture(..., bLinear=false) loads
  normal/rough maps with SRGB off, mean + mips in raw bytes; MakeTexturedMaterial binds both maps and sets
  the mix scalars to 1 (unbound = flat fallback, tint contract untouched - tint still albedo-mean only).
- Tests: FS.Assets.TexturedMaterial pins the 4 new params + MID round-trip; FS.Textures.TilingPngs checks
  the new JSON fields name real PNGs; FS.Area.TexturedMaterials parses both fields, rejects normal_texture
  without texture / path-like names, loads T_CabinSiding_NM bLinear (sRGB off, 11 mips, blue-high mean),
  and the builder binds both maps with mix=1 while siding keeps the flat fallback. Gotcha: an unset texture
  param resolves to the engine DefaultTexture placeholder, not null. BUILD OK + UNIT 29/29 (build-20261213-162743).
- Area: ARCH_SLOT_MATS wood_siding + wood_deck gained the maps - that is where cabin/deck actually render
  (top-level wood_cabin/wood_deck are unreferenced definitions; a first attempt there bound nothing visible).
  wood_siding shares T_CabinSiding, rotated maps apply as-is.
- Proof: BUILD OK; -Scenario area_refcam,proportions PASS (20261213-163203) VISUAL 65.19 vs best 65.08 (+0.11,
  ratchet safe); log shows 'arch_wood_siding ... +normal +rough' / 'arch_wood_deck ... +normal +rough';
  crops side_deck sheet opened: deck reads planked/worn like the ref instead of flat grain (crop metric 38.5
  vs 38.8 = noise). -All 13/13 PASS (20261213-163259), VISUAL 65.19, known_red empty, nothing committed.
- Research angle (round mod 6 = 1, Epic 5.9 docs): nothing new beyond the R30 FBXNIM note - MP_NORMAL +
  tangent-space DX normals via transient UTexture2D is the documented path; no engine-side change needed.

## Round 68 (area) - PBR maps on the fence/prop wood slots (owner modernisation item 1, "extend to other slots").
- Owner modernisation item 1, "extend to the other textured slots": old_planks_02 (the pack T_FencePost/
  T_FenceRail albedos already come from) nor_dx + Rough 2k downloaded via api.polyhaven.com/files and converted
  by the new reusable Content/Data/make_pbr_maps.py (1024 8-bit RGB, 16-bit Rough rescaled *255/65535, prints
  the FS.Textures.TilingPngs seam/std pre-check so nothing lands that the suite would reject).
- Rotation: T_FenceRail is T_FencePost rotated 90 deg CCW, verified MAD 0.0 (other directions ~10.6) - the
  rail/gate map copies (T_FenceRail_NM/_R) were generated with the same np.rot90 k=1 as the R67 cabin maps.
- Area: ARCH_SLOT_MATS wood_post/wood_fence_post (raw) + wood_rail/wood_gate (rotated) and PROP_SLOT_MATS
  wood_rough/wood_grey (raw T_FencePost maps) + wood_weathered (existing T_DeckPlanks maps) gained
  normal_texture/roughness_texture; training_yard.json regenerated via tools/gen_area.py (7 material lines).
- Scenario extension: new object.<Name>.pbr measure key in AFSAreaBuilder::GetObjectNumber - 1 when slot 0's
  M_FS_Textured has BOTH NormalTexture and RoughnessTexture really bound (unset params resolve to the engine
  DefaultTexture, R67 gotcha, so excluded by name); area_refcam pins Fence_Front_Post_1.pbr and
  StrikePost_1.pbr == 1 (raw-map and prop-slot paths both covered).
- Proof: BUILD OK + UNIT 29/29 (build-20261213-165046; first attempt hit LNK1104 - the just-exited suite's
  UnrealEditor still held the DLL, retry passed). -Scenario area_refcam,proportions PASS (20261213-164529)
  VISUAL 65.25 vs best 65.19 (+0.06, new best); console logs arch_wood_post/wood_fence_post/wood_rail/
  wood_gate/prop_* "+normal +rough". Crops (20261213-164529): front_fence_gate 42.4->42.5, strike_posts
  ~51.0, side_deck 38.9->38.6, lawn_fg 31.4->31.6 - flat per the R27 mip lesson (fine wood grain vanishes at
  refcam distance; the binding is pinned and pays at ground level). compare.png opened: layout/palette
  unchanged, worst cells unchanged (sky-band C++ blocker). -All 13/13 PASS (20261213-165131) with the pbr
  checks in measures (=1), VISUAL 65.25, known_red empty, nothing committed.
- Research angle (round mod 6 = 2, engine source + defaults): nothing new - Engine/Source Texture.cpp
  L810-818 forces SRGB=false for TC_Normalmap/Masks/Alpha compression and mips come from texture groups,
  i.e. the R67 transient-loader choices match the engine defaults; went straight to implementation.
