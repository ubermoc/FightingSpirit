# Progress (one entry per round, newest last; the runner keeps the last 40, older ones move to loop/archive/)
Each entry starts with `## Round <n> (<job>)`: what was done, what the screenshots / compare.png showed, the visual
score before/after if any, what is next.

## Round 19 (area)
- Worst cell bottom-centre-right (0.46): ref crop vs render crop showed the ref's close-set warm pebble
  band + slim weathered rails + lit grass vs the render's sparse cool-blue eggs, thick pale rails and a
  wide dark fence-shadow wedge. Critic's "recolor grass green" ignored on data: cell ref/render RGB are
  near-identical (deltaE 6.15) - the delta is shape, not hue (R17 lesson).
- training_yard.py only: ring stones 40 -> 56 at the same small (30,26,13) size (gaps ~8 cm, close-set
  like the ref; R7c keep-stones-small honored), new ring-only material stone_ring (R9's global stone
  warming was reverted; ring-only can warm the band without the chimney cap; A/B [0.5,0.455,0.38]
  62.67 -> [0.55,0.5,0.4] 62.70, kept), fence rails 14x16 -> 10x10 (slim boards, thinner shadow wedge).
- Before/after: VISUAL SCORE 62.2 -> 62.7 (ratchet safe); worst cell 0.46 -> 0.41; proportions keeps
  passing (door 203, porch rail 95, fence post 115, bag bottom 90, ring 650).
- Extended area_refcam.json with R19 checks (RingStone_56.onscreen==1, stone world AABB 20..34 from
  measured 32.7, rail height <=12 from measured 10). tools\test.ps1 -All: 6/6 PASS (run 20261212-225448).
- Opened refcam.png/proportions.png/walk_ring.png: the ring border now reads as one continuous pebble
  row like the reference; rails read slim at Manny's waist; walk_ring shows Manny on clean sand (not
  shoved up by the denser band, collide=False kept).
- Next: S8 steps 2-4 (M_FS_Textured material, builder consumption, per-material A/B); top-10 #2
  remainder (post shade contrast, residual fence shadow wedge) waits on S8 textures.

## Round 20 (build)
- S8 step (2): created /Game/Materials/M_FS_Textured via headless editor-Python. Generator script
  Content/Data/make_textured_material.py (idempotent, deterministic; UE 5.9 API notes below) builds the graph:
  WorldPosition / TileSize -> triplanar XY/XZ/YZ projections blended by |vertex normal| axis weights ->
  3x TextureSample(BaseTexture) -> x Tint -> BaseColor, plus Roughness param. Params: BaseTexture (texture),
  Tint (vector, white), TileSize (scalar, 200 cm per tile), Roughness (scalar, 0.85). Saved
  Content/Materials/M_FS_Textured.uasset (16 KB); script verifies saved=True + all 4 param names registered.
- Proof: new unit test FS.Assets.TexturedMaterial (FSTests.cpp) loads the asset, asserts the 4 param names,
  creates a MID and round-trips Tint/TileSize/Roughness - this pins the exact names FSAreaBuilder step (3)
  must Set* on dynamic instances. BUILD OK, UNIT 11/11 (loop/runs/build-20261212-230634).
- No scenario added: nothing renders the material yet (builder consumption is step 3), same as R18. Ran
  test.ps1 -All anyway: 6/6 PASS, VISUAL SCORE 62.7 (best 62.7, unchanged - rendering untouched, run
  20261212-230705). Opened compare.png + proportions.png: pixel-identical look to R19 - flat tints, sphere
  crowns, same worst cells (0.41/0.39/0.35/0.34, all "colour close; shapes/layout differ"); the material
  changes nothing on screen until step (3) wires it, which is exactly the safe-build outcome wanted.
- UE 5.9 editor-Python gotchas hit (see lessons.md): no MaterialEditingLibrary.create_material (use
  AssetTools.create_asset + MaterialFactoryNew); pin names are graph-abbreviated ("tex", "Input", "uvs");
  Abs node class is MaterialExpressionAbs, world pos is MaterialExpressionWorldPosition; recompile_material
  errors under -nullrhi so the script never calls it (graph + save persist fine headless).
