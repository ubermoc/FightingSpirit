# Fix plan
## S8 TEXTURES (owner asked 2026-12-12; do this BEFORE more colour tweaks, plateau at ~62 shows flat colour is spent)
OWNER CONSENT GIVEN 2026-12-12 FOR ANY FREE DOWNLOAD (see PROMPT.md rules + docs/ASSETS.md). Preferred order: (a) download free CC0 PBR textures (Poly Haven / ambientCG: wood planks, roof shingles, fieldstone, grass, gravel, sand, bark/foliage) and free tree/prop meshes; (b) fall back to PROCEDURAL textures with Python/PIL (scripts/gen_textures.py -> Content/Textures/*.png) where nothing suitable exists: wood grain + plank lines, brown shingle rows, fieldstone, grass blades/noise, gravel, sand, foliage speckle.
Steps, one per round: (1) tools/gen_textures.py writes 4 tiling PNGs (wood, shingle, grass, stone) with a unit test on size/tiling; (2) one editor-Python or commandlet run creates /Game/Materials/M_FS_Textured (texture param + tint, tiling by world scale) following skill unreal-python-assets; (3) FSAreaBuilder loads the PNGs and applies them via a material->texture field in the area JSON (data, not hard-coded); (4) apply to Cabin walls/roof first, then deck, grass; A/B on visual score and critic palette each time.
Also free: tree / bush / rock meshes (replace the sphere trees) and a skybox or HDRI for the hazy morning sky.
## Top-10 worst problems (round 11 review, 2026-12-12; most important first, each with a test idea)
1. (R12 CORRECTION + FIX) The hard shadow bands on the sand ring (worst scorer cell bottom-centre-right
   0.48, ssim 0.21) are cast by the three striking posts (StrikePost_1/2/3), NOT the pergola slats as
   originally attributed - slat shadows land ~300 cm past the ring. Fixed in R12: per-material
   `cast_shadow` engine flag + wood_post/rope_post materials with `cast_shadow: false`; the ring now
   renders clean sand with one soft diagonal shadow like the reference (score 61.95 -> 61.89, within
   floor). The cell still sits at 0.47 - the residual is silhouette/layout (S5 work), not shadow. Test:
   crop the ring region of compare.png in review; if bands return after any sun/geometry change, check
   which material lost its cast_shadow:false.
2. Background tree line and hills are smooth spheres / grey blobs against the reference's soft hazy tree
   line and layered pale hills (upper-left 0.40, ssim 0.27). deltaE is small (3.6) so colour is done; the
   silhouette and the dark grey-green horizon band are the delta (S5 work). Test: crop-compare the top
   strip; flatten/haze the hill band toward the reference's pale blue-grey and break crown silhouettes;
   A/B on score (R7 showed flattening alone did not help).
3. Orchard rows read as lollipop spheres (upper-centre-right 0.36): 4x10 identical ball crowns on sticks vs
   the reference's smaller, denser, darker fruit trees. Test: crop-compare the orchard band; shrink crowns
   and darken the orchard foliage material; A/B on score.
4. Deck reads as a pale grey-white slab: the Deck top renders near-white while the reference deck is warm
   mid-brown wood with visible plank lines and steps (lower-centre-right 0.34 partly). Test: patch-sample
   the deck-top RGB vs the reference; warm the wood_deck albedo and/or add thin plank-strip boxes; extend
   the screen.Deck check with a Deck_Steps u/v once steps read.
   (R14 PARTIAL: wood_deck warmed (0.56,0.5,0.42) -> (0.62,0.48,0.37) by per-channel ratio division - the
   lit top was cool-hued, not bright - and 6 thin deck_seam strips (0.3,0.23,0.16, 4 cm wide, proud 0.75 cm,
   collide=False) now run along the deck's long axis like the ref plank seams; 12 new area_refcam checks pin
   Deck_Steps_1/2 u/v + Deck_Plank_3. Score 62.04 -> 62.12. REMAINING: shaded deck faces / steps still render
   cool - that cast is the sky fill, a lighting call (global light changes cost score, R12), not albedo.)
5. Cabin porch is invisible and the walls read grey concrete with black window holes: Porch posts/rail
   exist but disappear against the shaded wall; the reference cabin is warm weathered wood with a readable
   porch (posts, rail, overhang). Test: crop-compare the porch region; lighten/thicken porch rail + posts
   or lift the wall albedo; verify with a porch crop in the next review.
   (R15 PARTIAL: the roof half of the cabin read is fixed - 24 shingle_seam strips (0.28,0.19,0.12,
   9 cm wide, +18 cm above the eave-ridge line so they clear the tilted slab's top face, collide=False)
   course both slopes like the ref; upper-left cell 0.40 -> 0.39, score 62.12 -> 62.17. The critic's
   45 deg gable was rejected: the eave/apex picks pin the 35 deg slope. REMAINING: the porch still does
   not read and the walls are still cool grey (this item stays open).)
6. Garden rows are high-contrast bright-green bars on bare tan soil; the reference garden is dense,
   multi-tone crop rows where soil is a thin line. Test: crop the garden band; narrow the soil bed further
   and vary row tones (crop/crop_blue cycle already exists - add a third tone or shrink the bed); A/B.
7. Chimney is a plain cold-grey slab standing off the gable; the reference chimney is warm fieldstone
   bonded into the cabin side. Test: crop-compare; warm the fieldstone albedo toward the sampled stone
   RGB; object.Chimney.width <= 140 check already pins the width.
8. Pergola reads as a closed grey box: Pergola_Wall is a solid dark panel and the bench/table are
   unreadable; the reference pergola is an open posts-and-rafters structure with a readable bench. Test:
   crop-compare; open/remove the wall, lighten the slat wood; A/B on score.
9. Gravel drive is a flat pale plane: the reference has a stepping-stone chain and a flower-bed edge
   running along the drive; the render stops the stones after the first few and has no edging. Test:
   screen checks that the PathStone chain spreads v across the lower band; add stones / bed edging in the
   generator.
10. proportions is measure-only and emits no screenshot, so the measured props (door, rail, fence, bag,
    ring) never get a visual review. Test: add a shot step to the proportions scenario and confirm the
    PNG is non-black (harness note carried since round 5).
    (R16 DONE: added a final {"shot": "proportions"} step to proportions.json; the spawn view now shows
    the measured props at human scale (gate/fence foreground, sand ring + stones centre, pergola + deck
    left, posts/plum stumps mid, bag bottom-centre) and the harness black-frame check guards the PNG
    every run. Proof: loop/runs/20261212-222844 (single run, 14/14 checks, PNG opened) and full suite
    20261212-222914 6/6 PASS, score 62.2.)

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
      attribute mods, respec) + `FS.Talents.*` automation tests.

## Backlog / found problems
(round 11 review rewrote them as the Top-10 above; future review rounds replace that section)