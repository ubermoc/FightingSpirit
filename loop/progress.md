# Progress (one entry per round, newest last; the runner keeps the last 40, older ones move to loop/archive/)
Each entry starts with `## Round <n> (<job>)`: what was done, what the screenshots / compare.png showed, the visual
score before/after if any, what is next.

## Round 6 (build)
- S1 first part (garden band), build round. Before: the garden was two giant soil slabs (1800x1120 and
  1700x1630 cm) carrying 80 cm thick, 30 cm tall bars on 170 cm spacing - bright yellow-green stripes on a bare
  tan slab that filled the centre-right band (upper-right 0.40 worst cell) while the reference shows small plots
  of thin low rows with grass between them. After: two small plots (900/1100 cm long, 5/6 rows of thin 45 cm
  rows on 100 cm spacing, 35/22 cm tall, centres back-projected from reference-band pixels (770,315)/(1120,340)),
  soil beds only a hand-width around the rows. Shadow rule kept: 35 cm / tan(25 deg) ~ 75 cm < 100 cm spacing.
- Scenario extended (contract 3b): area_refcam gained 8 screen.Garden_Bed_1/2 u/v checks against the reference
  garden band; measured u 0.573/0.416 and 0.833/0.449, identical to the Python projection to 1e-3.
- VISUAL SCORE 59.47 -> 59.87 (target run) -> 59.96 (full-suite run). upper-right left the worst list; worst now
  bottom-centre-right 0.45 (sand ring + Manny intruder), upper-left 0.40, upper-centre-right 0.38, bottom-left 0.35.
- Screenshots: refcam.png shows the garden as two subtle row patches in the reference band behind the back fence,
  below the orchard; no giant slab, grass reads between the plots. smoke.png unchanged (Manny under the A-frame,
  new rows visible at right). walk_chase.png unchanged framing, garden rows beyond the fence read as thin strips.
- BUILD OK, UNIT 8/8, tools\test.ps1 -All 5/5 PASS (run loop/runs/20261212-195542); no fatal/assert lines in
  console.txt (only engine startup profiler-dll warnings and the engine error-subsystem self-test logs).
- Note: AGENTS.md does not exist in this worktree (not in git history either); PROMPT.md + loop docs followed.
- Next: S1 remainder (crowns/hills blobby, upper-left 0.40) in an area round, or top-10 #1 determinism in a
  bugs round (the player-spawn swing makes refcam diffs noisy until fixed).

## Round 7 (area)
- S1/S3 area round, no C++. Before: VISUAL SCORE 59.97; worst cells bottom-centre-right 0.45 (ring/fence band),
  upper-left 0.40 (grey-blue hills, dark canopies), upper-centre-right 0.38 (giant smooth willow eggs, dark crops),
  bottom-left 0.35 (gravel drive rendered ~25% too bright vs the reference).
- Method: sampled matching patches in reference vs latest render (refcam.png resized to ref size) and calibrated
  albedo per channel from the sRGB ratio - not from the critic's guesses. Measurements overturned several critic
  ideas: roof and mid-lawn already matched (left alone); gravel was too bright AND too warm; porch/deck rendered
  ~2x darker than the reference because they sit in shadow (dedicated lighter materials, not global wood lifts);
  ref far hills are pale haze (152-165 sRGB) so hills/foliage_far were lifted toward grey; ref canopy is lit
  (86,96,47) so foliage/willow/crop were lifted.
- training_yard.py changes: gravel 0.337,0.303,0.237 -> 0.216,0.2,0.194; wood/wood_sun lifted, new wood_porch
  (0.52,0.4,0.28) on porch posts/beam/rails, wood_deck lifted; hills/foliage_far lifted toward haze;
  foliage/willow/crop/crop_blue lifted; stone_light lifted; Porch_Post_* 16x16 -> 24x24; willows 900 -> 720 cm;
  ring stones 30x(42,36,18) -> 40x(30,26,13) close-set. All EXPECT anchors and proportion dims untouched
  (reprojection mean 4.3 px unchanged; door 203, rail 95, fence post 115, ring 650, bag 110/90 all re-measured).