- Next: S8 step (3) - FSAreaBuilder reads a material->texture field from the area JSON (materials pass
  through gen_area.py verbatim), loads /Game/Textures PNGs as imported texture assets, and builds MIDs from
  M_FS_Textured (BaseTexture/Tint/TileSize/Roughness per the pinned contract); then step (4) A/B on cabin
  walls/roof.

## Round 21 (area)
- Critic #1 (porch reads as a closed grey box) + worst-cell leftover (fence shadow wedge), both fixed in
  Content/Data/Areas/training_yard.py only (generator; JSON regenerated with tools/gen_area.py - the
  prompt's `python training_yard.py` only prints reprojection, per lessons R1):
  - Porch_Rail (solid 588x95 slab) + Porch_Rail_Side (solid slab) -> the reference's OPEN structure:
    10 cm top rail with its top at 125 (95 above the 30 cm porch floor), bottom rail, 11 front +
    4 side 5 cm balusters (collide=False). Steps untouched.
  - New fence_rail material (fence_wood albedo + cast_shadow:false) on all fence rails: the long dark
    wedge the rails threw across the near grass (worst cell) is gone; posts keep their small shadows.
  - stone_ring warmed again [0.55,0.5,0.4] -> [0.6,0.545,0.42] (same lever that gained in R19).
- Scenario updates: proportions.json now pins the rail via object.Porch_Rail.max_z 115..135 (measured
  125) instead of the old solid-member height check; area_refcam.json gained 5 R21 checks (Porch_Rail
  onscreen, Porch_Baluster_6 u 0.16..0.22 + width <= 10, Porch_Rail.height <= 14 = thin bar not slab).
- Before/after: VISUAL SCORE 62.7 -> 62.93 (NEW BEST, ratchet safe); worst cells 0.41/0.39/0.35/0.34 ->
  0.40/0.39/0.35/0.34. Full suite tools\test.ps1 -All 6/6 PASS (run 20261212-231359), BUILD OK +
  UNIT 11/11 (no C++ change). Reprojection mean 4.3 px unchanged (no anchor moved).
- Opened compare.png + crops + proportions.png + walk_chase.png: the porch front now shows an open
  post-and-rail with the lit floor visible through the balusters (was a solid grey wall band); the
  near-grass fence shadow wedge is gone and the grass reads clean like the reference; Manny walks the
  yard on clean grass, rails slim at his waist.
- Deliberately NOT done: critic palette "greener grass / warmer wood" (R17/R19 data: worst cells are
  deltaE <= 5 shape problems, albedo is spent) and fog lift (global light change, R12 risk) - both left
  for the S8 texture pass, which is the actual remaining lever.
- Next: S8 steps 3-4 (FSAreaBuilder material->texture consumption of the 4 T_* PNGs via M_FS_Textured
  MIDs, then per-material A/B on cabin walls/roof, deck, grass); top-10 #2 remainder (post warmth/
  shade contrast) and #3 remainder (crown silhouettes) also wait on textures/meshes.

## Round 22 (bugs)
- Bug round on the R21 base (best 62.93). Exhaustive re-review with fresh eyes: ALL of Source/ (subsystem
  parse head, ResolveNumber, Tick/step machine, RunStep incl. input/press/hold/camera/shot, StartScenario/
  FinishScenario/NextScenarioOrExit, area builder parse/build/ISM/prism/env, GAS abilities, attribute
  clamps, character input/combo/debug numbers, game mode, 12 unit tests), all 6 scenario JSONs, the area
  JSON, both Python scripts, every screenshot of run 20261212-231359, and the console (only engine noise +
  the benign GAS GameplayCueNotifyPaths warning). known_red empty; no failing check; no ENGINE error.
  Ruled out: shot-fallback resolution (never fired in any log; harness viewport == 1280x720 == HighResShot),
  cross-scenario camera leak as an OBSERVABLE bug (level reload resets the PC - proportions.png verified a
  player-view shot), boolean-press path (pinned by Attack/Dash/KiCharge in gas_basics/walk_ring/walk_yard).
