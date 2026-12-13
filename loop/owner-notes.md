# Owner notes (the owner's latest word beats everything else)
The loop reads this file from the owner's checkout (`..\FightingSpirit\loop\owner-notes.md`) at the start of every
round and copies it into the worktree. Write new notes at the TOP, dated. Agents: never edit this file.

- 2026-12-13 TEXTURE/LIGHTING MODERNISATION (owner, after objection that the loop uses old-way texturing with no
  current-technique research). Applies from the first round AFTER the R66 golden-hour lighting tune finishes;
  overrides the photo-likeness ordering below for texture/ground work until the critic and crop scores move.
  Research is PREPARATION inside each modernisation round, not a standalone repeated topic: every such round
  starts with a short research prep on THAT round's technique, then implements its smallest testable slice in
  the same round (a docs-only round would fail the claim check on build/area/bugs jobs). The prep angle rotates
  by round number (angle = round mod 6) so repeat passes attack differently: 1 official Epic 5.9 docs deep-dive,
  2 engine source + actual defaults grep, 3 failure modes and performance costs, 4 A/B experiment design
  (baseline samples, which score components must move, revert threshold), 5 interactions (Lumen/VSM/exposure and
  the score components), 6 alternative-approach comparison (why this way, not the other). Before researching,
  grep lessons.md and progress.md for prior research on the technique and cite what is NEW this time (source +
  finding); if nothing new, say so in one line and go straight to implementation. Log gotchas in lessons.md and
  adopted plugins in docs/ASSETS.md. FULL RE-SWEEP: the first REVIEW round after every 5 modernisation rounds
  consolidates all research so far at the top of fix_plan.md (technique, source, verdict, next angle). Official
  docs first; third-party tools/videos are leads, not evidence -- anything needing payment or a new account
  (e.g. Marso AI PBR, see item 1) goes to needs-owner.md and is never adopted silently. Each technique round is
  proven with tools/crops.py before/after plus score.json component deltas, judged by the baseline's critic model:
  1. PBR TEXTURES: the current sets are diffuse-only 1k (see docs/ASSETS.md) and M_FS_Textured connects only
     BaseColor + scalar Roughness -- every surface renders as flat printed colour. Download the matching
     normal + roughness maps for the SAME CC0 packs (Poly Haven/ambientCG, 1k min, 2k for ground), extend
     M_FS_Textured and the builder's material JSON with optional normal/roughness texture params (flat fallback
     when absent, unit test), keep the mean-colour tint calibration so scores stay comparable. A/B cabin + deck first.
     The item-1 research prep must also evaluate AI PBR generators (e.g. Marso from the owner's research video:
     prompt/photo -> full PBR set, in-place retexture, library reuse) against the free CC0 download route on cost,
     licence for commercial use, and fit to the mean-tint pipeline -- evaluation only, adoption needs owner sign-off.
     Owner-supplied candidate list to evaluate the same way (checked 2026-12-13, verdicts recorded so rounds do not
     re-litigate): Unreal Canvas (UE 5.9, experimental; Epic supplies no models -- bring-your-own provider keys and
     CLI agents, so cost/account gate applies) and Unreal Assistant / Unreal MCP production toolsets (incl. texture
     graphs; our headless editor-python batch import + material wiring already does much of this with the local
     model). Ludus AI / Layer AI as named could NOT be verified as PBR texture tools (Ludus is a code/Blueprint MCP
     tool; texture generation found instead: Chord PBR Generator, VELLFORGE on Fab -- all third-party/paid until
     proven otherwise). NVIDIA RTX Neural Texture Compression: REJECTED for this project/machine -- beta SDK via
     RTX Kit / the NvRTX engine branch (no standalone plugin confirmed), needs NVIDIA Turing+ tensor cores, and this
     PC's GPU is an AMD Radeon 8060S; our 1k texture set (392 MB LFS total) has no VRAM problem to solve. Artifact
     checklist ADOPTED into items 1-3: verify scans are de-lit albedo (no baked shadows/highlights), strict
     power-of-two sizes (already enforced by FS.Textures.TilingPngs), green-channel (Y) orientation A/B test when
     the first normal maps land, macro-variation breakup in the master material/RVT (patch shader already has
     macro_cm), and LOD-bias / max-texture-size tuning inside the item-3 settings audit.
  2. GROUND BRUSH REPLACEMENT: replace the flat 48 km plane + tiling triplanar ground and the sphere hills with
     the modern brush path: evaluate Landscape + Runtime Virtual Textures vs RVT on the existing plane, build the
     first slice (RVT blend of grass/dirt/gravel/path, wear via RVT or deferred decals instead of flat patch
     planes, mesh/sculpted ridges instead of Hill_* spheres). Implement through FSAreaBuilder-spawned geometry and
     headless-generated assets (Content/Data scripts, area JSON) -- agents must not hand-edit .umap/Blueprints;
     if a Landscape actor in the level is truly required, stop and write loop/needs-owner.md instead.
  3. RENDERER SETTINGS AUDIT: pin explicit Lumen GI/reflection quality, VSM, texture pool/streaming settings in
     Config/DefaultEngine.ini (today only VSM + AllowStaticLighting are set), each change A/B-scored.
  4. FOLIAGE SHADING: switch grass/bush/crop scatter materials to the Two-Sided Foliage shading model with
     subsurface tint (masked), wind WPO only if it stays cheap.
  5. NANITE: enable Nanite on the yard static meshes in the importers (mind masked-material caveats), A/B score/perf.
  Free assets only, logged in docs/ASSETS.md, as before. Keep every scenario pin and measured name working.