- A/B discipline (two iterations reverted by score, kept as comments in the .py): shrinking+darkening the three
  foreground bushes to match the ref's shaded shrubs cost hist/edges (61.56 -> 61.06) - reverted; larger warmer
  (46,40,20) ring stones looked closer to the ref pebbles in crops but scored 61.37 vs 61.56 - reverted.
  Same-config reruns differ (engine non-determinism, top-10 #1): pixel diffs up to 198/255 across the frame,
  so deltas <= 0.1 are noise; 0.3+ was treated as real.
- Scenario extended (contract 3b): area_refcam gained 8 checks - screen.Porch_Post_1.u/v in [0.07,0.14]x[0.53,0.61]
  and screen.Willow_1.u/v in [0.54,0.64]x[0.2,0.3] - pinning the new porch posts and shrunk willow crowns.
- VISUAL SCORE 59.97 -> 61.47 (full-suite run loop/runs/20261212-200958; best intermediate 61.56). color 0.87,
  hist 0.55, ssim 0.52. Worst cells all "colour close; shapes/layout differ" with deltaE <= 7.7: the remainder is
  primitive-vs-photo texture (smooth sphere canopies, no shingle/plank lines), not palette.
- Screenshots: refcam.png - porch posts now read as vertical rhythm on the cabin, deck is light warm planks,
  hills fade into pale haze, canopies are lit olive-green, gravel drive is a muted grey-brown, ring border is a
  close-set band of pale stones. smoke.png/walk_chase.png unchanged framing; gas_basics.png still shows the
  Dummy_Ring sparring on the sand ring (kept: gas_basics checks its Health attr).
- tools\test.ps1 -All 5/5 PASS; proportions PASS (player 175.9, door 203, rail 95, fence 115, bag min_z 90 /
  h 110, ring 650). No commit (loop policy).
- Next: top-10 #1 determinism in a bugs round (refcam diffs still carry engine noise), then S1 remainder:
  crown/hill silhouette texture and deck plank lines need texture/material work (S3/S5), pergola still a dark box.

## Round 8 (build)
- S1 first part, build round: top-10 #1 determinism. Before: the engine spawned the pawn at two spots
  across runs - majority near the world origin at the deck's right corner, occasional at the intended
  player_start by the gate - so refcam diffs (11-31% of frame) and the score were noise (R5: 59.36..59.47
  on one build). Diagnosis: pixel-diffed the three R5 refcam shots (strong diffs confined to the player
  region), projected player_start and the origin back to pixels to name the two clusters, and confirmed
  the deck-side figure is the player (Dummy_Ring projects elsewhere). game.log carries no PlayerStart/
  RestartPlayer lines, so the engine discovery path is unlogged and the fix must not depend on it.
- Fix (two layers, neither relies on the engine quirk): AFSAreaBuilder stores the spawned APlayerStart
  (spawned only when the area defines player_start, via new FFSAreaDef::bHasPlayerStart); AFSGameMode::
  ChoosePlayerStart_Implementation returns it; UFSScenarioSubsystem::SnapPlayerToAreaStart places the
  possessed pawn at PlayerStartPos + (0,0,capsuleHalfHeight+2) with the area yaw, velocity zeroed and
  control-rotation yaw set - the teleport step's recipe - once at WaitingForPawn->Warmup, before any
  steps. Shared FFSAreaDef::GetPlayerSpawnTransform so the builder marker and the snap always agree.
- Proof: new FS.Player.DeterministicSpawn unit test (parse flag, spawn transform, shipped training_yard
  values, marker == snap position); area_refcam gained player.loc.x/y measures + 4 loose checks
  (contract 3b); two fresh-process refcam runs (loop/runs/r8-det-a / -b): snap log identical, player.loc
  exactly (-338.2, -342.3) in both, all 52 measures identical, screenshots pixel-identical (max channel
  diff 2/255, 0 px > 30) where R5 identical-config runs differed by 11-31% of frame. smoke's walk now
  always starts at the gate.
- VISUAL SCORE 61.47 (full-suite run loop/runs/20261212-202704; equals the previous full-suite best,
  best intermediate 61.56 - ratchet held, delta 0.0). Worst cells unchanged: bottom-centre-right 0.44,
  upper-left 0.40, upper-centre-right/left 0.34, all "colour close; shapes/layout differ" - the remainder
  is texture/shape work (S3/S5), not noise.
- Screenshots: refcam.png shows the player mannequin standing at the gate beside the stepping stones
  (the intended player_start), Dummy_Ring still on the sand ring; cabin/deck/garden/pergola/ring read
  as in R7. smoke.png unchanged framing with Manny walking from the gate.
- BUILD OK, UNIT 9/9, tools\test.ps1 -All 5/5 PASS (proportions: player 175.6, door 203, rail 95,
  fence 115, bag min_z 90 / h 110, ring 650). No commit (loop policy).
- Next: S1/S3 remainder in an area round (deck plank lines, pergola open structure, fence thickness) or
  S5 background texture work; refcam diffs can now drive layout work because runs are identical.

## Round 9 (area)
- Area round on the deterministic R8 base: worst-region work in `Content/Data/Areas/training_yard.py` only
  (plus scenario pins). BUILD OK first (loop/runs/build-20261212-203036, UNIT 9/9); reprojection unchanged
  (mean 4.3 px) after every edit.
- Palette-from-measurement pass (patch means, ref vs R8 render): wood (0.38,0.33,0.27) -> (0.46,0.38,0.29)
  (shaded porch patch rendered (53,57,55) vs ref (63,45,29)); wood_deck -> (0.56,0.5,0.42) (deck rendered
  (94,111,124) vs ref (136,134,132)); fieldstone -> (0.42,0.39,0.34) (chimney rendered (56,67,70) cool vs
  ref (73,68,59)); hills/foliage_far lifted toward the pale haze band (top strip rendered (170,179,184) vs
  ref (237,238,239)). Roof and sand untouched (patches already matched: ratio 0.96/0.98).
- Shape/layout: chimney slimmed to a stone column (base 160x115 -> 135x100, shaft 135x95 -> 105x85, cap
  155x110 -> 125x95); striking posts 24 -> 30 cm shafts + 36 cm wrap and plum stumps 22 -> 26 cm (critic's
  chunky wrapped posts); split-rail fences 14 -> 20 cm posts, 8x10 -> 14x16 rails (top-10 #7); the three
  right-edge bushes near the sand ring gained satellite mounds (leafy-cluster silhouette). Dummy_Ring moved
  out of the sand ring (critic: stray mannequin) to (-2200,-2600, yaw 45) in the open field behind the
  cabin - outside the refcam fov (camera bearing -76 deg vs 25.5 deg half-fov) so the ring reads empty like
  the reference, while staying a hittable GAS target (gas_basics teleports updated to (-2320,-2600), its
  Health-attr check passes).
- A/B discipline (reverts kept as comments in the .py): clustering the big foreground tree crowns improved
  upper-left 0.402 -> 0.375 but cost ~0.2 global via satellite shadows (61.95 -> 61.69) - reverted; a
  warmer stone_light matched the ring-stone patch (191,169,135 vs 195,157,117) but also slipped global -
  reverted. The bush cluster alone scored +0.08 and stayed.
- Scenario extended (contract 3b): area_refcam gained 5 checks - screen.Dummy_Ring.onscreen==0,
  dist.player.Dummy_Ring>1500, object.StrikePost_1.width>=28, object.Fence_Front_Post_1.width>=18,
  object.Chimney.width<=140 (the last calibrated from the measured render: a yaw-rotated box's world AABB
  mixes local extents, 105 cm shaft measures 134.6).
- VISUAL SCORE 61.47 -> 61.95 (full-suite run loop/runs/20261212-204219; ratchet best beaten by +0.48,
  floor 60.47 held). Worst cells: bottom-centre-right 0.44 -> 0.48 (removing the mannequin cost the cell's
  edge energy the scorer liked - global still rose), upper-left 0.40, upper-centre-right 0.36,
  lower-centre-right 0.34, all "colour close; shapes/layout differ".
- Screenshots: refcam.png shows the empty sand ring, chunky split-rail, slim chimney, clustered right-edge
  shrubs and the player at the gate; the pergola slat shadows still stripe the ring (residual, worst cell).
  gas_basics.png unaffected (dummy hittable at the new spot).
- tools\test.ps1 -All 5/5 PASS; proportions PASS (player 175.6, door 203, rail 95, fence 115, bag min_z 90 /
  h 110, ring 650). No commit (loop policy).
- Next: S1 remainder - kill the pergola shadow bands on the ring (sun yaw vs pergola geometry), deck plank
  lines, pergola open structure; S3/S5 texture work for crowns/hills; owner pass on the Dummy_Ring move.

## Round 10 (bugs)
- Bug round on the R9 base. BUILD OK first (loop/runs/build-20261212-204523, UNIT 9/9); no C++ changed, so
  no new unit test and no build-log entry (FSTuning.h untouched).
- Bug found and fixed: the 40 sand-ring pebbles (RingStone_*) were the only decorative trim in the yard with
  collide=true (SandRing, PathStone, garden rows, crowns are all collide=False). The walking player was
  physically shoved up on them at the south stone line: loc.z spiked 92.15 -> 96.86 and the pose/bounds-based
  player.height collapsed 175.6 -> 157.4 on the contact frame. This is the residual source of smoke's
  run-dependent player.height (163.2 / 161.2 / 157.4 across runs vs 175.59 idle) - a measurement landing on
  the stone transient vs clear of it - i.e. an invisible stumble block corrupting every walk-path measure.
  Fix: RingStone collide=False in Content/Data/Areas/training_yard.py, JSON regenerated
  (python tools/gen_area.py; reprojection unchanged, mean 4.3 px). Rendering is untouched.
- Proof scenario: new Content/Data/Scenarios/walk_ring.json - same 1.5 s walk as smoke onto the stone line,
  then 0.3 s through the ring; checks player.height >= 160 and player.loc.z <= 94 at both samples, then
  measures loc/height and shoots. Red-validated twice with the fix reverted (deterministic: walkheight
  157.36 < 160, walkz 96.86 > 94 in loop/runs/20261212-205456 and -205655), green with the fix
  (loop/runs/20261212-205624 and the full suite).
- Calibration note: a moving player's mesh-bounds height reads ~164 (walk lean), not the ~175.6 idle value -
  thresholds are set from measured walk samples (160), not the standing number. After the fix, smoke's
  player.height is stable at 164.03 instead of wobbling 157-163.
- Screenshots: walk_ring.png shows the player standing full-height (175.65) on the sand disc after walking
  through the pebble border - stones still ring the sand exactly as before, pergola slats left, bushes right,
  long player shadow on the sand; refcam/gas_basics unaffected.
- tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-205725); VISUAL SCORE 61.95 (best held, floor 60.95 met);
  proportions PASS (player 175.6, door 203, rail 95, fence 115, bag min_z 90 / h 110, ring 650). No commit
  (loop policy).
- Next: S1 remainder - pergola shadow bands on the ring, deck plank lines; S3/S5 texture work for crowns/hills.

## Round 11 (review)
- Review round on the R10 base. Starting point green: tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-210019); tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-210048); console.txt has no
  ENGINE error lines (only UE's own UnifiedErrorTest self-log and benign profiler-dll notices). No game code changed.
- VISUAL SCORE 61.95 (best held exactly; fresh run pixel-identical to R10 - the R8 determinism fix holds).
  Worst cells unchanged: bottom-centre-right 0.48 (pergola slat shadow bands stripe the sand ring), upper-left 0.40
  (smooth-sphere crowns / grey hill blobs vs the ref's hazy tree line), upper-centre-right 0.36 (lollipop orchard),
  lower-centre-right 0.34. proportions PASS (player 175.59, door 203, rail 95, fence 115, bag min_z 90 / h 110,
  ring 650); smoke player.height stable 164.03; walk_ring full-height 175.65 on the ring.
- Screenshots opened and looked at: refcam.png - grey cabin with black window holes, near-white deck slab, plain
  grey chimney, striped ring shadows, lollipop orchard, dark grey horizon band, sparse bright garden bars on bare
  soil, flat gravel with few stepping stones, closed grey pergola box; smoke.png - clean sky, player mid-run on the
  ring, pergola left; gas_basics.png - player + dummy standing on a featureless plain behind the cabin (dummy offscreen
  from refcam by design, but the GAS shot is barren); walk_ring.png - player full-height on clean sand, slat shadows
  on the grass left; walk_chase.png - orchard + garden rows read as bars-on-soil from ground level.
- (a) fix_plan.md top rewritten as the round-11 Top-10 (pergola shadow bands first, then tree/hill silhouette,
  orchard, deck slab, porch, garden contrast, chimney, pergola box, gravel drive, proportions-no-shot); SPRINT left
  untouched for the next build round (S1 remainder).
  (b) lessons.md compacted to 52 lines (merged the two determinism entries, dropped the stale noise-policy half,
  kept every still-true gotcha; added two R11 lessons: "colour close" hints mean silhouette/texture work not
  albedo, and check worst-cell crops for slat shadow bands before moving objects).
  (c) needs-owner.md: marked the R5 determinism question resolved, noted the refcam-pitch question still open and
  the Dummy_Ring restyle awaiting owner confirmation; no new judgement calls.
- Next: S1 remainder per the new Top-10 - kill the pergola slat shadow bands on the ring first (sun yaw vs slat
  geometry), then deck plank lines / porch read; S3/S5 texture work for crowns/hills/orchard.

## Round 12 (build)
- Build round on the R11 base. Starting point green: tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-210528); git clean at HEAD 7eecaf5; baseline VISUAL SCORE 61.95
  (loop/runs/20261212-210048, worst cell bottom-centre-right 0.4832).
- Top-10 #1 attribution CORRECTED: pixel back-projection + ray-march of the band pixels on the sand ring
  proves the casters are the three striking posts (StrikePost_1/2/3), not the pergola slats - the slat
  shadows land ~300 cm past the ring bbox (only Pergola_Slat_1 grazes it by 0.014). The reference crop
  shows the posts casting only short soft shadows on the grass; our render threw three long hard bands
  (band/lit contrast ~0.55 vs the ref's ~0.85). fix_plan top-10 #1 rewritten accordingly.
- Data-side levers exhausted before touching the engine: post positions/heights are pinned (reprojection
  picks + object.StrikePost_1.width >= 28 check); sky_intensity 2.0 -> 3.0 A/B fell to 60.26 with the
  band cell barely moving and two cells flipping "render too bright" -> REVERTED (comment kept in ENV);
  a segment-vs-disc yaw sweep (temp script) showed at yaw 135 all three post shadows hit the ring and
  every ring-clearing yaw is >= 63 deg away (yaw ~198+ or ~0) - a global lighting flip, not a nudge.
- Fix landed: per-material shadow control. Engine: FFSAreaMaterial gained `CastShadow` (default true so
  every existing area is unchanged), parsed from the `cast_shadow` JSON key, applied with
  `SetCastShadow` at the ISM, static-mesh and procedural-mesh spawn sites in FSAreaBuilder.cpp
  (first build failed: `SetCastShadows` plural is the light API; fixed to singular). Data: new
  wood_post / rope_post materials = exact wood_sun / rope albedo+roughness plus cast_shadow:false;
  the three StrikePosts switched to them; JSON regenerated (reprojection unchanged, mean 4.3 px).
  gen_area.py passes materials through verbatim, so the frozen tool needed no change.
- Proof: opened the ring crop of the new refcam render - the three hard parallel bands are GONE; the
  sand is clean uniform sand with one soft diagonal shadow from the off-frame cabin gable, matching the
  reference's clean-ring-with-one-soft-shadow look. Posts look identical (same albedo/roughness, same
  size/pos). VISUAL SCORE 61.95 -> 61.89 (floor 60.95 met; runs are pixel-identical so the -0.06 is
  real), worst cell 0.4832 -> 0.47. tools\test.ps1 -All 6/6 PASS + UNIT 9/9
  (loop/runs/20261212-213216); proportions PASS (player 175.6, door 203, rail 95, fence 115, bag
  min_z 90 / h 110, ring 650). No build-log entry needed (FSTuning.h untouched). No commit (loop policy).
- Next: S1 remainder - deck plank lines / porch read (top-10 #4/#5), pergola open structure (#8);
  S3/S5 texture work for crowns/hills/orchard (#2/#3).
## Round 13 (area)
- Area round on the R12 base. Starting point green: tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-213540); baseline VISUAL SCORE 61.89, both target scenarios PASS
  (loop/runs/20261212-213613). Cropped and analysed the 4 worst cells side by side with the reference:
  bottom-centre-right (0.47) had three giant bright smooth ellipsoid bushes on the near side of the front
  fence where the reference has open mown grass with yellow flowers and ONE dark leafy clump on the fence
  line; every fence line rendered cool grey vs the reference's warm weathered brown split-rail.
- Fixed in Content/Data/Areas/training_yard.py only (generator + regenerated JSON, 412 objects, 34
  materials, reprojection mean 4.3 px unchanged):
  1. Bush clump: deleted the three stray foreground entries ((580,690)/(650,715)/(740,745)); the clump is
     now two overlapping ~1 m spheres at back-projected px (610,668)/(648,680) with tops at row ~610-620,
     sitting on the fence line like the reference clump. New material "bush" = (0.13,0.18,0.03) dark
     yellow-green: "foliage" renders the clump area (186,188,101) too bright and "foliage_dark" has B~G so
     it renders teal-blue; the reference clump is G >> B (lit ~(140,150,80), shaded ~(60,70,25)).
  2. Fence wood: new material "fence_wood" = (0.44,0.32,0.2) roughness 0.9 on every build_fence_line
     post+rail (was the desaturated shared "wood" (0.46,0.38,0.29) which renders cool grey against the
     reference's warm rails ~(170,150,110)-(220,200,170)). Cabin/porch/gable keep "wood" untouched.
- A/B trail (runs are pixel-deterministic): 2-sphere clump + fence_wood with foliage_dark -> 62.05;
  same with "bush" (0.16,0.21,0.05) -> 62.05; 3-lobe ragged clump (wpx 45) + darker bush -> 61.96
  (lobes cost 0.09 - REVERTED); 2-sphere wpx 55 + darker bush -> 62.00; final 2-sphere wpx 60 + bush
  (0.13,0.18,0.03) -> 62.04 = NEW BEST (previous best 61.95, baseline 61.89, floor 60.95). Worst cell
  bottom-centre-right 0.47 -> 0.46 (residual is now the lollipop orchard/backdrop silhouettes, S5 work);
  bottom-centre-left 0.36 -> 0.35. Visual check: fg_zoom crop of the final render shows dark leafy-green
  spheres on the warm-brown fence line, matching the reference's clump placement and tone.
- Proof: extended Content/Data/Scenarios/area_refcam.json with 7 checks pinning the clump -
  screen.Bush_17.u in [0.40,0.52] (ref clump u~0.45), screen.Bush_17.v in [0.74,0.92] (on the fence
  line, not floating), screen.Bush_18.onscreen == 1 (two-lobe clump), object.Bush_17.height in [90,115]
  (~1 m ref shrub, under the rails). Measured u/v/heights match the generator's own projection to <1e-3.
- tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-214541); tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-214604); proportions PASS (player 175.5, door 203, rail 95, fence 115,
  bag min_z 90 / h 110, ring 650). No C++ touched, no build-log entry. No commit (loop policy).
- Next: S1 remainder - deck plank lines / porch read (top-10 #4/#5), pergola open structure (#8);
  S3/S5 texture work for crowns/hills/orchard (#2/#3); top-10 #9 gravel drive edging.
## Round 14 (build)
- Build round on the R13 base. Starting point green: tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-214913); baseline VISUAL SCORE 62.04 (loop/runs/20261212-214541),
  known_red empty. Job = S1 remainder, top-10 #4: the deck reads as a pale grey-white slab while the
  reference deck is warm mid-brown wood with visible plank lines and steps.
- Patch-sampled the deck region (loop/runs/r14-deck-sample.py) and cropped both images 3x: the lit deck
  top rendered (133,143,145) vs ref (137,135,132) - brightness was already right, the HUE was too cool;
  the shaded left (98,113,117) vs (94,93,90) and the front face/steps were cooler still. The ref deck top
  shows fine dark plank seams running along the deck's long axis; our top was a smooth cool slab.
- Fixed in Content/Data/Areas/training_yard.py only (generator + regenerated JSON, 411 objects, 35
  materials, reprojection mean 4.3 px unchanged):
  1. wood_deck albedo (0.56,0.5,0.42) -> (0.62,0.48,0.37): divided by the measured per-channel
     render/ref ratio (~0.93,1.05,1.10) so the lit top lands warm like the ref planks - now
     (135,136,134) vs ref (137,135,132), and the mid/shadowed patches moved toward the ref too.
  2. New deck_seam material (0.3,0.23,0.16) roughness 0.9 (wood_dark is too black/green for 2 px trim)
     and six Deck_Plank_i strips (494 x 4 x 1.5 cm, top 0.75 cm proud of the z=40 deck top,
     collide=False per the R10 lesson) running along the deck's long axis (local x, parallel to the
     Front->R edge) = the ref's plank seams, ~2 px at refcam distance.
- A/B trail (runs are pixel-deterministic): albedo only -> 62.09; + strong 5 cm near-black seams ->
  62.04 (seams too heavy, REVERTED); + soft 4 cm warm seams -> 62.12 = NEW BEST (previous best 62.04).
  Worst cells unchanged: bottom-centre-right 0.46, upper-left 0.40, upper-centre-right 0.36,
  bottom-centre-left 0.35 - all "colour close; shapes/layout differ" (S5 silhouette work).
- Proof: extended Content/Data/Scenarios/area_refcam.json with 12 checks pinning the deck steps and
  planks - screen.Deck_Steps_1.u in [0.436,0.456] / v in [0.683,0.703], Deck_Steps_2.u in [0.557,0.577] /
  v in [0.666,0.686], Deck_Plank_3.onscreen == 1 and u in [0.48,0.50]. Measured values match the
  generator's own projection to <1e-3. Opened compare.png + the 3x deck crop of the final render: the
  deck top now reads as warm planked wood with visible seams, the steps sit in the warm wood, matching
  the reference deck region; nothing else in the frame changed.
- tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-215500); tools\build.ps1 BUILD OK + UNIT 9/9
  (loop/runs/build-20261212-215534); proportions PASS (player 175.6, door 203, rail 95, fence 115,
  bag min_z 90 / h 110, ring 650). FSTuning.h untouched, so no build-log entry. No commit (loop policy).