- The one genuine code defect found: the camera step takes camera ownership (bAutoManageActiveCameraTarget=
  false, view target on the spawned ScenarioCamera) and nothing gives it back - StartScenario merely nulled
  the TObjectPtr, leaving the actor alive and the PC hijacked; only the per-scenario OpenLevel masked it.
  Fix (Source/ only): UFSScenarioSubsystem::ReleaseCameraOwnership (public static - restores auto camera
  management, view target back on the pawn, destroys the camera; null-PC safe) called from StartScenario for
  every scenario; new unit test FS.Scenario.CameraOwnership (bare PC + pawn + camera in FScopedTestWorld,
  take ownership, release, assert restored).
- Proof: BUILD OK + UNIT 12/12 (loop/runs/build-20261212-234451); tools\test.ps1 -All 6/6 PASS
  (loop/runs/20261212-234534), VISUAL 62.93 == best (the fix must not change rendering). Opened all six
  shots: refcam.png elevated three-quarter - cabin+open porch left, deck centre, sand ring + stones right,
  pergola/climbing frame right, orchard top-right, fence/gate foreground with Manny at the gate;
  proportions.png Manny at human scale behind the gate fence, ring/pergola/deck mid; gas_basics.png two
  mannequins on the plain, one mid-swing on the other; smoke.png Manny running the sand ring, pergola left;
  walk_ring.png Manny standing on the ring among the posts; walk_chase.png Manny facing the yard with the
  garden bars and orchard ahead. No scenario added/extended: the fix is ownership hygiene with no observable
  change (R18 precedent - unit test pins the logic instead). FSTuning.h untouched -> no build-log entry.
- Next: S8 step (3) - FSAreaBuilder consumes the 4 T_* PNGs via M_FS_Textured MIDs through an area-JSON
  material->texture field (top-10 #1), then per-material A/B (cabin walls/roof first). No commit (loop policy).

## Round 23 (review)
- No game code changed. Build BUILD OK + UNIT 12/12 (loop/runs/build-20261212-234802);
  tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-234823), VISUAL 62.93 == best; known_red empty.
  console.txt has no ENGINE errors - only engine noise (TextureGraph serialize warning, MCP-plugin
  licence note, EditorDataStorageUI widget-registration warnings).
- Opened all screenshots + compare.png and looked: refcam.png - cabin left with open porch rail
  (lit floor visible through balusters), grey slab deck centre, sand ring lower-right ringed with
  close-set pale pebbles, chunky tan strike-posts, pergola/climbing frame right, garden rows mid,
  orchard lollipop rows upper-right, fence/gate foreground with Manny; proportions.png - Manny at
  human scale behind the tan gate fence, ring/pergola/deck mid; gas_basics.png - two mannequins on
  the plain, one mid-swing; smoke.png - Manny running the sand ring, pergola left; walk_ring.png -
  Manny standing on the ring among the posts; walk_chase.png - Manny facing the yard, garden rows
  (bright bars on tan soil) and orchard ahead.
- Score.json: worst cells bottom-centre-right 0.40 (deltaE 4.49), upper-left 0.39 (deltaE 1.96),
  bottom-centre-left 0.35, lower-centre-right 0.34 - all "colour close; shapes/layout differ":
  the palette plateau is confirmed; the delta is texture/silhouette/structure (S8).
- Wrote: fix_plan.md top-10 rewritten (round 23 review, 10 items, S8 steps 3-4 first: FSAreaBuilder
  consumes the 4 T_* PNGs via the area-JSON material->texture field, then per-material A/B starting
  with cabin walls/roof); needs-owner.md status line appended (refcam pitch + wing-chun restyle
  still awaiting owner; convergence sign-off is the owner's/runner's call). lessons.md is 83 lines
  (< 150 cap) with no stale or duplicate entries after a full pass - left untouched.
- No FSTuning.h change -> no build-log entry. Next: S8 step (3) - builder texture consumption, then
  step (4) per-material A/B (cabin walls/roof first). No commit (loop policy).

## Round 24 (build)
- Owner note 2026-12-13 step (1) / fix_plan S8 step (3): textures are now actually USED. Area-JSON materials
  take optional `texture` (PNG name, validated [A-Za-z0-9_]) + `tiling_cm`; FSAreaBuilder loads
  Content/Textures/<Name>.png at runtime into a transient sRGB, wrap-addressed UTexture2D with a full mip chain
  (box filter in linear light), instances /Game/Materials/M_FS_Textured with BaseTexture/TileSize/Roughness and
  Tint = color / mean(texture), so the JSON colour stays the calibrated mean. Missing texture or material ->
  warning + flat colour. New measure key object.<Name>.textured.
