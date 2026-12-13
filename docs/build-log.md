# Build log (FSTuning.h changes)

One entry per tuning change: constant, old value, new value, measured effect.

## 2026-12-13 (round 45)
- Added `GuardDuration = 0.6f` (s the Guard stance ability stays active). Old value: none (new constant,
  S9 2c Guard wiring). Measured effect: gas_guard_walk scenario PASS - the Guard press plays
  A_Guard_Idle_Manny exactly once (anim count 1) and the ability ends cleanly (no re-activation block in
  the same run); unit FS.GAS.GuardWalk 21/21 green, -All 10/10 with VISUAL 63.86 == best (no area edit).