- Next: S1 remainder - porch read (top-10 #5), pergola open structure (#8); shaded deck faces/steps
  still render cool (sky-fill cast, a lighting call per R12); S3/S5 crown/hill/orchard texture work.

## Round 15 (area)
- Area round on the R14 base (best 62.12). Job = critic fix #1 restricted to a proven lever: the cabin
  roof reads as a flat tan slab while the reference front/back slopes are weathered brown shingle with
  horizontal course lines. Targeted worst cell #2 upper-left (delta 0.40). The critic's ~45 deg gable
  pitch was NOT taken: the eave (z=230) / apex (z=540) reprojection picks pin the 35 deg slope, and a
  steeper gable would move both off the reference pixels (fix_plan S1 note).
- Change (Content/Data/Areas/training_yard.py only): new shingle_seam material
  (0.28,0.19,0.12, roughness 0.9) and 24 thin course strips - 12 per slope, 9 cm wide x 4 cm proud,
  pitched with the slab, standing +18 cm above the eave-ridge line so they clear the visible top face
  of the 14 cm slab (centreline is already +8; the tilted 7 cm half-thickness adds ~5.8), collide=False
  per the R10 lesson. No geometry/pick/material-shingle changes; reprojection mean 4.3 px unchanged.
- A/B trail (pixel-deterministic): +3 cm strips buried (62.09, invisible); +10 buried (62.09); +18
  visible with 0.24 dark seams -> 62.15; seams lightened to 0.28 -> 62.17 = NEW BEST; 0.31 -> 62.16
  (reverted to 0.28). Upper-left worst cell 0.40 -> 0.39; other cells unchanged.
- Proof: extended Content/Data/Scenarios/area_refcam.json with 7 R15 checks - Roof_Course_F6 u in
  [0.191,0.231] / v in [0.412,0.452], Roof_Course_F12 u >= 0.239 / v >= 0.316, Roof_Course_F1.onscreen
  == 1 - bounds set from the generator's own projection (+-0.02). Opened compare.png and a 2x roof crop
  of the final render: both slopes now read coursed like the reference; nothing else changed.
- tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-220856); area_refcam+proportions rerun
  (loop/runs/20261212-220834, score 62.17, proportions PASS: door 203, rail 95, fence 115, bag min_z
  90 / h 110, ring 650); tools\build.ps1 BUILD OK + UNIT 9/9 (loop/runs/build-20261212-220922).
  FSTuning.h untouched, so no build-log entry. No commit (loop policy).