- Fixed M_FS_Textured (Content/Data/make_textured_material.py, regenerated headless): the triplanar weights were
  Normalize(|N|) (unit length, sum up to 1.41) -> now |N|^4 / sum(|N|^4) (sum 1, one projection dominates).
  Without this every 34 deg-yawed cabin face would render ~1.39x too bright and break the mean-preserving tint.
- Area: new wood_cabin (T_Wood, 200 cm tile = 25 cm boards) on Cabin_Body/Gable_R/Gable_L/Gable_Wall_R; shingle
  gets T_Shingle at 300 cm (A/B: 200 cm 62.83 busy/aliased, 300 cm 62.87).
- Proof: unit test FS.Area.TexturedMaterials (parse + bad-name/tiling rejection, tint maths, 1024^2 -> 11 mips +
  sRGB + wrap, builder binds the texture with a mean-preserving tint, missing PNG falls back to flat colour,
  .textured 1/0). BUILD OK + UNIT 13/13 (loop/runs/build-20261213-000935). area_refcam extended with 4 checks
  (Cabin_Body, Cabin_Gable_Wall_R, Cabin_Roof_L/R textured == 1; Deck measured 0). tools\test.ps1 -All 6/6 PASS
  (loop/runs/20261213-001108), VISUAL 62.87 (best 62.93, -0.06; worst cells unchanged 0.40/0.39/0.35/0.34).
- Looked: refcam/compare.png - the roof now carries brown staggered shingle rows instead of a flat tan slab, and
  the cabin walls show weathered horizontal plank boards with gaps and grain instead of a flat grey wall; a side-by-side
  crop vs the R23 render is clearly closer to the reference's weathered cabin. Still off: the ref walls are warm
  brown VERTICAL boards (ours cool-grey horizontal), and the chimney is a flat grey box vs ref fieldstone.
  proportions/walk_chase/smoke shots do not frame the cabin and look as before (Manny at scale, ring, posts, garden).
  No error lines from our code in the log; the only "Error" text is engine self-test noise (UnifiedErrorTest).
- No FSTuning.h change -> no build-log entry. Next: owner step (2) - download CC0 1k textures (Poly Haven /
  ambientCG), log in docs/ASSETS.md, A/B vs the procedural ones; then texture deck/fence/grass/ring/gravel/chimney.

## Round 25 (area)
- Owner note 2026-12-13 step (2) inside the area job: first REAL CC0 textures. Worst cell (bottom-centre-right,
  delta 0.405) is a flat olive lawn + flat beige sand ring vs the ref's patchy mown grass and trampled sand.
  Downloaded with curl from Poly Haven (CC0, no login): sparse_grass (Amal Kumar, 2 m scan) -> Content/Textures/
  T_GrassLawn.png and sand_01 (Rob Tuytel, 1.5 m scan) -> T_SandRing.png (1k JPG -> 1024 8-bit RGB PNG); both
  logged in docs/ASSETS.md. training_yard.py only: material grass/pasture -> T_GrassLawn @200 cm, sand ->
  T_SandRing @150 cm (real-world scan sizes); the builder's mean-preserving tint keeps the calibrated colours.
- A/B (area_refcam): 62.87 -> 62.95 (lawn) -> 62.99 (+ sand ring) -> 63.00 (+ pasture ground). New best (old 62.93).
  Worst cells after: bottom-centre-right 0.401, upper-left 0.390, bottom-centre-left 0.354, upper-centre-right 0.339.
- Proof: area_refcam extended with 4 checks (Yard_Lawn, Front_Lawn, Ground, SandRing textured == 1). tools\test.ps1
  -All 6/6 PASS (loop/runs/20261213-001623), VISUAL 63.0; proportions unchanged (door 203, rail top 125, fence post
  115, bag bottom 90, Manny 175.5). No C++ change.
