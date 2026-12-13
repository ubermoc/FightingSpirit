# Lessons (one line per lesson; grep before working; the review job keeps this <= 150 lines)
## Unreal build / headless
- Build: `Build.bat FightingSpiritEditor Win64 Development -project=<abs .uproject> -WaitMutex`; exit 0 = success. Use tools\build.ps1, it also runs the FS.* tests.
- Headless tests need `-testexit="Automation Test Queue Empty"` or the editor never quits and a timeout reports a false failure.
- Trust `Saved/Logs/FightingSpirit.log`, not the stdout redirect: count `Result={Success}` / `Result={Fail}`; zero tests matched = fail.
- Crash markers in logs: `LowLevelFatalError`, `Assertion failed:`, `Unhandled Exception`. Read them before guessing.
- .NET `WaitForExit(n)` is milliseconds. Put timeouts in named constants and check the units.
- Headless launches can rewrite `Config/*.ini` (plugins write runtime values); if git shows an ini change you did not make, do not commit it.
- `-nullrhi` proves logic, not visuals. Rendered checks need the real `-game -windowed` run (tools\test.ps1) and a non-black PNG.
- A wrong `LoadObject` / `ConstructorHelpers` path loads null silently (invisible mesh, no crash): add a load-assert automation test per path.
- Engine content mounts at `/Engine/` (e.g. `/Engine/BasicShapes/Cube.Cube`); project content at `/Game/`.
- Automation asserts: `AddError`, `AddErrorIfFalse`, `TestTrue`, `TestEqual` exist; `AddTrue`/`AddFalse` do not.
- `UObject/LoadObject.h` does not exist; `LoadObject` comes with `CoreMinimal.h`. Calling methods on a forward-declared class needs its full header.
- Character subclasses must include `Components/CapsuleComponent.h` and `GameFramework/CharacterMovementComponent.h` explicitly (C2027 otherwise).
- Plugin headers export with `UE_API`, not `<Plugin>_API`; grep Engine/Plugins for real call-site patterns.
- A C++ compile costs minutes: batch edits, build once, read the FIRST error (later ones cascade).
## Unreal gameplay / data
- 1 uu = 1 cm, Z up. Size BasicShapes from `GetBounds().BoxExtent` of the loaded mesh, never assume a base size.
- Build Enhanced Input actions/mapping contexts in C++ at runtime (no .uasset); `BindAction` takes an `ETriggerEvent`.
- Mouse look: `EKeys::Mouse2D` feeds `AddControllerYawInput`/`AddControllerPitchInput`.
- Unit tests construct logic classes directly, never the game mode or world, so config changes cannot break the suite.
- Layout changes go in the area generator .py + regenerated JSON: no compile needed. Only touch C++ when the builder lacks a feature.
## Agent / harness (engine-agnostic, from The Awakening)
- Read the error text first; tools print the failing checks and engine error lines.
- When a scenario fails, open its screenshots before changing code; measure (scenario `measure` steps) instead of guessing.
- A scenario that passes once is not proof: run it 3 times; a flaky scenario makes the runner throw good rounds away.
- Prove a check catches the bug: disable the fix and confirm the scenario fails.
- A shot at a fixed time after a press can catch the wind-up, not the strike: use `wait_until` on a state, then shoot.
- The behind-camera hides depth and leg poses: take a side camera shot or measure distances before believing an overlap.
- PowerShell pipes corrupt binary data; write to a file instead. Write PowerShell helpers as .ps1 files (bash mangles `$`).
- Re-check `git status` / `git log -3` before trusting remembered file contents; the runner may have reset the tree.
- Never gate per-frame checks on a narrow time window; resolve on the first frame at/after the start (slow frames jump over windows).
- Area lighting: ground lux = sun_intensity * sin(sun elevation) and shadows = height / tan(elevation). A 14 deg sun made the yard ~4x too dark with shadows 4x as long; -32 deg pitch + EV100 0.6 matched the reference (score 28 -> 55).
- Low boxes in rows (garden beds) under a raking sun shade each other black: keep them <= 30 cm or space them out.
- gen_area: `python tools/gen_area.py Content/Data/Areas/training_yard.py` writes the JSON; running the area .py directly only prints reprojection.
- Composition checks: `screen.<Name>.u|v` (0..1, top-left origin, after a `camera` step + short wait) gives where a named object lands; UE fov is horizontal, same pinhole as the area .py project(), values agree to 1e-3.
- Calibrate albedo from compare.png cell means, not from the critic's hex: #5f8f3a grass rendered "too green" vs the reference's olive ground (R >= G); matching the sampled RGB scored 55.5 -> 59.4.
- Sun elevation trades shadow length against foreground darkness: 18 deg with compensated lux made the near grass shadow-dark (54.4); 25 deg + intensity 14 + sky fill 2.0 kept shadows soft and bright (59.7).
- Splitting a tall prop into base + shaft (chimney plinth) widens its base without moving the expect() anchor points; reprojection stays at 0 error.
- Scenario geometry must come from the area data, not assumptions: walk_yard spawned Manny OUTSIDE the closed plank gate at yaw 214 (away from the yard axis 34), so the walk ran into an empty plain and its checks were tuned to the wrong direction - pick walk lanes with an OBB clearance sweep (skip steppables and walk-under beams) and start where the generator puts the player; prove camera framing with a screen.<Prop>.onscreen check.
