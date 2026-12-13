# Fighting Spirit — build plan (orchestration document)

Owner: Ubermoc. Engine: UE 5.9 (`C:\Program Files\Epic Games\UE_5.9`), Windows 11, AMD Radeon 8060S.
Project: `C:\Users\Ubermoc\Downloads\FightingSpirit` (git, LFS for uasset/umap/png/jpg).
Goal: a Dragon Ball Sparking-style 3D fighter, ~90% built by AI. First milestone: the **farmstead**
Training Yard starting area (docs/DESIGN.md) matching `loop/reference/training_yard.jpg`, with a default test character (UE5 Manny,
~180 cm) that walks around it, correct proportions, and GAS as the gameplay foundation.

## 1. The loop: The Awakening's runner, ported to Unreal and improved

Base: `C:\Users\Ubermoc\Downloads\The-Awakening` (`tools/loop.ps1`, `tools/test.ps1`, `loop/PROMPT.md`,
`AGENTS.md`). The owner liked it, so its core stays: a fresh AI session per round, ONE small item per
round, a scripted self-play test with screenshots the AI must open, keep (commit) or throw away (reset),
owner-notes.md has priority, needs-owner.md for judgement calls, known_red burn-down list, claim check,
3-thrown-in-a-row stop, STOP file, lock file, model fallback.

Improvements (why -> how):

| # | Problem seen in The Awakening | Fix |
|---|---|---|
| 1 | The agent grades its own screenshots ("looks right") - self-grading bias. | **Independent critic**: a separate fresh AI call sees only reference + render + rubric, returns JSON scores. The builder never sees the critic prompt. |
| 2 | "Looks like the picture" had no number, so rounds could drift. | **Objective visual score** (`tools/score.py`: structure SSIM, region colour, histogram, edge layout -> 0-100) + region heat-map telling the agent WHERE it is most wrong. **Ratchet**: area rounds must not lower the best score (tolerance 1.0), other rounds must not lower it by >3. |
| 3 | Thrown rounds `git reset --hard` the owner's working copy (lesson #1: never edit while the loop runs). | **Separate git worktree** `..\FightingSpirit-loop` on branch `loop`. Owner's checkout is never reset. Kept rounds fast-forward `main` only if the owner's tree is clean. Owner notes are read from the owner's checkout. |
| 4 | lessons.md 88 KB, progress.md 91 KB - context bloat, rounds slow down. | Runner rotates `progress.md` (last 40 entries, rest to `loop/archive/`); `review` job compacts `lessons.md` to <= 150 lines. |
| 5 | Visual tweaks needed engine/code edits. In Unreal a C++ compile costs minutes. | **Data-driven area**: layout lives in `Content/Data/Areas/farmstead.py` (generator) -> `farmstead.json`, read at runtime. Visual rounds need no C++ compile. |
| 6 | No proportion guarantee. | `proportions` scenario measures player height and named props (door, fence, rail, bag, ring) in cm against `loop/reference/training_yard.spec.json`. |
| 7 | Flaky scenarios (move_both stayed red for 10+ rounds). | Fixed timestep (`-benchmark -fps=60`), fixed exposure, seeded randomness; rerun once; flaky after 2 reruns -> quarantine note in needs-owner. |
| 8 | Nothing showed progress at a glance. | `tools/dashboard.py` -> `loop/dashboard.html`: reference vs latest render, score history, last rounds. |
| 9 | Converged work kept consuming rounds. | Convergence rule: critic >= 8/10 and metric >= target on 3 kept area rounds -> area goal `agent-verified`, needs-owner sign-off entry, area jobs rotate to build jobs. |

Job rotation: `build, area, build, area, bugs, review`.
Agent: Claude Code CLI (`claude -p --model opus --dangerously-skip-permissions`), fallback to the local
model through OpenCode (same limit-detection as The Awakening). Round timeout 60 min.

## 2. Architecture (text-first so AI can read/diff everything)