- Looked: compare.png + a bottom-right crop vs the R24 render: the lawn now has fine blade grain and soft straw/green
  patches, the ring is patchy trampled sand instead of a flat disc - clearly closer to the ref. Mid-field crop: the
  pasture shows a subtle grain with no visible tile repeat. Ground-level shots (walk_ring, smoke, proportions,
  walk_chase, gas_basics) show real-looking grass with brown straw patches and sand with footprint-like mottling;
  Manny/props at the same scale as before. Still flat: fence/post wood, deck, bushes/tree spheres, chimney.
- Next: (4) rest - real CC0 cabin siding (vertical boards) + roof to replace procedural T_Wood/T_Shingle; then (5)
  deck/fence wood, gravel drive, chimney fieldstone; tree meshes.

## Round 26 (build)
- Owner note 2026-12-13 (textures are the job) overrides the SPRINT order: S8 step (4) rest - real CC0 cabin textures.
  Downloaded with curl (no login): Poly Haven dark_planks (Rob Tuytel, 2 m) -> Content/Textures/T_CabinSiding.png,
  rotated 90 deg so the boards run VERTICAL (the triplanar maps image v to world Z on walls); ambientCG
  RoofingTiles015A (CC0 asphalt shingle tabs, 2.9 m) -> T_RoofShingle.png. Both 1024 8-bit RGB, logged in docs/ASSETS.md.
- training_yard.py: wood_cabin -> T_CabinSiding @200 cm, shingle -> T_RoofShingle @290 cm (mean-preserving tint keeps
  the calibrated colours). A/B (area_refcam): baseline 63.00 -> siding 63.02 (alt weathered_plank_siding @157: 63.01)
  -> + roof 63.02 (flat). New best 63.02 (old 63.00). Worst cells unchanged (0.40 / 0.39 / 0.35 / 0.34).