- Next: S1 remainder - porch read (top-10 #5), pergola open structure (#8); orchard crowns (top-10 #3);
  ring-stone warmth in bottom-centre-right must be re-tried cautiously (R9 rolled back warmer stones).

## Round 16 (bugs)
- Bug round on the R15 base (best 62.17). Exhaustive re-review of ALL of Source/ (subsystem step
  machine/shot/result path, area builder parse/build/prism, GAS abilities, attribute clamps, character
  input/combo/debug numbers, game mode, all 9 tests) and all 6 scenario JSONs + check margins of the
  last run found no functional bug; the only real defect left on the plan was top-10 #10, carried since
  round 5: proportions is measure-only and emits no screenshot, so the props it pins (door 203, rail 95,
  fence 115, bag 90/110, ring 650) never get a visual review - a prop could regress invisible or
  mis-scaled with every check still green. Competing latent candidate checked and ruled out: the
  FScreenshotRequest shot fallback would capture at viewport res instead of 1280x720, but grep of every
  run log shows the fallback has never fired, so it stays theoretical.
- Fix (Content/Data/Scenarios/proportions.json only): final {"shot": "proportions"} step added; the
  harness black-frame check (test.ps1) now guards the PNG. The spawn view shows the measured props at
  human scale: gate/fence foreground, sand ring + stones centre, pergola + deck left, striking posts /
  plum stumps mid, heavy bag bottom-centre. No C++ change -> no new unit test; FSTuning.h untouched ->
  no build-log entry.
- Proof: single run loop/runs/20261212-222844 (14/14 checks PASS, proportions.png 992 KB, opened and
  reviewed); tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-222914), VISUAL SCORE 62.2 (best 62.17,
  no drop); tools\build.ps1 BUILD OK + UNIT 9/9 (loop/runs/build-20261212-222947). No commit (loop
  policy).
