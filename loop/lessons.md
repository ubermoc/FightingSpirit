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
- UE 5.9 editor-Python asset creation: MaterialEditingLibrary has no create_material - use
  AssetToolsHelpers.get_asset_tools().create_asset(name, "/Game/Folder", unreal.Material,
  MaterialFactoryNew(), overwrite_existing=True) + mel.create_material_expression(mat, class, x, y);
  pin names are graph-abbreviated (TextureSample's texture pin is "tex", unnamed pins report "Input");
  classes are MaterialExpressionAbs / MaterialExpressionWorldPosition; recompile_material raises under
  -nullrhi, so skip it - graph edits + save_loaded_asset persist headless (R20).
- Python print() is invisible in -run=pythonscript stdout; use unreal.log() and/or write a result file
  outside the repo (TEMP), then read it (R20).
## Unreal gameplay / data
- 1 uu = 1 cm, Z up. Size BasicShapes from `GetBounds().BoxExtent` of the loaded mesh, never assume a base size.
- Build Enhanced Input actions/mapping contexts in C++ at runtime (no .uasset); `BindAction` takes an `ETriggerEvent`.
- Mouse look: `EKeys::Mouse2D` feeds `AddControllerYawInput`/`AddControllerPitchInput`.
- Unit tests construct logic classes directly, never the game mode or world, so config changes cannot break the suite.
- Layout changes go in the area generator .py + regenerated JSON: no compile needed. Only touch C++ when the builder lacks a feature.
- Splitting a tall prop into base + shaft (chimney plinth) widens its base without moving the expect() anchor points; reprojection stays at 0 error.
- Decorative flat trim on a walk path must be collide=False like every other trim: the 40 ring pebbles were the only decor with default collision, and the walking player was shoved up 4.7 cm on them (loc.z 92.1 -> 96.9, height 175.6 -> 157.4), making every walk-path measure run-dependent. Fixed in R10; walk_ring scenario pins z<=94 + height>=160 over the stone line.
- A moving player's mesh-bounds height reads ~164 (walk lean lowers the bounds top), not the ~175.6 idle value: calibrate scenario height thresholds from measured walk samples with a few cm margin, never from the standing number (R10).
- A measure-only scenario is a blind spot: a pinned prop can regress invisible/misplaced while every check stays green; any scenario that measures props must also emit a shot so the harness black-frame check and visual review cover it (R16, top-10 #10 carried since R5).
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
- Composition checks: `screen.<Name>.u|v` (0..1, top-left origin, after a `camera` step + short wait) gives where a named object lands; UE fov is horizontal, same pinhole as the area .py project(), values agree to 1e-3.
- Scenario geometry must come from the area data, not assumptions: walk_yard spawned Manny OUTSIDE the closed plank gate at yaw 214 (away from the yard axis 34), so the walk ran into an empty plain and its checks were tuned to the wrong direction - pick walk lanes with an OBB clearance sweep (skip steppables and walk-under beams) and start where the generator puts the player; prove camera framing with a screen.<Prop>.onscreen check.
- Determinism: R5 saw two spawn spots for the player between runs (score wobbled ~0.1-0.5); R8 fixed it by overriding ChoosePlayerStart to the builder's PlayerStart AND snapping the possessed pawn to the area start (teleport, zero velocity, area yaw) - two fresh runs now render pixel-identical. Still diff two runs' screenshots before trusting any score delta.
## Area look / scorer
- Area lighting: ground lux = sun_intensity * sin(sun elevation) and shadows = height / tan(elevation). A 14 deg sun made the yard ~4x too dark with shadows 4x as long; -32 deg pitch + EV100 0.6 matched the reference (score 28 -> 55).
- Sun elevation trades shadow length against foreground darkness: 18 deg with compensated lux made the near grass shadow-dark (54.4); 25 deg + intensity 14 + sky fill 2.0 kept shadows soft and bright (59.7); lux-compensating intensity does NOT rescue a lower sun (pitch -15/intensity 23 cost -1.75, R31) - keep 25 deg+ and tune via fill/fog instead (R1/R3 re-confirmed).
- Low boxes in rows (garden beds) under a raking sun shade each other black: keep them <= 30 cm or space them out.
- Calibrate albedo from compare.png cell means, not from the critic's hex: #5f8f3a grass rendered "too green" vs the reference's olive ground (R >= G); matching the sampled RGB scored 55.5 -> 59.4.
- Shaded structures render ~2x darker than their albedo suggests: calibrate porch/deck wood separately (lifted wood_deck + new wood_porch) instead of lighting global wood; porch 16 cm posts also need thickening (24 cm) to read (R7).
- Garden beds read as fields, not slabs: keep the soil plane a hand-width around thin (45 cm) rows on 100 cm spacing so grass shows between plots; 80 cm rows on 170 cm spacing over a full-size soil plane read as bright bars on a bare slab (R6, score 59.47 -> 59.96).
- Back-project each plot centre from a picked pixel of the reference band and project the OBB corners back to pixels to place small masses; the screen.<Name>.u/v scenario check then pins them (garden beds matched to 1e-3).
- The scorer does not always reward shapes that look closer: larger "reference-matching" ring stones scored -0.2 and smaller shaded bushes -0.5 vs bigger lit ones; A/B each sub-change and revert on score, keeping the comment trail (R7). Clustering works the same way: tree-crown clustering cost ~0.2 global (reverted), the right-edge bush cluster scored +0.08 (kept) - A/B each cluster variant separately (R9).
- A worst-cell delta is not the job: moving the stray mannequin out of the sand ring raised the global score but raised that cell's delta because the scorer's edge term was feeding on the mannequin silhouette - judge worst regions by eye + global, not the cell number alone (R9).
- `object.<Name>.width` on a yaw-rotated box is the world AABB, not the local extent (a 105 cm shaft measures 134.6): set scenario width checks from the measured render value, never from the local albedo (R9).
- compare.png hint "colour close; shapes/layout differ" with small deltaE means the palette is done: a score
  that moves <0.3 across ~6 area rounds says the albedo game is over - switch to silhouette/texture (S5/S8),
  not more albedo tweaks on those cells (R11, R17 reviews).
- Shadow bands on the ground were attributed to "pergola slats" for two rounds; pixel back-projection proved the casters are the three StrikePosts (the slat shadows land ~300 cm past the ring) - always back-project band pixels to their casters before acting on an attribution (R11 review wrote it, R12 corrected it).
- A global light tweak cannot remove a structural shadow: sky fill 2.0 -> 3.0 cost 1.7 score (61.95 -> 60.26, band cell barely moved, two cells flipped "too bright") and a yaw sweep showed every ring-clearing sun yaw is >= 63 deg away (a global lighting flip); when the caster, the receiver and the sun are all pinned, the fix is per-object/per-material shadow control, not the light (R12).
- Area JSON `materials` pass through gen_area.py verbatim (only object keys are whitelisted), so a material-level flag reaches the engine without touching the frozen tool; the engine then needs `SetCastShadow` (singular) on primitives - `SetCastShadows` (plural) is light-only and fails to compile (R12).
- A dedicated per-use material beats retuning a shared one: the grey fence needed warm rails but "wood" is shared with cabin/porch, so a new fence_wood material fixed the fences without touching the cabin; likewise a dark yellow-green "bush" mat was needed because "foliage" renders too bright and "foliage_dark" (B~G) renders teal on foliage that must be G >> B (R13).
- A surface reading "too pale" can be a hue problem, not a brightness one: the deck top was already ref-bright but cool (B>R), so dividing the albedo by the measured per-channel render/ref ratio warmed it (62.04 -> 62.12); and detail trim only pays when soft+warm - 5 cm near-black plank seams cost 0.05 while 4 cm warm-brown ones gained (R14).
- Trim on a tilted slab only renders once it clears the visible top face: the roof centreline is +8 above the eave-ridge line and the tilted 14 cm slab adds ~5.8 more, so 4 cm course strips at +3/+10 were invisible (62.09 flat) and +18 gained (62.12 -> 62.17); seam tone has a peak too - 0.24 dark 62.15, 0.28 mid 62.17, 0.31 light 62.16 (R15).
- Structurally periodic is not the same as seamless: hard features (plank gaps, shingle notches) landing at phase 0 straddle the tile edge and blow the wrap-seam check (27.4 vs adjacent 0.0) even though the pattern tiles - phase-shift hard features off the edge; and in game modules read loaded pixels via FImage::RawData, because FImageView::GetPixelPointer pulls in ERawImageFormat::GetBytesPerPixel which is IMAGECORE_API but not exported (LNK2019) (R18).
- The ring border is a shape game, not a colour game: 40 -> 56 same-size pebbles (close-set) plus a ring-only warmer stone mat took the worst cell 0.46 -> 0.41 and global 62.2 -> 62.7; a ring-only material dodges R9's reverted global stone warming (R19).
- "Reads as a closed box" from the critic usually means a SOLID SLAB standing in for an open structure:
  the porch's solid 588x95 rail slab hid the lit floor; a thin top rail + balusters (same footprint)
  fixed the read and the score (62.7 -> 62.93, R21). Check rails/fences/pergolas for slab-vs-members.
- cast_shadow:false on a rail-ONLY material (fence_rail = fence_wood albedo + the flag) removed the
  fence shadow wedge without touching post shadows - material-level flags pass through gen_area.py
  verbatim, so no engine change is needed for per-member shadow control (extends R12's lever, R21).
- When a member is redesigned (solid -> open rail), re-pin its proportion check on a surviving dimension:
  object.<Name>.max_z (top of rail) instead of .height (no longer full-height); max_z/min_z are supported
  measure keys (FSAreaBuilder).
- State a step TAKES must be given back where the scenario state resets (StartScenario), not by an
  incidental side effect: the R22 camera leak (bAutoManageActiveCameraTarget=false + view target on the
  spawned camera) survived rounds only because the per-scenario level reload reset the PC - do not rely on
  that; ReleaseCameraOwnership + FS.Scenario.CameraOwnership pin it.
- Triplanar weights must SUM to 1: Normalize(|N|) gives unit LENGTH, so faces between two axes come out up to 1.41x
  too bright (1.39x at a 34 deg yaw); use |N|^k / dot(|N|^k, 1). MaterialExpressionPower pins: "base", const_exponent (R24).
- Runtime textures from PNG: FImageUtils::LoadImage + a hand-built FTexturePlatformData mip chain (box filter in linear,
  ToFColor(true)) + SRGB/TA_Wrap + UpdateResource works in -game and -nullrhi tests; CreateTexture2DFromImage makes ONE
  mip only (shimmer at distance). Keep "color" as the target mean: Tint = color / mean_linear(texture);
  UTexture has no GetSizeX (that is UTexture2D) - compare a bound texture parameter against the builder's cache (R24).
- Free texture APIs need no login: Poly Haven `api.polyhaven.com/{assets?t=textures,files/<id>,info/<id>}` gives ids,
  `Diffuse.1k.jpg.url`, authors + real-world `dimensions` (mm) -> tiling_cm (R25); ambientCG `full_json?...&include=downloadData`
  lists 1K-JPG zips at `get?file=<id>_1K-JPG.zip` (use *_Color.jpg; shingle maps low-contrast) (R26).
- Real scan textures on big ground planes are a safe win: lawn+sand+pasture scans gave +0.13 (62.87 -> 63.00) with the
  mean-preserving tint, no recolour needed; crop the mid-field to check for tile repeat before keeping a ground texture (R25).
- Re-serialising a scenario JSON with json.dumps turns `0.40` into `0.4`; restore literals so the diff stays additions-only (R25).
- Board direction is a texture decision, not a material one: the triplanar maps image v to world Z on walls, so rotating a
  horizontal-plank scan 90 deg in PIL gives vertical board siding on every yawed wall face for free (R26).
- A texture-name typo or a 16-bit PNG silently renders flat colour (builder fallback); FS.Textures.TilingPngs now
  fails on both - keep every texture under Content/Textures/T_*.png as 8-bit 1024^2 (R26).
- A colour scan with mixed grey/brown stains goes camouflage-blotchy under the per-channel mean-preserving tint; for
  weathered wood use a GREY luminance, high-passed (wrap-padded blur subtracted) copy so the tint sets the colour and
  the texture only adds grain (R27 deck). Poly Haven `gravel_road` is brown dirt, not drive gravel (R27).
- Texture grain narrower than ~1 refcam pixel vanishes in the mips at ANY tiling (deck lines, ring pebbles
  200 vs 60 cm gave identical crops): refcam-distance bands are geometry work (strips / rock meshes);
  textures pay off at ground level and on big planes (R27, re-confirmed R32).
- The area JSON is written by python tools/gen_area.py Content/Data/Areas/<area>.py; running the .py itself only
  verifies (reprojection report). Editing the generator without regenerating = silent old JSON in the game (R28).
- Poly Haven ids are not guessable: ieldstone 404s; check pi.polyhaven.com/assets?t=textures first. ock_wall
  (2 m, Baglioni/Barresi) reads as fieldstone masonry on the chimney at refcam (R28).
- Decide raw vs grey high-pass per scan by LOOKING at it: weathered_planks (R29) is an even dark-brown tone so the
  raw scan works on thin timbers; the high-pass was only needed for stain-mottled scans (R27 deck) (R29).
- Generated-object names are the name=f"..." in the generator loop (PlumPost_1..12), not the PICKS anchor keys
  (PlumPost_Front0) - pin scenarios on the generated name or the measure errors "object not found" (R29).
- A content mesh can carry several material slots (Quaternius NormalTree = bark + leaves); SetMaterial(0, ..)
  leaves the other slots on the import default (WorldGridMaterial headless) which renders near-black - tint
  EVERY slot (UStaticMesh::GetNumSections(0) loop; StaticMaterials is private, GetNumMaterials doesn't exist) (R30).
- FBX leaf-card import: FBXNIM_IMPORT_NORMALS (pack's own normals) beat FBXNIM_COMPUTE_NORMALS; there is no
  two_sided_material attr on FbxStaticMeshImportData in UE 5.9 python (setting it throws and silently leaves the
  PREVIOUS mesh import in place - re-running the importer is idempotent, so check the exit path) (R30).
- Editor-Python API facts (R30): no SystemLibrary.convert_relative_path_to_full (use unreal.Paths.project_content_dir());
  FbxImportUI attrs are import_materials / create_physics_asset; FbxStaticMeshImportData has remove_degenerates;
  BoxSphereBounds attrs are origin / box_extent / sphere_radius; StaticMesh python has static_materials +
  get_material(slot) but no get_static_mesh_description() without lod_index.
- drive.usercontent.google.com/download?id=<FILE_ID>&export=download&confirm=t with a browser User-Agent fetches
  individual Google Drive files headless; a folder id needs the folder listing trick - verify the pack NAME before
  importing (first download was the wrong Quaternius pack) (R30).
- Fog A/B: a THIN pale-warm fog (density 0.012, colour [0.87,0.85,0.78]) lifted the horizon band +0.05; density
  0.03 washed the whole render (59.5) and a darker fog colour at the same density cost -0.2 (R31). Also: the
  dark-teal horizon band was foliage_dark's B~G tint, not fog - olive [0.3,0.38,0.18] fixed the hue (R31).
- Poly Haven 1k JPGs pass FS.Textures.TilingPngs raw: pre-check the seam formula in Python (mean |col0-col1023| and
  |row0-row1023| vs max(15, 4*max-adjacent)) before running the suite - clean_pebbles scored col 6.2 / row 6.1 vs
  tol 28.3 (R32).
- Garden lessons (R33): crop bands are the ref's mid-ground texture - when a cell hint says "shapes/layout differ" look for a MISSING object band (adding Garden_Bed_3: upper-left 0.48 -> 0.46, +0.18); and appending a plot to a generated list renames every Garden_Bed_N/Garden_Row_N after it, so add new plots LAST or scenario pins break.
- A tree-line band's gaps close by WIDTH, not count: added/overlapping crown bands occlude the pale hazy hills behind and cost score (-0.2 R33, 63.34 -> 63.11 R37 re-run); widening the EXISTING foliage_dark crowns x1.35 (same object count) -> 63.42 (R37). Darken cells with added MID-GROUND objects instead.
- Visual score run-to-run noise is ~+-0.06 (same JSON, 63.22 vs 63.16); treat deltas < 0.1 as flat and re-run before judging (R33).
- Parser lessons (R34): a shared out-error string must reset at entry (a stale "missing pos" failed the camera guard), and required-field validation must reject ABSENT fields, not just wrong-length arrays (ReadVec was silent on missing pos -> objects/spawns/cameras would build at the world origin).
- SM_Bush leaf cards render as neon yellow-green shard piles at ground level (smoke/walk_ring/proportions) while the ref shrubs read as darker rounded clumps: at close range the mesh leaf material beats the area tint - fix the bush material/tint on the mesh side, not the area colour (R35 review).
- 'flowers' mound caps read as big pink blobs at ground level although the ref beds read mostly green: keep blossom caps small and the tint green-dominant (R35 review).
- A dense structure can shade its own bay against the ref: the R36 pergola's new 17-slat mat cast a cool shadow over its wall/bench (ref reads sunlit) - the slats needed cast_shadow:false (wood_nocast), which also erased the overview zebra band (top-10 #6) with score flat.
- A denser/darker roof silhouette can cost a little score even when the shape is the explicit sprint item (-0.14 for the pergola mat, R36): build rounds keep it under the 3.0 floor, area rounds must A/B and revert per R7.
- Patch-sample means before acting on a critic complaint: our lawn already matched the ref (delta < 5/255 per channel) while the critic said 'recolour grass' - and three plausible-looking edits (garden lengthen, willow widen, flower-cap shrink) all cost or wasted score (R37).
- UE Interchange's GLB AssetImportTask mirrors the glTF node hierarchy: the mesh lands at <DST>/<NodeName>/SkeletalMeshes/<NodeName> (not <DST>/SK_<Name>), anims as <Node>A_<clip> - list the created assets after the first import before pinning paths (R38).
- Don't trust a ReadMe's rig claims: TomHollow's GLB bones carry suffixes (head.x, spine_03.x, root.x; no pelvis/thigh nodes) unlike its 'UE5 Mannequin' note, which describes the upstream FBX variant - parse the GLB's JSON chunk to check bone names (R38).
- UE5.9 headers: USkeleton lives in Animation/Skeleton.h (not Engine/), the accessor is GetReferenceSkeleton(), and FReferenceSkeleton has no FindFName - scan GetBoneName(i) instead (R38).
- The frozen tools/gen_area.py whitelists spawn keys to class/name/pos/yaw and silently drops unknown fields: an area using spawn mesh must be hand-written JSON until gen_area learns the field (R38).
- Two spawns lined up on the camera axis occlude each other in the shot: offset comparison figures laterally (Dummy_Manny y=300) so both are visible (R38).
- UE 5.9 routes FBX import through Interchange: legacy FbxImportUI mesh options still work, but anim-only imports are silently ignored ('nothing to import') unless task.options is an InterchangePipelineStackOverride carrying a pipeline with common_skeletal_meshes_and_animations_properties.skeleton = target skeleton + import_only_animations = True; anim-only imports land flat at the destination path (no hierarchy mirroring like the GLB path) (R39).
- Editor-python introspection lies about skeletons/anims: Skeleton has no get_reference_bones() and python bone counts read 0 (the C++ GetReferenceSkeleton().GetNum() is the proof), and anim length in python is get_play_length() while C++ UAnimSequenceBase exposes GetPlayLength() (not GetSequenceLength(), which is UAnimSequence-only) - pin asset facts in a C++ unit test, not in the import script (R39).
- UE 5.9's IKRig plugin exposes the full IK Rig/Retargeter pipeline to editor-python (IKRetargetEvaluationToolset.auto_generate_retarget_assets characterizes both rigs from templates - Mixamo/Fortnite Humanoid - and run_batch_retarget_with_results bakes anim copies), so Unity/Mixamo -> UE5 mannequin retargeting needs no manual bone mappings; gotchas: python prints enums as "<...RETARGETED: 0>" (match uppercased substring), delete_asset keeps the name cached until GC (create_asset then fails - reuse loaded assets), and auto_generate refuses non-empty rigs (catch 'already set up' for idempotency) (R40).
- Ability anims are data-driven (Content/Data/AbilityAnims.json: retargeted_dir + abilities{tag: combo[]/anim});
  AFSCharacter caches the bindings once and falls back to the legacy Manny anims when the file/asset is missing.
- Play counts per clip live on AFSCharacter (debug key anim.<AnimName>) - scenarios assert "the montage ran"
  by number, no pixels needed.
- UE: TMap::FindRef returns a value copy - use Find() when you want a pointer/absence check.
- A forever-lived static cache of raw UObject* (FSAnimConfig anim bindings) MUST root what it caches
  (AddToRoot): test.ps1 runs all scenarios in ONE process, so a GC during a later scenario's map load
  purges the invisible pointers and the next PlayOneShot dereferences freed memory - dash-only crash
  (0xffffffffffffffff in PlaySlotAnimationAsDynamicMontage) that single-scenario runs never reproduce
  (R43). When -All crashes but the scenario passes alone, suspect cross-scenario process state/GC.
- Layered horizon banding works with BEHIND-the-crowns geometry: 4 hills_mid ridge spheres between
  the pale far ridge and the dark tree line gave +0.44 (63.42 -> 63.86, new best) where R33/R37's
  in-band additions cost score - ridge layers never occlude the haze they sit in front of (R43).
- Measure reference ROWS before adding layers: ref v66-90 horizon rows read green-grey (mid ridge)
  vs our flat pale sheet v46-62 - the pixel rows named the missing band exactly (R43).
- An unpossessed dummy never turns to its movement: bOrientRotationToMovement only drives a possessed
  pawn, so a knocked-back dummy keeps its spawn yaw (facing.yaw measured unchanged after a launch).
  Never write a scenario that assumes the victim rotated - teleport to drift-absorbed positions instead (R44).
- Front/back hit classification = dot(victim fwd, -(victim loc - attacker loc)) >= 0; set it in the same
  place as the knockback so both use one push vector (R44).
- ACharacter's LaunchCharacter only queues PendingLaunchVelocity until a physics tick; unit tests that check velocity-driven logic must set GetCharacterMovement()->Velocity (+ SetMovementMode(MOVE_Walking)) directly (R45).
- Walk/guard clips need no ABP edit: PlayOneShot's DefaultSlot dynamic montage layers over ABP_Unarmed locomotion, and a Tick driver with a 'last clip' latch plays a walk cycle once per direction bout so anim.<Name> counts stay assertable (R45).
- Material dict keys are unique per mesh path (frozen OBJ_KEYS): a second mesh_mat() tint for the same path is silently dropped - register shared mesh keys explicitly in MATERIALS and pin the shipped value with a unit test (R46).