- 2026-12-13 (15:30) The lighting env fields now EXIST on main (owner commit 81950d4), so no build round is needed for them. The keys are:
  - `sun_source_angle` (deg, default 0.5357; the photo's soft shadows want about 2-4)
  - `sun_source_soft_angle` (default 0)
  - `sun_shadow_amount` (0..1, default 1)
  - `skylight_indirect_intensity` (default 1; sky_intensity is still the skylight Intensity)
  The NEXT AREA round must tune golden-hour light with them, following the 14:25 note: soft lighter shadows toward the lower right, a warm sun, and a darker foreground through exposure_ev. Prove it with the crops strike_posts, stump_field, side_deck and front_fence_gate.
- 2026-12-13 (14:25) LIGHTING IS NEXT, and it overrides the remaining addendum items. R61 showed that sky luminance alone cannot do it.
  - NEXT BUILD round: add env fields `sun_source_angle` (UDirectionalLightComponent::LightSourceAngle; the photo's soft shadows need about 2-4 deg, the engine default is 0.5357 and gives the hard edges), `skylight_intensity` (USkyLightComponent intensity, to lift and brighten shadowed areas), and `sun_shadow_amount` / `ShadowAmount` if useful. Add a unit test for parse + defaults (defaults = old behaviour).
  - NEXT AREA round: tune them against the photo by patch-sampling.
    - Soft, light shadows: post/fence shadow edge blur and darkness vs the photo.
    - Shadow DIRECTION toward the lower right, about 2-3x post height. Check sun_yaw against the photo's post shadows in the stump field and strike posts.
    - Warm late-afternoon sun_color.
    - Pull the foreground down (it is 1.08-1.12x too bright) with exposure_ev, while keeping the far haze pale.
    - Prove it with crops strike_posts, stump_field, side_deck, front_fence_gate and the before/after compare.png.
- 2026-12-13 (12:40) ADDENDUM to the 10:00 likeness list. The owner's assistant compared the round-58 crops by eye:
  A. Item 5 (GOLDEN-HOUR LIGHT) is still NOT done; rounds 50-58 skipped it. Do it next: a low warm sun from the left and behind the camera, long SOFT shadows (the render's fence and post shadows are hard-edged and dark; the photo's are soft and light), the sky band too dark and cool, the foreground about 17% too bright (R56 measurement). Sky and skylight need SkyAtmosphere/skylight/sun settings in C++ or area data; a build round may add those fields.
  B. lawn_fg (29.7, worst for 9 rounds) is NOT a grass-shading problem. The photo's foreground along the front fence has a MULCHED PLANTING STRIP (dark brown mulch #5a4430) under the rails, with a big leafy green shrub at the left, spiky iris/daylily blade clumps, low ferns, and small yellow flowers (black-eyed susan / buttercup) scattered in the lawn, plus clover patches. The render shows plain mown grass, a dark blobby bush, and hard stripe shadows. Add that bed and the lawn flowers and clover (MegaKit Flower_*_Group, Fern_1, Plant_*, Clover_*, SM_BlackEyedSusan, SM_Shrub_Low), then re-measure lawn_fg.
  C. The deck reads cool pale grey in the render, while the photo's is warm weathered brown (#8f8373 to darker). Fix it in the slot tint.
- 2026-12-13 (10:00) NEXT JOB = TRAINING YARD PHOTO-LIKENESS. This overrides the GAMEPLAY / FIGHTERS / TEXTURES notes below, whatever the round's job label, until the critic reaches 8.5 on 3 kept area rounds (goals.json critic_target 8.5). Read loop/reference/training_yard.brief.md in full every round. The owner's assistant has already done the groundwork (main ae26c4b..7b402ea):
  - Real Blender meshes for the cabin, deck, fences, gate, pergola, stepping stones, bag stand, bag, dummy, wrapped posts, stumps, racks, props, ring stones and flower bed are placed via place_mesh()/arch_mat() in training_yard.py.
  - Generators are in scripts/blender/{arch,props}; re-export them to assets_src/yard and re-import with Content/Data/import_yard_meshes.py.
  - Real grass is a HISM scatter (build_scatter()), plus scatter rows for crops and the shader keys ground/patch/foliage.
  Do ONE item per round, in this order, and prove each with python tools/crops.py (the target crop's similarity before and after) plus a look at refcam.png:
  1. GARDEN (garden_beds/crop_field crops are the worst). Replace the flat stripe beds with tended 3D crop rows in dark brown soil furrows, running diagonally from lower-left to upper-right (brief section 6). Use /Game/Meshes/Crops/SM_* via scatter 'rows', with stakes and a twine trellis and a golden Wheat_4 strip. Keep a scatter named Crop_Lettuce_Demo, or move the scatter_closeup check to an equivalent real row.
  2. BARE-DIRT WEAR PATCHES (patch shader) under the bag, at the dummy, at the deck step landings and along the gate path; exclude the lawn scatter there.
  3. LAWN COLOUR: sunlit yellow-green #8fa252. MEADOW: longer, yellower tufts on the fields and slopes.
  4. HILLS + HAZE: 3-4 overlapping ridge layers fading to #bfc7c2, a pale warm sky, valley mist, and no ground-disc edge.
  5. GOLDEN-HOUR LIGHT: low sun from the left and behind the camera, long soft shadows. Read the lessons about lux/EV first.
  6. CABIN SIZE: the real-size cabin's ridge and chimney render about 50-75 px too high against the photo. Lower the roof pitch in scripts/blender/arch/cabin.py (36 -> about 28-30 deg) and shorten the chimney to about 1.2 m above the ridge, then re-export and re-import. Slide the deck toward the reference spot without blocking the smoke/walk lines.
  7. The WING CHUN dummy and HEAVY BAG read too small against the photo: re-check them against the crops.
- 2026-12-13 NEXT JOB = GAMEPLAY (fix_plan S6 then S7), starting with the next round, whatever its job label. Yard is at ~64 and fighters are wired; the game has no progression yet, and the talent trees are the core of docs/DESIGN.md. S6 first (one round): the heavy bag, wing-chun dummy, striking posts and ring register hits through GAS (damage, hit reaction, reset), each with a scenario that hits it and asserts health/state changed. S7 then (one small step per round): (1) Content/Data/Talents/{physical,chi,general}.json schema + parser + FS.Talents.* unit tests (tier gate 3x(tier-1) points in the same tree, points per level, respec); (2) UFSTalentComponent that applies nodes as GAS abilities/effects/attribute mods from JSON; (3) 6-9 real nodes per tree (e.g. physical: stamina/ combo damage/ guard; chi: ki pool, ki charge speed, ki blast; general: speed/ regen/ dash) and a scenario that spends points and checks the stats changed. Yard polish only when this is blocked.
- 2026-12-13 NEXT JOB = FIGHTERS (fix_plan S9), starting with the next round, whatever its job label. The yard score has plateaued at ~63.5 and each yard tweak now moves it by hundredths; the owner's downloaded fighter assets are in assets_src/ (Tom Hollow low-poly 180 cm character on the UE5 Mannequin skeleton, 24 Brawler fight-animation FBXs, a rigged stick man). One step per round: (1) import Tom Hollow into Content/Characters/TomHollow with editor Python, verify ~180 cm via a proportions measure, make him a swappable test fighter (Manny stays default); (2) import the Brawler clips + Armature, retarget with an IK Retargeter, wire the attack/guard/hit/quickstep/walk clips into the GAS abilities as montages through ability JSON; (3) a scenario that plays each and asserts it ran, with screenshots of the fighter in the yard. Come back to yard polish (deck/cabin shade, gravel edging, sky) only when S9 is blocked or done.
- 2026-12-13 TEXTURES ARE THE JOB NOW - THIS OVERRIDES THE SPRINT ORDER AND THE ROUND ROTATION (every round until done, whatever its job label). Status found by the owner's assistant: T_Wood/T_Shingle/T_Grass/T_Stone (procedural, Content/Textures) and Content/Materials/M_FS_Textured.uasset exist, but NOTHING USES THEM: no area object references a texture, FSAreaBuilder never applies M_FS_Textured, and no real texture was downloaded (docs/ASSETS.md is empty). Do in order, one per round: (1) FSAreaBuilder + area JSON: add an optional per-material `texture` (+ `tiling_cm`) field, load /Game/Materials/M_FS_Textured as a dynamic instance with BaseTexture + tint, fall back to the plain colour if missing; unit test; apply to the cabin walls and roof first and check the render changed (open compare.png). (2) DOWNLOAD real CC0 PBR textures with curl, no login needed: Poly Haven API `https://api.polyhaven.com/files/<asset_id>` (e.g. wood_planks_grey, roof_tiles, rock_wall, grass_path, gravel_ground, sand; pick the 1k png Diffuse url) and ambientCG `https://ambientcg.com/api/v2/full_json?type=Material&q=<term>` (download the 1K-JPG zip). Save as Content/Textures/T_<Name>.png (1k), log each in docs/ASSETS.md (name, URL, CC0, author), replace the procedural ones where the real one looks better in compare.png. (3) apply to deck, fence/porch wood, grass ground, stone ring edge, gravel drive. Also free tree meshes (Poly Haven / Quaternius) to replace the sphere crowns. Judge each step with the score AND by looking at compare.png; a texture round that does not raise the score or critic is still kept if the picture is clearly closer, say so in progress.md.
- 2026-12-12: PLUGINS, MCP SERVERS, FREE APPS AND ASSET LIBRARIES (Fab/Epic free content, GASP at Downloads/GASP) ARE ALLOWED TOO if free; log them in docs/ASSETS.md.
- 2026-12-12: DOWNLOADS ARE ALLOWED, including Dragon Ball Z related references and free assets (owner: 'anything and everything that can help'). Use any free asset the Training Yard needs (textures, tree/prop meshes, sky HDRI, asset packs; free licences only) and log each in docs/ASSETS.md. Textures first (fix_plan S8).
- 2026-12-12: First milestone = the Training Yard from `loop/reference/training_yard.jpg` with Manny (~180 cm) walking
  around it at correct proportions, GAS underneath everything. Follow the SPRINT order in `loop/fix_plan.md`.