- Next: top-10 #5 porch read and #8 pergola open structure (area rounds); S3/S5 crown/hill/orchard
  texture work.

## Round 17 (review)
- No game code changed. tools\build.ps1 BUILD OK + UNIT 9/9 (loop/runs/build-20261212-223201);
  tools\test.ps1 -All 6/6 PASS (loop/runs/20261212-223221), VISUAL SCORE 62.2 (best 62.17, no drop);
  known_red.txt empty - nothing red. FSTuning.h untouched, so no build-log entry.
- Opened every screenshot: refcam.png (composition matches; all four worst cells silhouette/texture, not
  colour), compare.png, proportions.png (props read at Manny scale; pink blob bottom-centre is the porch
  flower pot - intended), smoke.png (Manny runs the ring), walk_ring.png (stands on the stone line),
  walk_chase.png (garden bars + orchard lollipops unmistakable at eye level), gas_basics.png (GAS test
  mannequins on the plain - fine).
- Rewrote the top of loop/fix_plan.md as the new R17 top-10: #1 flat-colour plateau -> start S8 textures;
  #2 bottom-centre-right post/ring silhouette; #3 porch+crowns+chimney; #4 orchard; #5 deck+gravel drive;
  #6 pergola box; #7 garden bars; #8 fence/gate solid slabs; #9 sphere vegetation vs free meshes;
  #10 hill horizon band. Closed items (R12/R14/R15/R16 fixes) noted as done.
