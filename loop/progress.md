# Progress (one entry per round, newest last; the runner keeps the last 40, older ones move to loop/archive/)
Each entry starts with `## Round <n> (<job>)`: what was done, what the screenshots / compare.png showed, the visual
score before/after if any, what is next.

## Round 0 (setup)
- Loop tooling created (tools/loop.ps1, test.ps1, build.ps1, score.py, critic.py, dashboard.py). Nothing built yet.
- Next: S1 in loop/fix_plan.md.

## Round 1 (area)
- Worst region at the start was upper-right (garden/pergola), with bottom-centre-right and bottom-right close behind:
  the whole render was ~4x too dark and the right half was in near-black shadow. Cause: a 14 deg sun puts only
  sin(14) ~ 0.24 of its lux on the ground, passes through thick atmosphere, and casts shadows ~4x object height
  (willows and trees covered the yard). Lit grass was (76,59,11) vs the reference's (124,113,67).
- training_yard.py ENV: sun_pitch -14 -> -32, sky_intensity 1.0 -> 1.5, exposure_ev 1.5 -> 0.6. Garden rows 50 -> 30 cm
  (they shaded each other). Orchard trees 340/270 -> 300/210 cm (their crowns shaded the garden).
- VISUAL SCORE 28.25 -> 46.2 (sun) -> 54.86 (exposure) -> 55.46 (garden/orchard). proportions passes (door 203,
  rail 95, fence 115, bag 90, ring 650, player 176). test.ps1 -All: 5/5 PASS.
- Screenshots: refcam now shows a sunlit yard with short shadows toward camera-right, like the reference. The grass is
  too yellow/olive compared with the reference's fresh green. The cabin walls read almost black, the reference's are
  grey-brown. The background tree crowns are big dark blobs. smoke.png: Manny under the A-frame, garden and orchard
  lit. walk_chase.png: Manny on an empty yellow-green plane with no props in view (camera faces away from the yard?).
- Next (area): upper-right is still the worst at 0.45 (the right of the pergola is still shaded, the soil strips are
  too red). Also top-left/upper-left: the reference has sky and light hills, the render has dark trees. Then grass
  hue (less yellow) and cabin wood brightness.

## Round 2 (build)
- S1 first testable part: new scenario key `screen.<Name>.<u|v|depth|onscreen>` (FSScenarioSubsystem): projects a
  named object's bounds centre through the current view (camera manager POV, horizontal fov, viewport aspect) to
  normalised screen coords. Pure helper `FFSScenario::ProjectToScreen` + unit test `FS.Scenario.ProjectToScreen`
  (axis point -> centre, fov edge -> u=1, behind -> rejected, SandRing/Cabin match training_yard.py project()).
- area_refcam now measures + checks 7 masses against boxes taken from the reference picks (cabin left-centre,
  deck centre, heavy bag, sand ring lower right, pergola right, gate + path stone foreground). In-engine values match
  the Python projection to 3 decimals (e.g. SandRing 0.776/0.784). Proved the check bites: a temp copy with the
  camera yawed 8 deg failed 8 checks (file removed afterwards).
- BUILD OK, UNIT 8/8, test.ps1 -All 5/5 PASS, VISUAL SCORE 55.46 (unchanged; the shot itself was not touched).
- compare.png: every big mass sits where the reference has it. Still wrong: the garden rows are huge and fill the
  centre-right band (the reference garden is further back and smaller), background crowns are big dark blobs where
  the reference has sky/hills (top-left), the cabin walls read near-black, the gravel drive is a flat grey slab.
- Next: S1 remaining (garden band screen check + move/shrink the garden), or area rounds on upper-right/top-left.

## Round 3 (area)
- Critic fixes applied in training_yard.py: sun lower + warmer (first try 18 deg read too dark with long
  foreground shadows: score 54.44; settled at 25 deg, intensity 10 -> 14, sky fill 1.5 -> 2.0, fog 0.006 -> 0.008
  pale); palette per critic - cabin wood grey-brown, roof darker brown shingle, chimney pale grey fieldstone with a
  wider base plinth, deck warmer, foliage/foliage_far/hills lifted for the haze fade, heavy bag 100 -> 110 cm
  (bottom still 90). The critic's #5f8f3a grass rendered "too green" vs the reference's olive ground (R >= G), so
  grass/pasture albedo was calibrated from the compare.png cell averages instead.
- Scenarios extended (contract 3b): area_refcam gained screen checks for Chimney (measured u 0.373 / v 0.448);
  proportions gained object.HeavyBag.height 100..125 (measured 110). Both pass.
- VISUAL SCORE 55.46 -> 54.44 (18 deg sun, too dark) -> 59.72 (25 deg + palette) -> 59.36 final (after de-saturating
  the grass; every worst cell now reads "colour close; shapes/layout differ"). test.ps1 -All: 5/5 PASS.
- Screenshots: refcam shows a sunlit olive yard, grey-brown cabin, pale chimney, hazy far tree line - tone now close
  to the reference, layout still off (garden rows too big/close in the centre-right band, round tree blobs vs the
  soft tree line, deck reads slab-like). smoke.png: Manny under the A-frame, the longer bag hangs at ~90 cm, garden
  and orchard lit. walk_chase.png: Manny on the empty plane with no props (known R1 camera issue).
- Next: S1 layout - screen-check + move/shrink the garden band, soften/flatten the background crowns, warm the deck,
  and point the walk_yard camera at the yard.