- C++ only for gameplay; no Blueprints authored by the loop; no level .umap (map = `/Engine/Maps/Entry`,
  everything spawned at runtime by the game mode from JSON). Unreal MCP + AllToolsets enabled
  (editor-only) for interactive sessions; the unattended loop uses the CLI harness.
- GAS: `UFSAttributeSet` (Health/MaxHealth/Ki/MaxKi/Stamina/MaxStamina), effects + abilities in C++
  (`FSAbilities.h`), tags in `Config/DefaultGameplayTags.ini` + `FSTags.h`, numbers in `FSTuning.h`.
- Test character: Manny (`/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`, anim class
  `/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed`), attack clips `.../Unarmed/Attack/MM_Attack_0{1,2,3}`.

## 3. Contracts between workstreams (do not change without updating this file)

### 3a. Area JSON (`Content/Data/Areas/<area>.json`, generated from `<area>.py`)
```json
{
  "name": "farmstead",
  "env": { "sun_pitch": -15, "sun_yaw": 225, "sun_intensity": 6.0, "sun_color": [1.0,0.93,0.82],
           "sky_intensity": 1.0, "fog_density": 0.02, "fog_height_falloff": 0.2, "fog_color": [0.75,0.8,0.85],
           "exposure_ev": 12.0 },
  "materials": { "grass": {"color": [0.25,0.42,0.15], "roughness": 0.9}, "wood": {...} },
  "player_start": { "pos": [0,0,0], "yaw": 0 },
  "cameras": { "refcam": { "pos": [x,y,z], "rot": [pitch,yaw,roll], "fov": 60 } },
  "objects": [ { "name": "Cabin_Door", "shape": "cube|cylinder|sphere|cone|plane|prism",
                 "pos": [x,y,z], "rot": [pitch,yaw,roll], "size": [x,y,z], "mat": "wood",
                 "collide": true } ],
  "spawns": [ { "class": "dummy", "name": "Dummy_Ring", "pos": [x,y,z], "yaw": 180, "mesh": "/Game/... (optional)" } ]
}
```
Units: cm, degrees, Z up, ground at Z=0. `pos` = centre of the object's bounding box. `size` = final
world size (builder scales each engine BasicShape from its own bounds). `prism` = triangular gable
(triangle in the X-Z plane, apex up, extruded along Y). `name` optional; named objects are measurable
by scenarios (`object.<name>.height` etc.). Unnamed objects of the same shape+mat are instanced.
Colours are linear RGB 0-1. `env.sun_intensity` = directional-light illuminance in **lux**; `env.exposure_ev` = **manual EV100** (auto-exposure off). Start values sun 10 lux / EV 1.5, tuned by area rounds. `player_start`/`spawns`/`teleport` pos = feet on the ground. refcam for the Training Yard is pitch -13 deg (the reference's horizon forces it), not 25-30. Materials = dynamic instances of `/Engine/BasicShapes/BasicShapeMaterial`
(vector param `Color`) - verify the param name with a headless test. Spawn `mesh` (added S9 step 1,
round 38) = optional skeletal-mesh asset path so an area can field a different test fighter (Manny
stays the default; a bad path warns and keeps it). NOTE: the frozen tools/gen_area.py whitelists spawn
keys to class/name/pos/yaw and drops `mesh`, so areas that use it (test_fighters.json) are maintained
by hand until gen_area learns the field.

### 3b. Scenario JSON (`Content/Data/Scenarios/<name>.json`)
```json
{ "name": "walk_yard", "area": "farmstead", "timeout": 60, "steps": [
  {"wait": 1.0},
  {"teleport": [x,y,z], "yaw": 90},
  {"look": [yaw, pitch]},
  {"input": "Move", "value": [0,1], "for": 2.0},
  {"press": "Jump"}, {"hold": "KiCharge", "for": 1.5},
  {"ability": "Ability.Dash"},
  {"camera": "refcam"}, {"camera": {"pos": [..], "rot": [..], "fov": 60}}, {"camera": "player"},
  {"shot": "refcam"},
  {"check": "player.speed", "op": ">", "value": 100, "label": "moves"},
  {"wait_until": "player.grounded", "op": "==", "value": 1, "timeout": 3},
  {"measure": ["player.height", "object.Cabin_Door.height"]}
]}
```
Keys: `player.<k>`, `actor.<Name>.<k>` (FS characters, e.g. dummies), `object.<Name>.<height|width|depth|min_z|max_z|x|y|z>`,
`dist.player.<Name>`, `screen.<Name>.<u|v|depth|onscreen>` (where a named object lands in the current view, 0..1 from top-left). Character keys: `loc.x loc.y loc.z speed grounded height attr.<Attr> tag.<Tag> combo hits_dealt hits_taken`.
Input names: Move, Look, Jump, Attack, Dash, KiCharge (injected through Enhanced Input).
Run: `UnrealEditor.exe <uproject> -game -windowed -ResX=1280 -ResY=720 -ForceRes -benchmark -fps=60 -nosound -unattended -FSScenario=<a,b,..> -FSOut=<dir>`.
Output per scenario in `<dir>/<name>/`: `result.json` `{name, pass, checks[], measures{}, shots[], errors, duration_s}`,
`log.jsonl`, `<shot>.png`. Console line `FS RESULT <name> PASS|FAIL`; process exit code = number of failed scenarios.

### 3c. Visual score (`tools/score.py ref.jpg render.png --out dir`)
Writes `score.json` `{score 0-100, ssim, color, hist, edges, worst_regions:[{cell,row,col,delta}]}` and
`compare.png` (reference | render | heat-map).

## 4. Workstreams

- **WS-A Game core (C++)** - `Source/FightingSpirit`: finish FSAttributeSet/FSAbilities/FSCharacter
  (headers exist), `AFSGameMode`, `AFSAreaBuilder` (contract 3a), `UFSScenarioSubsystem` (contract 3b),
  automation tests `FS.*`. Must build with Build.bat and pass `Automation RunTests FS`, and a rendered
  `smoke` scenario must produce a non-black PNG.
- **WS-B Loop + harness tooling** - `tools/loop.ps1`, `tools/test.ps1`, `tools/score.py`,
  `tools/critic.py`, `tools/dashboard.py`, `tools/rotate_progress.py`, Start/Stop `.cmd`, `AGENTS.md`,
  `loop/PROMPT.md`, `loop/*.md|json` seeds, `loop/reference/training_yard.spec.json`, `docs/lessons-seed`.
- **WS-C Farmstead layout** - `Content/Data/Areas/farmstead.py` (+ `tools/gen_area.py`) producing
  `farmstead.json` whose `refcam` view reproduces the reference composition (back-project reference
  pixel positions onto the ground plane), plus scenarios `smoke`, `area_refcam`, `proportions`,
  `walk_yard`, `gas_basics`.
- **WS-D Talents (after WS-A is green)** - `Content/Data/Talents/{physical,chi,general}.json` +
  `UFSTalentComponent`: points per level, tier gate = 3x(tier-1) points in the same tree, each node grants
  GAS abilities / infinite GEs / attribute mods; respec; automation tests. See docs/DESIGN.md.
- **Integration (orchestrator)** - after A+B+C: full `tools/test.ps1 -All`, look at the renders, one
  supervised dry-run round, then hand the owner the start command.

## 5. Status

- [x] Project scaffold, GAS/ProceduralMesh/MCP plugins, Mannequin content, reference image (commit 9100e9b)
- [x] FSTuning.h, FSTags.h, FSAttributeSet.h/.cpp, FSAbilities.h, FSCharacter.h (WIP, uncompiled)
- [x] WS-B loop tooling (08ad56d); dry run threw a red-gate round cleanly, main untouched
- [x] WS-A builds, UNIT 7/7, 5/5 rendered scenarios (cbef893)
- [x] WS-C layout + software preview renderer (7c14f1f); player start fixed (27916a7)
- [x] Integration: first real loop round kept, visual 28 -> 55, critic 5.0/10 (6e88f22)
- [ ] AGENTS.md (needs owner consent - protected file), WS-D talents, integration
