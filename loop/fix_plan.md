# Fix plan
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
(review rounds rewrite this as the 10 worst problems, most important first, each with a concrete test idea)
