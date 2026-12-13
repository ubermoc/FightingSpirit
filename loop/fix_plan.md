# Fix plan
## Top-10 worst problems (round 5 review, 2026-12-12; most important first, each with a test idea)
1. Player placement is non-deterministic between runs, so shots and scores are noise. Three identical
   full-suite runs (loop/runs/20261212-193648 / -194104 / -194512) render the player at two different spots in
   refcam (one near the intended front-gate player_start, one at the stake row beside the deck); smoke's
   player.loc varies wildly between runs; meanwhile every screen.* measurement is identical and the Dummy_Ring
   Manny never moves. Consequence: VISUAL SCORE wobbles 59.36..59.47 on the same build and refcam diffs between
   runs can't drive layout work. Test: add `measure player.loc.x/y` at shot time in area_refcam, run it twice in
   fresh processes and diff the shots + logs; then bisect the spawn path (FSAreaBuilder placement, FSCharacter
   capsule initial overlap / root motion, controller possession timing).
2. Garden band ADDRESSED in R6 (build): plots shrunk to 900/1100 cm long with thin 45 cm rows on 100 cm
   spacing (soil bed only a hand-width around them), centres back-projected onto the reference garden band;
   screen.Garden_Bed_1/2 u/v checks added to area_refcam; score 59.47 -> 59.96 and upper-right left the worst
   list. REMAINDER: rows read as clean stripes vs the reference's dense crop texture (palette/texture, S3).
   Test: crop-compare the garden band, upper-centre-right cell 0.38.
3. Background crowns are round blobs and the hills grey spheres; the reference has a soft hazy tree line and
   layered hills (worst cells upper-left 0.40, upper-centre-left 0.36). PARTIALLY ADDRESSED in R7 (area): hills/
   foliage_far lifted to the reference's pale-haze tone and canopies lifted to lit olive, so colour now matches
   (deltaE 3.7-5.4, "colour close"); the smooth-sphere SILHOUETTE remains - flattening crowns did not help the
   scorer in R7 trials. Test: crop-compare the top strip; a texture/normal-map pass (S5) is the real fix.
4. Lighting is flatter and shadows darker than the reference's bright warm morning; grass olive vs the reference's
   fresher warm green (S3/S4 remainder). ADDRESSED in R7 (albedo half): patch-sampled render-vs-ref calibration
   fixed gravel (+25% too bright), lifted porch/deck/canopy/foliage, left the already-matching roof and mid-lawn
   alone; score 59.97 -> 61.47, all worst cells "colour close". Sun/fog untouched (tuned trade-off). REMAINDER:
   shadow softness is engine-side; texture detail (S3) still missing.
5. Cabin porch reads as a dark recess: Porch posts/rail/steps are invisible in the render although the Porch_*
   objects exist (16x16 posts too thin / too dark against the shaded wall). ADDRESSED in R7 (area): posts 24x24,
   new lighter wood_porch material; screen.Porch_Post_1 u/v checks added to area_refcam and green. Verify with a
   porch-region crop in the next review round.
6. Deck reads as a grey slab: no plank lines, steps barely visible; the reference deck is warm wood with visible
   boards and steps. Test: crop-compare the deck region; add plank striping and a warmer wood_deck albedo, and a
   screen.Deck_Steps.onscreen check if steps are added.
7. Fences read as thin lines: 14 cm posts and 8x10 cm rails vs the reference's chunkier split-rail.
   ADDRESSED in R9 (area): posts 14 -> 20 cm, rails 8x10 -> 14x16, fence reads as chunky split-rail in refcam;
   proportions fence-height check still 115 (110-120 green). Test: crop-compare the front fence band.
8. The sand ring contains a standing Manny mannequin (Dummy_Ring) that reads as an intruder in the reference
   composition, and the WingChunDummy prop is a bare cylinder with no arms/leg. ADDRESSED in R9 (area):
   Dummy_Ring moved out of the ring to the open field behind the cabin (-2200,-2600, yaw 45), outside the
   refcam fov - ring reads empty like the reference, pinned by screen.Dummy_Ring.onscreen==0 +
   dist.player.Dummy_Ring>1500 checks; the dummy stays a GAS target (gas_basics teleports to it, Health check
   passes). WingChunDummy already carries arms/leg posts in the generator. Owner question in needs-owner
   effectively resolved for refcam (dummy no longer in frame) - confirm at next owner pass.
9. Gravel drive lower-left is a flat pale plane: the drive rendered ~25% too bright (ref 134,125,116 vs render
   170,155,128) - albedo FIXED in R7 (0.216,0.2,0.194, bottom-left deltaE 12.7 -> within the <=7.7 worst band).
   REMAINING: stepping stones stop after the first few and the flower-bed edge of the reference is missing.
   Test: screen checks that the PathStone chain spreads v across the lower band; add stones / edging in the
   generator.
10. Pergola reads as a dark box: Pergola_Wall is a solid dark panel under sparse slats and the bench/table are
    unreadable; the reference pergola is an open posts-and-rafters structure. Test: crop-compare the pergola
    region; open/remove the wall, widen rafter spacing, lighten the wood.

Harness note (not top-10): the proportions scenario is measure-only and emits no screenshot, so the measured
props never get a visual review; add a shot step to it in a future round.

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
- [ ] S7 Talent trees per WS-D in docs/PLAN.md: `Content/Data/Talents/{physical,chi,general}.json` +
      `UFSTalentComponent` (points per level, tier gate 3x(tier-1) points in the same tree, nodes grant GAS abilities /
      infinite GEs / attribute mods, respec) + `FS.Talents.*` automation tests.

## Backlog / found problems
(round 5 review rewrote them as the Top-10 above; future review rounds replace that section)
