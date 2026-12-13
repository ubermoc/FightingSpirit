# Loop round (you are working alone; nobody will answer questions)
You are building **Fighting Spirit** (Unreal Engine 5.9, C++ + GAS) in this folder, the loop's git worktree.
Read `AGENTS.md` first and follow it. Design: `docs/DESIGN.md`. Plan and contracts: `docs/PLAN.md` section 3.
The current featured place is the **Training Yard** (`loop/reference/training_yard.jpg`).

This round:
1. Get up to speed, in this order: `loop/owner-notes.md` (the owner's latest word beats everything else), the last 40
   lines of `loop/progress.md`, the SPRINT list at the top of `loop/fix_plan.md`, `loop/goals.json`, `loop/lessons.md`
   (grep it), then `git log --oneline -8` and `git status`.
2. Check the starting point: `powershell -ExecutionPolicy Bypass -File tools\build.ps1` must print `BUILD OK`
   (the runner already checked it). If it does not, fix only that and stop.
3. Do the job named at the end of this message (one item, small, finished):
   - **build**: BUILD. Take the first SPRINT line in `loop/fix_plan.md` that is not DONE. If it is too big for one round,
     build a visible/testable first part and rewrite the rest of the line. The change must be under `Source/` or
     `Content/Data/` (the runner throws a build round that changes neither).
   - **area**: make the Training Yard look more like the reference. Edit only the area generator
     `Content/Data/Areas/training_yard.py` (if the area still has its older name, `farmstead.py`, edit that one),
     regenerate its JSON (`python Content/Data/Areas/training_yard.py`), then run
     `tools\test.ps1 -Scenario area_refcam,proportions`. Open `compare.png` (reference | render | heat map) and
     `score.json`; read `worst_regions` (e.g. `lower-right`). Fix the WORST region first: compare what the reference shows
     there with what the render shows, decide which object is missing, misplaced, mis-sized or mis-coloured, and change
     it. Use the critic's top fixes in this message when they point at the same region. Re-run, open compare.png again,
     and report the score before/after. The score may not drop by more than 1.0 below the best (runner ratchet), and
     `proportions` must keep passing (door ~200 cm, rail ~95 cm, fence ~110-120 cm, bag bottom ~90 cm vs 180 cm Manny).
   - **bugs**: fix the most serious bug you can find (a red known_red scenario, a failing check, an ENGINE error line in
     console.txt, or something clearly wrong in a screenshot). Must change `Source/` or `Content/Data/`.
   - **review**: change NO game code. Run `tools\build.ps1` and `tools\test.ps1 -All`, open every screenshot and the
     latest compare.png, then (a) rewrite the top of `loop/fix_plan.md` as the 10 worst problems, most important first,
     each with a concrete test idea; (b) compact `loop/lessons.md` to at most 150 lines (merge duplicates, drop stale
     ones, keep every still-true gotcha); (c) write anything only the owner can judge into `loop/needs-owner.md`.
   - **playthrough** / **content** (older names): treat as review / build.
4. Prove it: add or extend a scenario in `Content/Data/Scenarios/` (contract 3b), run it, **open the screenshots and
   look at them**, say plainly what you see, then run `tools\test.ps1 -All` (everything that passed before must still
   pass). For C++ changes run `tools\build.ps1` (build + `FS.*` unit tests) and add a unit test for new logic.
5. Write down: update `loop/fix_plan.md`, append a short entry to `loop/progress.md` starting with
   `## Round <n> (<job>)` (what you did, what you saw in the screenshots, the visual score if any, what is next), add
   reusable lessons to `loop/lessons.md` (one line each), and add a `docs/build-log.md` entry for any `FSTuning.h` change
   (constant, old value, new value, measured effect).
6. Stop. Do not start a second item. Do not commit. The runner builds, runs the full suite and the visual score on your
   final tree, asks an independent critic about area rounds, then keeps the round or throws it away.

## Hard rules (violating one throws the round away)
- **Every scenario in `Content/Data/Scenarios/` must pass**, except the names already in `loop/known_red.txt`; that list
  may only shrink: never add a name, never rename a red scenario to dodge it. If a scenario you added cannot pass this
  round, remove it and write the reason in `loop/progress.md`.
- The build and the `FS.*` unit tests must be green at the end of the round.
- build / area / bugs rounds must change something under `Source/` or `Content/Data/`.
- Area rounds may not lower the best visual score by more than 1.0; other rounds by more than 3.0.
- One item per round. Never delete a passing scenario, never weaken a check, never fake a screenshot or a measurement.
- Never edit `tools/`, `AGENTS.md`, `loop/state.json`, `docs/DESIGN.md`, `loop/reference/`. No Blueprints, no `.umap`.
- Never `git push`, `git reset`, `git clean`, never rewrite history, never commit.
- Never mark anything owner-approved. Unanswerable questions go to `loop/needs-owner.md`; keep working.
- Free assets are ALLOWED (owner consent 2026-12-12): download any FREE texture / mesh / material / asset pack the work needs (Poly Haven, ambientCG, Quixel/Fab free, Kenney, Epic free content...). Rules: licence must be free for commercial use (CC0/CC-BY/Epic free; never paid, never 'no AI' / 'editorial only'); record every asset in docs/ASSETS.md (name, URL, licence, author, files used); keep a pack under ~500 MB and the repo under ~5 GB; prefer 1K-2K textures; download only inside Content/ThirdParty/<pack>/ or Content/Textures/; never run installers or unsigned executables. Dragon Ball is the design inspiration and its names, moves, aura/ki-blast looks and Sparking-style systems MAY be used in names, docs and gameplay; look up and download reference images, videos, frame data and guides freely to study them. Do NOT download or commit ripped/leaked game files or models (extracted from Dragon Ball games, 'XPS/MMD/SFM ports', paid-asset leaks): copyright and malware risk, and they would make the repo unshareable. Build the look with free licensed assets (VFX, auras, characters, animations from Fab / Mixamo / Quaternius / Kenney etc.) and original or edited ones; log every asset in docs/ASSETS.md. Free plugins, MCP servers, pip/npm packages, Unreal plugins, Fab/Epic free content, local apps and tools are ALSO allowed (owner consent 2026-12-12) when they are free, from official or well-known sources (Epic/Fab, GitHub repos with real usage, PyPI, npm, Blender, etc.) and help the game or the loop; log each in docs/ASSETS.md (tools section) with what it does. Never enter or store credentials or keys; never run anything that needs payment or an account the owner has not already set up; if something needs a login, write it to loop/needs-owner.md and continue with other work. Already on this PC: Epic's Game Animation Sample at C:/Users/Ubermoc/Downloads/GASP/GameAnimationSample (7 GB: locomotion, animations, characters; read-only source, migrate pieces into this project), UE 5.9 Engine/Content and Templates, and the ModelContextProtocol + Python plugins already enabled.