- C++ (Source/FightingSpirit/FSTests.cpp): FS.Textures.TilingPngs now covers EVERY Content/Textures/T_*.png (was the
  4 procedural ones) and also requires 8-bit BGRA8 (FSAreaBuilder silently falls back to flat colour on 16-bit), and
  parses every Content/Data/Areas/*.json and fails if a material's "texture" names a PNG that does not exist (a typo
  also falls back silently). Proved: a planted 16-bit T_ZZProbe16.png and a "T_SandRingTypo" JSON edit both failed
  the test with clear messages (build-20261213-002307, UNIT 12/13); probes removed -> BUILD OK + UNIT 13/13
  (build-20261213-002343; "5 area materials reference a texture; 8 T_*.png checked").
- area_refcam extended: object.Cabin_Gable_R / Cabin_Gable_L / Cabin_SidePorch_Roof .textured == 1.
  tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-002422), VISUAL 63.02.
- Looked: cabin crop ref | R25 | R26 - the walls changed from horizontal procedural planks to weathered vertical boards
  with dark gaps and grain, clearly closer to the ref's board siding; still cooler/greyer than the ref's warm brown
  (lighting/shade, not the texture mean). Roof: barely different at refcam - the dominant stripes are the Roof_Course
  trim boxes; the new texture adds a fine tab grain instead of a second coarse stripe. gas_basics (cabin in the
  distance) shows the vertical siding at ground level; proportions/smoke/walk_ring/walk_chase do not frame the cabin
  and look as before (Manny at scale, ring, posts). No error lines in the run logs.
- No FSTuning.h change -> no build-log entry. Next: S8 (5) - real CC0 wood on deck / fence / porch (wood_deck,
  fence_wood, wood_porch), gravel drive (Poly Haven gravel_ground / ambientCG Gravel), chimney fieldstone (rock_wall
  / ambientCG Rocks), then tree meshes for the sphere crowns.

## Round 27 (area)
- Owner note 2026-12-13 (textures are the job) -> S8 step (5), aimed at the worst cell bottom-centre-right (near
  fence + posts + deck edge). Downloaded with curl (no login), logged in docs/ASSETS.md: Poly Haven
  weathered_brown_planks (1.8 m) -> T_DeckPlanks; old_planks_02 (2 m) -> T_FencePost (vertical grain) and T_FenceRail
  (rotated 90 deg so the grain runs along the rails). training_yard.py only: wood_deck (Deck, steps, Porch_Floor),
  fence_wood (posts), fence_rail (rails), wood_post (striking posts) get texture + tiling_cm; colours unchanged.
- A/B (area_refcam): baseline 63.02 -> raw-colour deck scan 63.03, BUT the deck top rendered as a blotchy blue-brown
  camouflage (the scan's grey/brown stains split under the warm mean-preserving tint) -> grey luminance 63.02 (still
  mottled) -> grey + high-pass (48 px blur removed) 63.02: clean warm-grey weathered boards with fine grain. Kept the
  high-pass one: the 0.01 is noise and the picture is clearly closer. Final 63.02 (== best). Worst cells unchanged
  (bottom-centre-right 0.40, upper-left 0.39, bottom-centre-left 0.35, upper-centre-right 0.34).
- Proof: area_refcam + 5 checks (Deck, Porch_Floor, Fence_Front_Post_1, Fence_Front_Rail_1_1, StrikePost_1
  textured == 1), all PASS. tools\build.ps1 BUILD OK + UNIT 13/13 (TilingPngs now checks 11 PNGs incl. the 3 new
  ones); tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-003034), VISUAL 63.02; proportions unchanged (door 203,
  rail 125, fence post 115, bag bottom 90, Manny 175.5).
- Looked: refcam deck zoom ref | R26 | R27 - deck went from flat grey with seam strips to grain-textured grey wood;
  the ref's fine board lines still only come from the Deck_Plank seam strips (2 px texture seams vanish in the mips
  at refcam distance). Fence at refcam: barely different (rails are 2-4 px). Ground level (proportions, walk_ring):
  rails show weathered grain along their length, posts and striking-post tops show vertical grain and knots - a clear
  step up from flat tan boxes. smoke/gas_basics/walk_chase look as before; no error lines.
- Next: S8 (5) rest - gravel drive (Poly Haven `gravel`/`gravel_floor`, pale warm), chimney fieldstone, porch/pergola
  wood + foot-post stumps (`wood_porch`/`wood_sun`/`wood`), then tree meshes for the sphere crowns.

## Round 28 (bugs -> textures per owner note)
- Job label was "bugs", but owner note 2026-12-13 says textures override round rotation regardless of label, and no
  known_red scenario / ENGINE error / failing check existed (suite 6/6, console clean). Continued S8 step (5):
  downloaded Poly Haven gravel (Dimitrios Savva, 2 m) -> T_GravelDrive and 
ock_wall (Charlotte Baglioni, 2 m)
  -> T_ChimneyStone (1k JPG -> 1024 8-bit RGB PNG, logged in docs/ASSETS.md); applied to materials gravel
  (GravelDrive) and ieldstone (Chimney, Chimney_Base), tiling 200 cm, colours unchanged (mean-preserving tint).
- GOTCHA: python Content/Data/Areas/training_yard.py only VERIFIES (prints reprojection); the JSON is written by
  python tools/gen_area.py Content/Data/Areas/training_yard.py. First test run pinned textured==0 on both objects
  because the JSON still had the old materials - regenerating fixed it. Poly Haven has no ieldstone id (404);
  
ock_wall is the owner-note pick.
- area_refcam + 2 pins (Chimney.textured, GravelDrive.textured == 1). tools\build.ps1 BUILD OK + UNIT 13/13
  (TilingPngs now checks 13 PNGs); tools\test.ps1 -All 6/6 PASS (loop/runs/20261213-003606), VISUAL 63.02 -> 63.10
  (new best); proportions unchanged (door 203, rail 125, fence post 115, bag bottom 90, Manny 175.6).
- Looked: chimney crop - the shaft/base now read as fieldstone masonry (stone clumps + mortar shading, warm-grey)
  vs the previous flat grey slab; gravel drive crop - fine aggregate grain instead of flat dark brown. compare.png:
  worst cells unchanged (bottom-centre-right 0.40, upper-left 0.39, bottom-centre-left 0.35, upper-centre-right
  0.34); the +0.08 came from the chimney (upper-left cell region) and the drive. gas_basics shows the stone chimney
  in the distance; walk_ring/proportions/smoke/walk_yard look as before (posts/fences/sand ring, Manny at scale);
  no error lines in console.txt.
- No FSTuning.h change -> no build-log entry. Next: S8 (5) rest - porch/pergola wood (wood_porch/wood_sun/wood incl.
  foot-post stumps), then free tree meshes for the sphere crowns.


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
