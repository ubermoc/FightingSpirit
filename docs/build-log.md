# Build log (FSTuning.h changes)

One entry per tuning change: constant, old value, new value, measured effect.

## 2026-12-13 (round 49)
- Added `PropWobbleAmp = 6f` (cm), `PropWobbleDuration = 0.35f` (s), `PropRegenDelay = 2f` (s),
  `PropRegenPerSecond = 400f` (hp/s). Old values: none (new constants, S6 GAS training props). Measured
  effect: gas_props scenario PASS - all 5 props take 40 damage per swing and regen exactly back to initial
  after the quiet period; UNIT 23/23, -All 11/11 with VISUAL 64.10 == best (no area edit).

## 2026-12-13 (round 45)
- Added `GuardDuration = 0.6f` (s the Guard stance ability stays active). Old value: none (new constant,
  S9 2c Guard wiring). Measured effect: gas_guard_walk scenario PASS - the Guard press plays
  A_Guard_Idle_Manny exactly once (anim count 1) and the ability ends cleanly (no re-activation block in
  the same run); unit FS.GAS.GuardWalk 21/21 green, -All 10/10 with VISUAL 63.86 == best (no area edit).