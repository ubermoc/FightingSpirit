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