- lessons.md stays at 59 lines (<= 150); added one lesson: plateau + deltaE <= 6.2 across worst cells means
  the albedo game is over, move to silhouette/texture (S8).
- needs-owner.md: no new judgement calls; the two open questions (refcam pitch contract, wing-chun dummy
  restyle) got a dated status line.
- Next: S8 step (1) - gen_textures.py + 4 tiling PNGs + unit test (top-10 #1). No commit (loop policy).

## Round 18 (build)
- S8 step (1): the procedural texture generator. tools/ is frozen, so the generator lives at
  Content/Data/gen_textures.py (deterministic, fixed seeds, PIL+numpy): four seamless 1024x1024 sRGB albedo
  PNGs into Content/Textures/ - T_Wood (plank bands + horizontal grain), T_Shingle (staggered half-drop rows,
  smooth lip shadow), T_Grass (mottled turf + 9000 wrapped blade strokes), T_Stone (toroidal fieldstone
  voronoi + mortar joints). Looked at all four: wood reads as planked boards, shingle as staggered seams,
  grass as turf, stone as clean cells (first stone pass had sliver cells from near-duplicate centers; fixed
  with a 110 cm min toroidal spacing).
- Tiling gotcha found the hard way: structurally periodic patterns still fail a wrap-seam check when hard
  features (plank gap, shingle notches) land exactly at phase 0 - shingle col wrap was 27.4 vs adjacent 0.0
  with a "correct" periodic pattern. Fix: phase-shift every hard feature off the tile edge; all four now wrap
  <= 4.3 vs tol 15.
- New unit test FS.Textures.TilingPngs (FSTests.cpp): FImageUtils::LoadImage each PNG (Engine module was
  already a dependency), check 1024x1024, wrap seam (col W-1 vs 0, row H-1 vs 0) <= max(15, 4x max adjacent
  row/col diff), std > 5 (non-flat). Pixels read via FImage::RawData - FImageView::GetPixelPointer /
  ERawImageFormat::GetBytesPerPixel are IMAGECORE_API but not linked into game modules (LNK2019).
  BUILD OK, UNIT 10/10 (loop/runs/build-20261212-224654).
- test.ps1 -All: 6/6 PASS, VISUAL SCORE 62.2 (best 62.17, rendering untouched so unchanged). No scenario
  added/extended this round: step (1) ships no rendering change and nothing in-game reads the PNGs yet;
  the scenario proof comes with S8 steps 3/4 when the builder consumes them. compare.png unchanged - same
  four worst cells, "colour close; shapes/layout differ" (flat colour waiting on textures, as R17 predicted).
- Next: S8 step (2) - M_FS_Textured (texture param + tint, tiling by world scale) via editor Python.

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
