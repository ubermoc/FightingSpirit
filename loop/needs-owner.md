# Needs owner (judgement calls only the owner can make)
Agents append one dated line per question: what you need decided, the options, and what you did meanwhile.
The runner also appends flaky-scenario quarantine notes and convergence sign-off requests here.
- 2026-12-12 (round 5 review): refcam pitch. docs/DESIGN.md asks for a 25-30 deg down view; the generator's refcam uses -13 deg because the training-yard photo's geometry wins for the score. Decide which contract the refcam follows. Meanwhile: keep -13 deg (photo geometry).
- 2026-12-12 (round 5 review): Dummy_Ring - a standing Manny mannequin in the sand ring - is a gameplay target but absent from the reference composition, so it reads as an intruder in refcam shots. Decide: keep, hide from the refcam shot, or restyle as a wing-chun dummy. Meanwhile: keep it and list it as top-10 #8.
- 2026-12-12 (round 5 review): player placement is non-deterministic between runs (fix_plan top-10 #1), so VISUAL SCORE wobbles ~0.1-0.5 on identical builds (59.36 vs 59.47). Decide the policy: treat deltas <0.3 as noise for now, or block visual scoring until determinism is fixed. Meanwhile: treat small deltas as noise and put the determinism bug first.
  - RESOLVED in round 8 (ChoosePlayerStart override + possession snap; two fresh runs pixel-identical). No action needed.
- 2026-12-12 (round 11 review): status of the two open questions above - the refcam pitch question (25-30 deg DESIGN
  contract vs -13 deg photo geometry) is STILL open and still decides every future area round; the Dummy_Ring question
  was addressed in round 9 (dummy moved out of the ring, pinned offscreen in refcam) but the owner has not yet
  confirmed the wing-chun restyle. No new judgement calls this round; visual score 61.95 is above the goals.json
  score_target of 60, so the convergence sign-off (3 kept area rounds with critic >= 8) is the runner's/owner's next step.
- 2026-12-12 (round 17 review): no new judgement calls. Status: (a) refcam pitch - still open; the -13 deg photo
  geometry stays in force; (b) wing-chun dummy restyle - still awaiting owner confirmation (dummy is currently
  kept, offscreen in refcam); (c) sign-off - visual score is 62.2 and every scenario is green, so whenever the
  owner is ready, the convergence decision (3 kept area rounds with critic >= 8) is theirs to make.
- 2026-12-12 (round 23 review): no new judgement calls. Status: (a) refcam pitch - still open, unchanged;
  (b) wing-chun dummy restyle - still awaiting confirmation; (c) sign-off - visual score is 62.93 (best),
  6/6 scenarios green and known_red empty, so the convergence decision (3 kept area rounds with critic >= 8)
  remains the owner's/runner's next step. The score plateau is now texture-limited: the next real lever is
  S8 steps 3-4 (already owner-consented downloads), no owner decision needed to proceed.

- [2026-12-13 01:15] could not merge main into loop (conflict in: docs/ASSETS.md). Loop stopped; resolve the merge in ..\FightingSpirit-loop or delete the loop branch.
- 2026-12-13 (round 35 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner confirmation; (c) sign-off - VISUAL 63.48 (best), 6/6 green, known_red empty, so the convergence decision (3 kept area rounds with critic >= 8) remains the owner's/runner's next step; (d) the 2026-12-13 01:15 'could not merge main into loop (docs/ASSETS.md)' note is STALE: the merge was resolved in 940a0f1/1b7e897 - no action needed.
- 2026-12-13 (round 35 review): MetaHuman base (assets_src/mhc_base.mhpkg, 482 MB) still needs the owner's editor MetaHuman plugin import if S9 step 3 is wanted; the loop cannot do it headless. Meanwhile: S9 steps 1-2 (TomHollow + Brawler clips) are planned without it.
- 2026-12-13 (round 41 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner confirmation; (c) sign-off - VISUAL 63.42, 7/7 green, known_red empty, best 63.48, so the convergence decision (3 kept area rounds with critic >= 8) remains the owner's/runner's next step; (d) MetaHuman base (assets_src/mhc_base.mhpkg) still needs the owner's editor MetaHuman plugin import if S9 step 3 is wanted - steps 1-2 (TomHollow + Brawler clips, done R38-R40) proceed without it.
- 2026-12-13 (round 47 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg
  photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner
  confirmation; (c) sign-off - VISUAL 63.99 (best), 10/10 green, known_red empty, so the convergence decision
  (3 kept area rounds with critic >= 8) remains the owner's/runner's next step; (d) MetaHuman base
  (mhc_base.mhpkg) still needs the owner's editor MetaHuman plugin import for any Tom-driven playable fighter;
  (e) the owner-notes overrides are DONE and were verified in-tree this round: TEXTURES (10 CC0 scans in
  Content/Textures, applied cabin/roof/deck/fence/ground/ring/gravel + Quaternius trees R24-R32) and FIGHTERS
  S9 (combo/dash/hit-reactions/guard/walk wired R42-R46) - so the round fell back to its stated review job.
  Remaining look delta is geometry (horizon hill shapes, bush leaf-card mesh, ring stone mesh); the remaining
  S-list gaps are S6 (props as GAS targets) and S7 (talents) - both proceed without owner input.
- 2026-12-13 (round 53 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg
  photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner
  confirmation; (c) MetaHuman base (mhc_base.mhpkg) still needs the owner's editor MetaHuman plugin import if
  a Tom-driven playable fighter is wanted; (d) sign-off - the owner raised the bar to critic 8.5 on 3 kept
  area rounds + score_target 85; VISUAL is 63.01 and the worst cells are geometry/hue work (see fix_plan
  top-10), so convergence remains far and proceeds without owner input. (e) FYI only, no action taken:
  owner-notes now carries TWO "NEXT JOB" notes that both claim priority "whatever the round's job label"
  (2026-12-13 10:00 photo-likeness at the TOP vs GAMEPLAY S6/S7 below it). The top note's own precedence
  clause ("This overrides the GAMEPLAY / FIGHTERS / TEXTURES notes below") resolves it - photo-likeness is
  being followed; tell us if you meant the other order.
- 2026-12-13 (round 59 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg
  photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner
  confirmation; (c) MetaHuman base (mhc_base.mhpkg) still needs the owner's editor MetaHuman plugin import if
  a Tom-driven playable fighter is wanted; (d) sign-off - VISUAL 65.07 (best 65.08), 13/13 green, known_red
  empty, so convergence (score_target 85 + critic 8.5 on 3 kept area rounds) remains far and proceeds without
  owner input; (e) FYI: the owner's photo-likeness list (items 1-7) is now fully DONE, so the next yard rounds
  work from the fix_plan top-10 (sky band C++, bush leaf-card mesh, ground-disc horizon, ring shadow wedge,
  flower bed, garden cabbages, deck, ring stones, overview lawn/gravel) - tell us if you want a different
  order.
- 2026-12-13 (round 65 review): no new judgement calls. Status: (a) refcam pitch (25-30 deg DESIGN vs -13 deg
  photo geometry) - still open, photo geometry in force; (b) wing-chun dummy restyle - still awaiting owner
  confirmation; (c) MetaHuman base (mhc_base.mhpkg) still needs the owner's editor MetaHuman plugin import if
  a Tom-driven playable fighter is wanted; (d) sign-off - VISUAL 64.73 (best 65.08), 13/13 green, known_red
  empty, so convergence (score_target 85 + critic 8.5 on 3 kept area rounds) remains far and proceeds without
  owner input; (e) FYI: per the 14:25 LIGHTING IS NEXT note the next rounds are planned as a BUILD round
  first (add sun_source_angle / skylight_intensity / sun_shadow_amount env fields + unit tests, defaults =
  old behaviour) then an AREA round tuning them vs the photo - the fields do not exist yet (R64 grep), so
  lighting cannot be tuned before that build round; tell us if you want a different order.
