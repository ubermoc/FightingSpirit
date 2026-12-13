# Fighting Spirit — repo instructions

Unreal Engine 5.9 (C++ + GAS) fighting game. The featured place is the
Training Yard (`loop/reference/training_yard.jpg`), being matched to that
photo while Manny (~180 cm) walks it at correct proportions.

This file is the entry pointer. The authoritative contracts are:

1. `loop/owner-notes.md` — the owner's latest word; beats everything else.
2. `loop/PROMPT.md` — the loop-round contract (read in full before any round).
3. `docs/DESIGN.md`, `docs/PLAN.md` §3 — design and build contracts.
4. `loop/goals.json` — targets: visual score >= 85 (/100) and critic
   overall >= 8.5 (/10) on 3 kept area rounds to converge.

## Start-of-round reading (loop agents, in order)

`loop/owner-notes.md` → last 40 lines of `loop/progress.md` → SPRINT list at
the top of `loop/fix_plan.md` → `loop/goals.json` → `loop/lessons.md` (grep
it) → `git log --oneline -8` and `git status`. Before any round that touches
the yard, also read `loop/reference/training_yard.brief.md` next to the
reference photo.

## Commands

- Build + unit tests: `powershell -ExecutionPolicy Bypass -File tools\build.ps1`
  (must print `BUILD OK`)
- Full scenario suite: `powershell -ExecutionPolicy Bypass -File tools\test.ps1 -All`
- Object crop sheets: `python tools\crops.py` (see `loop/PROMPT.md` VISUALS)

## Hard rules (summary — `loop/PROMPT.md` wins on any difference)

- One item per round, finished and proven (build/tests green, scenarios pass,
  visual evidence opened). Stop after the item; do not start a second one.
- Loop agents never commit, push, reset, clean, or rewrite history — the
  runner builds, scores, and commits kept rounds on the `loop` branch.
- Never edit `tools/`, this file, `loop/state.json`, `docs/DESIGN.md`, or
  `loop/reference/`. Never edit `loop/owner-notes.md` (agents).
- `loop/known_red.txt` may only shrink. Never delete a passing scenario,
  never weaken a check, never fake a screenshot or a measurement.
- Build/area/bugs rounds must change something under `Source/` or
  `Content/Data/` (the runner's claim check). Area rounds may not lower the
  best visual score by more than 1.0; other rounds by more than 3.0.
- Free assets only (free licence for commercial use), each logged in
  `docs/ASSETS.md`; never enter credentials. Details in `loop/PROMPT.md`.
