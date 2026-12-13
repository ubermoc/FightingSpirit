"""Training Yard (farmstead starting area) - layout generator, contract docs/PLAN.md 3a.

Generate:  python tools/gen_area.py Content/Data/Areas/training_yard.py
Verify:    python Content/Data/Areas/training_yard.py        (prints reprojection errors)
Preview:   python tools/preview_area.py Content/Data/Areas/training_yard.json --cam refcam --out preview.png

Units cm, degrees, Z up, ground Z=0. UE rotators [pitch, yaw, roll]; yaw rotates +X toward +Y.

NOTE (S6, 2026-12-13): "gas_target" (GAS training props, AFSPropTarget): WingChunDummy 500,
HeavyBag 400, StrikePost_1..3 300 - set below on those objects; tools/gen_area.py OBJ_KEYS now passes
gas_target through (visuals overhaul), so regeneration keeps them (gas_props scenario needs them).

HOW THIS WAS LAID OUT
  1. refcam was fitted to the reference (loop/reference/training_yard.jpg, 1344x756) by a grid
     search over (height, pitch, horizontal fov) so that known-size features reproduce their pixel
     extents: the 650 cm sand ring ellipse (865..1235 x 528..678), the 280 cm A-frame, the 180 cm
     striking post and the 115 cm gate, with the horizon pinned at the hazy hill foot (y ~ 53).
     Result: 10 m high, pitch -13 deg, hfov 51 deg.  NOTE: DESIGN.md says "looking down 25-30 deg";
     the picture's own geometry (horizon visible at y~53, ring aspect 0.40) only allows ~13 deg with a
     50-60 deg lens, so the picture wins here.
  2. Every prop is placed by BACK-PROJECTING a picked pixel (its ground contact, or a point at a known
     height) through refcam onto the plane z = h.  Props are then sized from real-world dimensions
     (180 cm character), NOT from pixels; verify() forward-projects the modelled points again and
     prints the pixel error against the picks, which measures how well real sizes fit the picture.
"""
import math

W_IMG, H_IMG = 1344, 756

# ----------------------------------------------------------------------------------------------
# Camera + projection helpers (pinhole, horizontal fov, UE axes: X fwd, Y right, Z up)
# ----------------------------------------------------------------------------------------------
CAM_ORIGIN = [-2800.0, -150.0, 1000.0]
REFCAM = {"pos": CAM_ORIGIN, "rot": [-13.0, 0.0, 0.0], "fov": 51.0}


def _basis(cam):
    p, y = math.radians(cam["rot"][0]), math.radians(cam["rot"][1])
    F = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
    R = (-math.sin(y), math.cos(y), 0.0)
    U = (-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p))
    f = (W_IMG / 2) / math.tan(math.radians(cam["fov"]) / 2)
    return F, R, U, f


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def project(P, cam=REFCAM):
    """World point -> (u, v, depth) in reference pixels."""
    F, R, U, f = _basis(cam)
    d = [P[i] - cam["pos"][i] for i in range(3)]
    z = _dot(d, F)
    return (W_IMG / 2 + f * _dot(d, R) / z, H_IMG / 2 - f * _dot(d, U) / z, z)


def ray(px, cam=REFCAM):
    F, R, U, f = _basis(cam)
    a, b = (px[0] - W_IMG / 2) / f, -(px[1] - H_IMG / 2) / f
    return [F[i] + R[i] * a + U[i] * b for i in range(3)]


def backproject(px, z=0.0, cam=REFCAM):
    """Pixel -> world point where the refcam ray through it meets the plane Z=z."""
    d = ray(px, cam)
    t = (z - cam["pos"][2]) / d[2]
    if t <= 0:
        raise ValueError(f"pixel {px} does not hit plane z={z} in front of the camera")
    return [cam["pos"][i] + t * d[i] for i in range(3)]


def height_for_top(base, top_v, cam=REFCAM):
    """Height above `base` (world) whose projection lands on image row top_v."""
    # v(z) is monotonic only while the point stays in front of the camera (pitch < 0 means very
    # high points go BEHIND it and the projection flips), so cap the search there.
    F = _basis(cam)[0]
    horiz = (base[0] - cam["pos"][0]) * F[0] + (base[1] - cam["pos"][1]) * F[1]
    z_max = cam["pos"][2] + horiz / -F[2] if F[2] < 0 else base[2] + 1e6
    lo, hi = base[2], min(base[2] + 1e6, base[2] + 0.98 * (z_max - base[2]))
    for _ in range(80):
        mid = (lo + hi) / 2
        if project([base[0], base[1], mid], cam)[1] > top_v:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 - base[2]


def width_for_pixels(base, px_w, cam=REFCAM):
    F, R, U, f = _basis(cam)
    return px_w * project(base, cam)[2] / f


# ----------------------------------------------------------------------------------------------
# Picked reference pixels (ground contact unless a z is given). Read off a 25 px grid overlay.
# ----------------------------------------------------------------------------------------------
PICKS = {
    # cabin (porch front posts at ground, gable back corner, eave / apex at known heights)
    "Porch_Post_FL": (140, 482), "Porch_Post_FR": (350, 540), "Cabin_Gable_BackCorner": (585, 450),
    "Cabin_Eave_FL": (102, 382, 230), "Cabin_Eave_FR": (345, 437, 230), "Cabin_Apex_R": (498, 266, 540),
    "Chimney_Base": (515, 495), "Chimney_Top": (507, 232, 615),
    # deck corners at 40 cm
    "Deck_L": (540, 492, 40), "Deck_Front": (690, 545, 40), "Deck_R": (805, 483, 40), "Deck_Back": (650, 435, 40),
    "Deck_Steps_1": (600, 528), "Deck_Steps_2": (762, 515),
    "WingChunDummy": (527, 575),
    "BagFrame_A_L": (749, 437), "BagFrame_A_R": (838, 450), "HeavyBag_Bottom": (790, 425, 90),
    "StrikePost_1": (821, 580), "StrikePost_2": (860, 549), "StrikePost_3": (899, 523),
    "PlumPost_Front0": (688, 625), "PlumPost_Front3": (818, 670),
    "SandRing_L": (865, 604), "SandRing_R": (1235, 604), "SandRing_T": (1050, 528), "SandRing_B": (1050, 678),
    "Pergola_Post_FL": (1052, 495), "Pergola_Post_FR": (1218, 525), "Pergola_Post_BL": (1090, 460), "Pergola_Post_BR": (1248, 490),
    "Agility_Rack_1": (912, 468), "Agility_Rack_2": (988, 487),
    "Gate_L": (472, 625), "Gate_R": (548, 650),
    "PathStone_Start": (440, 676),
    "Willow_1": (790, 242), "Willow_2": (922, 198),
}
TOPS = {"StrikePost_1": 490, "StrikePost_2": 467, "StrikePost_3": 447, "BagFrame_Beam": 337,
        "Willow_1": 138, "Willow_2": 132, "Gate": 572}


def P(name):
    p = PICKS[name]
    return backproject((p[0], p[1]), p[2] if len(p) > 2 else 0.0)


# ----------------------------------------------------------------------------------------------
# Materials: linear RGB albedo. First sampled from the reference (loop/runs/wsC/sample_colors.py), then
# calibrated per material against the reference through the preview renderer's lighting at EV 1.5
# (loop/runs/wsC/calib_colors.py; damped, capped at 0.7; soil and thin props hand-set). The in-engine
# loop should re-check them once UE renders exist (the preview has no GI / tonemapper).
# ----------------------------------------------------------------------------------------------
MATERIALS = {
    # R3: critic palette pass - grass a saturated mid-green (#5f8f3a in linear), cabin walls
    # weathered grey-brown (#7a6a58 lifted a bit for shadow), roof darker brown shingle (#6b5444),
    # chimney pale grey fieldstone (#9a968c), deck grey-brown planks.
    # R7: measured against the render (loop/runs/20261212-195542): gravel rendered (170,155,128)
    # vs ref (134,125,116) -> scale albedo by the sRGB ratio per channel; sand was a touch dark;
    # fence wood and posts rendered dark/cool vs the reference's warm weathered grey-brown;
    # foliage rendered darker than the ref's lit canopy; far hills read pale haze in the ref.
    # R25 (owner step 2, worst cell bottom-centre-right = flat foreground lawn): real CC0 Poly Haven
    # "sparse_grass" (Amal Kumar, 2 m x 2 m scan) as T_GrassLawn; tint keeps this calibrated mean, the scan
    # only adds the reference lawn's patchy straw/green variation. tiling_cm = its real 200 cm size.
    "grass":        {"color": [0.21, 0.21, 0.055], "roughness": 0.95, "texture": "T_GrassLawn", "tiling_cm": 200},
    "grass_shade":  {"color": [0.08, 0.09, 0.02], "roughness": 0.95},
    "pasture":      {"color": [0.22, 0.22, 0.055], "roughness": 0.95, "texture": "T_GrassLawn", "tiling_cm": 200},
    "field_far":    {"color": [0.25, 0.3, 0.1], "roughness": 0.95},
    # R9 (critic: weathered grey-brown, not neutral grey): the R8 render showed cabin walls, fence and
    # pergola cool grey (porch patch (53,57,55) vs ref (63,45,29)) -> lift R, drop B on the main wood.
    # R29 (S8 step 5): porch/pergola timber (posts, beams, rails, gate, plum stumps, dummy arms, bag frame)
    # take the CC0 Poly Haven weathered_planks scan (2 m, dark brown vertical boards) as T_PorchWood; raw scan
    # (no high-pass - unlike the deck, its tone is even, no stain camouflage) with the mean-preserving tint
    # keeping the calibrated colours. Grain runs vertical on vertical faces, along horizontal members' sides.
    "wood":         {"color": [0.46, 0.38, 0.29], "roughness": 0.85, "texture": "T_PorchWood", "tiling_cm": 200},
    "wood_sun":     {"color": [0.42, 0.3, 0.2], "roughness": 0.85, "texture": "T_PorchWood", "tiling_cm": 200},
    # R24 (S8 step 3, owner 2026-12-13 "textures are the job"): cabin walls get the tiling plank albedo.
    # FSAreaBuilder instances M_FS_Textured and keeps "color" as the MEAN (tint = color / mean(texture)),
    # so this is the calibrated "wood" average plus plank bands/gaps/grain; tiling_cm = world cm per tile
    # (8 planks per tile -> 25 cm siding boards). Own material so the wing-chun dummy keeps flat "wood".
    # R26 (owner step 2): real CC0 scan replaces procedural T_Wood - Poly Haven dark_planks (weathered grey
    # boards, 2 m scan) rotated 90 deg so the boards run VERTICAL like the ref board siding (the triplanar maps
    # image v to world Z on walls). A/B: T_Wood 63.00 -> dark_planks 63.02; weathered_plank_siding @157 63.01.
    "wood_cabin":   {"color": [0.46, 0.38, 0.29], "roughness": 0.85, "texture": "T_CabinSiding", "tiling_cm": 200},
    # R13 (worst cells): every fence line rendered cool grey (lit rail ~ (150,150,145) vs the ref's
    # warm weathered brown ~ (170,150,110)-(220,200,170)); "wood" is too desaturated for the rails.
    # fence_wood = warmer, slightly lighter than wood_sun so split-rail reads like the reference.
    # R27 (S8 step 5, worst cell bottom-centre-right = the near fence): CC0 Poly Haven old_planks_02 (weathered
    # grey boards, 2 m scan). Posts keep the boards vertical (grain up the post); rails use the same scan rotated
    # 90 deg so the grain runs ALONG the rail (the triplanar maps image u to world X/Y on side faces).
    "fence_wood":   {"color": [0.44, 0.32, 0.2], "roughness": 0.9, "texture": "T_FencePost", "tiling_cm": 200},
    # R21 (worst cell bottom-centre-right): the slim rails still threw a long dark shadow wedge across
    # the near grass while the reference fence casts almost none (hazy high sun). Same warm albedo as
    # fence_wood but cast_shadow:false - posts keep their small soft shadows, rails stop wedging.
    "fence_rail":   {"color": [0.44, 0.32, 0.2], "roughness": 0.9, "cast_shadow": False,
                     "texture": "T_FenceRail", "tiling_cm": 200},
    # R7b: deck rendered (90,100,102) vs ref (123,122,118) -> lift toward a light neutral plank grey;
    # R9: still rendered (94,111,124) vs ref (136,134,132) -> the lift was not enough and stayed cool;
    # scale toward the ref's light warm plank (per-channel ratio, capped)
    # R14 (top-10 #4): the lit top still rendered COOL (133,143,145) vs ref (137,135,132), the shaded
    # left (98,113,117) vs (94,93,90) and the front face/steps even cooler -> divide the albedo by the
    # measured per-channel ratio (~0.93,1.05,1.10) so the top lands warm like the reference planks.
    # R27 (S8 step 5): CC0 Poly Haven weathered_brown_planks (1.8 m scan, ~15 cm boards) on the deck + porch floor,
    # converted to GREY luminance and high-passed (48 px wrap blur removed): the raw scan's grey/brown stain
    # patches turned into a blue-brown camouflage under the warm mean-preserving tint (63.03 but clearly wrong);
    # grey high-pass = the calibrated warm grey with fine grain only (63.02), like the ref's weathered deck.
    "wood_deck":    {"color": [0.62, 0.48, 0.37], "roughness": 0.8, "texture": "T_DeckPlanks", "tiling_cm": 180},
    # R14 (top-10 #4): the ref deck top shows fine dark plank seams along the long axis; a dedicated
    # warm brown reads as the seam lines (wood_dark is too black/green for 2 px trim).
    "deck_seam":    {"color": [0.3, 0.23, 0.16], "roughness": 0.9},
    "wood_porch":   {"color": [0.52, 0.4, 0.28], "roughness": 0.85, "texture": "T_PorchWood", "tiling_cm": 200},
    "wood_dark":    {"color": [0.057, 0.057, 0.013], "roughness": 0.9},
    # R36 (S1 pergola): the dense slat mat put the pergola interior + back wall in shadow while the
    # ref's wall face and bench read sun-lit warm; same albedo as "wood" but cast_shadow:false so the
    # roof stops shading its own bay (also removes the overview zebra band, top-10 #6).
    "wood_nocast":  {"color": [0.46, 0.38, 0.29], "roughness": 0.85, "cast_shadow": False,
                     "texture": "T_PorchWood", "tiling_cm": 200},
    # R24 (S8 step 3): roof slopes + side-porch roof take the staggered shingle albedo (same mean colour).
    # A/B tiling: 200 cm (25 cm courses) read busy/aliased at refcam, 62.83; 300 cm (37 cm courses) 62.87.
    # R26: ambientCG RoofingTiles015A (CC0 asphalt shingle tabs, 2.9 m) replaces procedural T_Shingle; score
    # flat (63.02 both) but its fine tab grain no longer fights the Roof_Course strips with a second stripe.
    "shingle":      {"color": [0.34, 0.24, 0.17], "roughness": 0.9, "texture": "T_RoofShingle", "tiling_cm": 290},
    # R15 (critic: roof reads flat tan vs the ref's weathered brown shingle): the ref slopes carry
    # horizontal shingle courses; a darker warm strip per course reads as the course lines at refcam
    # distance. Same recipe as the R14 deck seams (soft+warm trim gains, hard near-black costs).
    "shingle_seam": {"color": [0.28, 0.19, 0.12], "roughness": 0.9},
    # R9: chimney rendered (56,67,70) cool vs ref (73,68,59) warm stone -> lift + warm the fieldstone
    # R28: CC0 Poly Haven "rock_wall" (2 m scan) as T_ChimneyStone - fieldstone grain on the shaft/base.
    "fieldstone":   {"color": [0.42, 0.39, 0.34], "roughness": 0.95, "texture": "T_ChimneyStone", "tiling_cm": 200},
    # R9 tried a warmer stone (0.58,0.5,0.4): ring stones matched (191,169,135 vs 195,157,117) but the
    # global score slipped -> reverted; the cool cast is lighting, not albedo.
    "stone_light":  {"color": [0.55, 0.52, 0.46], "roughness": 0.9},
    # R19 (worst cell bottom-centre-right): the ring border rendered as sparse cool-blue eggs vs the
    # ref's close-set warm pebble band. Dedicated mat a touch warmer than stone_light (R9's global
    # stone warming was reverted; a ring-only mat can warm the band without touching the chimney cap).
    # R21: the band still read cool-blue in render (stones ~ (150,155,160) vs ref warm pebbles);
    # the R19 warming lever (+0.05) gained 62.67 -> 62.70, so lift again along the same direction.
    # R32: CC0 Poly Haven "clean_pebbles" (Charlotte Baglioni, 2 m scan) as T_RingPebbles - the ref band is
    # close-set pale pebbles; grain + mean-preserving tint keeps the R19/R21 warm calibration.
    "stone_ring":   {"color": [0.6, 0.545, 0.42], "roughness": 0.95, "texture": "T_RingPebbles", "tiling_cm": 200},
    # R25: CC0 Poly Haven "sand_01" (Rob Tuytel, 1.5 m scan) as T_SandRing - trampled patchy sand like the ref ring.
    "sand":         {"color": [0.72, 0.47, 0.27], "roughness": 1.0, "texture": "T_SandRing", "tiling_cm": 150},
    # R28: CC0 Poly Haven "gravel" (Dimitrios Savva, 2 m scan) as T_GravelDrive - drive gravel grain.
    "gravel":       {"color": [0.216, 0.2, 0.194], "roughness": 1.0, "texture": "T_GravelDrive", "tiling_cm": 200},
    "path_stone":   {"color": [0.4, 0.34, 0.22], "roughness": 0.95},
    "soil":         {"color": [0.32, 0.21, 0.09], "roughness": 1.0},
    "crop":         {"color": [0.36, 0.41, 0.08], "roughness": 0.9},
    "crop_blue":    {"color": [0.34, 0.37, 0.11], "roughness": 0.9},
    # R3: far tree lines read as dark green blobs against the reference's pale haze: lift them
    # toward a grey-green so the aerial fog can fade them further (top-left / upper-right worst regions).
    # R7: ref canopy lit (86,96,47) vs render darker -> lift foliage; ref far hills are pale haze.
    # R7b: canopies still rendered dark (56,68,40 vs ref 73,85,55) -> lift again; ref tree line /
    # hills are a pale haze (188,197,200 / 161,173,171) vs render 164/131 -> lift far mats further.
    # R31 (critic: hazy sky): the ref far tree line (v 80-130 px) is olive (G>R>B, e.g. (120,131,117),
    # (58,76,64)); the old B~G tint rendered the band teal (93,113,114). Olive + a lift toward the
    # ref's hazy mid-tone so the band stops reading as a dark blue-teal slab under the sky.
    "foliage_dark": {"color": [0.3, 0.38, 0.18], "roughness": 0.9},
    "foliage":      {"color": [0.33, 0.4, 0.1], "roughness": 0.9},
    # R13: the ref fence-line bush clump is a DARK saturated yellow-green (lit leaves ~ (140,150,80)
    # sRGB, shaded ~ (60,70,25) -> G >> B always). "foliage" renders (186,188,101) too bright and
    # "foliage_dark" has B ~ G so it renders teal. bush = half foliage, strongly yellow-green.
    "bush":         {"color": [0.13, 0.18, 0.03], "roughness": 0.9},
    "willow":       {"color": [0.36, 0.42, 0.09], "roughness": 0.9},
    # R9 (critic: aerial haze on the background): the top band rendered (170,179,184) vs the ref's
    # pale haze (237,238,239) -> lift the far mats toward the haze tone.
    # R37 (critic: hazy pale hills): the far mats rendered as a saturated blue-grey slab with a crisp
    # top edge vs the ref's faint warm haze -> pull both toward the fog tone (slightly warm, less blue).
    "foliage_far":  {"color": [0.73, 0.76, 0.73], "roughness": 1.0},
    "hills":        {"color": [0.81, 0.82, 0.77], "roughness": 1.0},
    # R43 (top-10 #1, critic "layered rolling hills"): the ref horizon band is not one flat pale
    # sheet - above the dark tree line it carries a green-grey MID ridge (ref v66-90 rows read
    # (124-176,136-181,119-172), greener than the pale far ridge tops) in front of the palest
    # ridge. hills_mid sits between foliage_far and foliage_dark so the band gains a ridge line.
    "hills_mid":    {"color": [0.42, 0.5, 0.38], "roughness": 1.0},
    "canvas":       {"color": [0.55, 0.47, 0.36], "roughness": 0.8},
    "rope":         {"color": [0.34, 0.21, 0.1], "roughness": 0.9},
    "glass_dark":   {"color": [0.03, 0.03, 0.035], "roughness": 0.3},
    "flowers":      {"color": [0.7, 0.392, 0.467], "roughness": 0.8},
    "flowers_y":    {"color": [0.7, 0.525, 0.087], "roughness": 0.8},
    "metal":        {"color": [0.2, 0.2, 0.21], "roughness": 0.5},
    "bucket_blue":  {"color": [0.05, 0.15, 0.4], "roughness": 0.6},
    # R12: the three striking posts throw long hard shadows that stripe the sand ring (worst scorer cell,
    # bottom-centre-right) while the reference ring is clean sand (its post shadows stay short/soft on the
    # grass). Same albedo/roughness as wood_sun/rope, but cast_shadow:false so the posts stop banding the
    # ring. Sun yaw/elevation cannot fix it (any angle that clears the ring flips the whole lighting).
    "wood_post":    {"color": [0.42, 0.3, 0.2], "roughness": 0.85, "cast_shadow": False,
                     "texture": "T_FencePost", "tiling_cm": 200},
    "rope_post":    {"color": [0.34, 0.21, 0.1], "roughness": 0.9, "cast_shadow": False},
}

# ----------------------------------------------------------------------------------------------
# R30 (owner 2026-12-13): crown primitives -> real tree/bush meshes. CC0 Quaternius "Ultimate
# Stylized Nature Pack" (Content/ThirdParty/QuaterniusStylizedNature, imported headless by
# Content/Data/import_nature_pack.py into /Game/Meshes/Nature). gen_area.py's frozen OBJ_KEYS
# whitelist only lets values ride in `mat`, so a mesh object carries the asset path as its mat:
# FSAreaBuilder (FFSAreaObject::Mesh) loads it as a StaticMesh scaled from bounds to `size`, and
# the materials entry under the same key supplies the tint (the pack's meshes ship untextured).
# ----------------------------------------------------------------------------------------------
MESHES = {
    "tree": ["/Game/Meshes/Nature/SM_NormalTree_1", "/Game/Meshes/Nature/SM_NormalTree_2", "/Game/Meshes/Nature/SM_NormalTree_3"],
    "bush": "/Game/Meshes/Nature/SM_Bush",
}

# R46 bug fix (top-10 #2, neon shard piles): mesh_mat() registers a mesh-path material key only
# on its FIRST caller, so the right-edge "foliage" bed silently pinned the SM_Bush tint for every
# mound - including the dark fence-line clumps R13 designed - and lit leaf cards rendered
# (185,188,105) vs the ref's lit clumps (127-150, 93-150, 37-80) sampled at the same bed pixels.
# Per-channel sRGB ratio 0.72/0.74/0.68 -> linear 0.49/0.51/0.42 x the foliage albedo gives the
# measured dark tint; registering the key explicitly here makes every mesh_mat(SM_Bush, ..) call
# a no-op on the intent instead of first-caller-wins. One tint per mesh path is the frozen
# gen_area contract (obj mat doubles as the mesh path), so the mound beds share it by design.
MATERIALS[MESHES["bush"]] = {"color": [0.16, 0.2, 0.04], "roughness": 0.9}


def mesh_mat(path, tint):
    """Register the tint material under the mesh-path key (gen_area requires mat to be a materials key)."""
    if path not in MATERIALS:
        src = MATERIALS[tint]
        MATERIALS[path] = {"color": list(src["color"]), "roughness": src.get("roughness", 0.9)}
    return path

# ----------------------------------------------------------------------------------------------
# Visuals overhaul (owner 2026-12-13): yard ARCHITECTURE = own procedural Blender meshes
# (scripts/blender/arch/*.py -> Content/Data/import_yard_meshes.py -> /Game/Meshes/Yard/Arch), with
# their own per-slot MI_<slot> materials ("native": true). They replace the primitive cabin, side
# deck, fences + gate, pergola frame/roof and stepping stones.
# ARCH_BOUNDS = mesh-local bounds in UE axes (cm) from the import report (import_yard_meshes_out.json
# "min_cm"/"max_cm"; Blender +Y -> UE -Y, so every mesh's FRONT is UE +Y). place_mesh() turns a
# pivot placement into FSAreaBuilder's (bounds-centre pos, size) contract at real size.
# ----------------------------------------------------------------------------------------------
ARCH = "/Game/Meshes/Yard/Arch/"
ARCH_BOUNDS = {
    "SM_Cabin": ((-443.5, -428.0, -1.3), (733.5, 589.6, 800.3)),
    "SM_Cabin_Door": ((-127.1, 294.0, 46.0), (-37.9, 304.0, 249.5)),
    "SM_Cabin_PorchRail": ((-398.5, 303.5, 45.0), (398.5, 496.5, 140.0)),
    "SM_SideDeck": ((-253.9, -175.0, 0.0), (306.0, 231.0, 40.2)),
    "SM_Pergola": ((-283.2, -220.8, -0.1), (278.1, 238.4, 299.2)),
    "SM_Fence_Post": ((-8.3, -6.9, -0.1), (7.7, 8.6, 115.1)),
    "SM_Fence_SplitRail_2": ((-7.9, -9.6, -0.1), (253.0, 7.3, 114.9)),
    "SM_Fence_SplitRail_3": ((-7.0, -7.7, -0.1), (253.0, 8.0, 115.0)),
    "SM_Gate_Plank": ((-2.0, -1.2, 4.0), (99.9, 5.0, 110.2)),
    "SM_SteppingStone_1": ((-22.5, -23.2, -6.0), (21.0, 23.4, 3.4)),
    "SM_SteppingStone_2": ((-25.4, -23.8, -6.0), (25.0, 24.7, 3.4)),
    "SM_SteppingStone_3": ((-21.8, -25.0, -6.0), (22.4, 22.8, 3.4)),
    "SM_SteppingStone_4": ((-23.5, -24.5, -6.0), (22.3, 25.7, 3.4)),
}
# arch meshes whose rotated bounds also clear the lawn scatter (fence bays / posts stay grassy)
ARCH_GRASS_EXCLUDE = ("SM_Cabin", "SM_SideDeck", "SM_Pergola", "SM_SteppingStone_")


# The imported MI_<slot> tints are the brief's sRGB hexes, which render ~2x too dark under this scene's
# calibrated sun/EV (first mesh render: walls/fence/chimney read near-black-brown vs the ref's light
# weathered grey-brown). Per-slot overrides swap the wood/stone/roof slots to area materials on the SAME
# M_FS_Textured scans + tiling, tinted with the scene-calibrated means used by the old primitives
# (wood_cabin, shingle, fieldstone, wood_deck, fence_wood); trim, glass, metal, backing, thatch stay native.
# Second pass (patch means ref vs render, half the sRGB^2.2 ratio): siding/chimney/posts/fence rendered
# cool grey in the skylit shade ((56,62,61) gable vs ref (61,55,47); chimney (65,73,75) vs (81,76,66);
# rail/gate (67,67,59) vs (96,77,56)) -> warmer, lighter tints; the deck read too white -> mid value.
ARCH_SLOT_MATS = {
    "wood_siding":     {"color": [0.51, 0.36, 0.24], "roughness": 0.85, "texture": "T_CabinSiding", "tiling_cm": 200},
    "roof_shingle":    {"color": [0.34, 0.24, 0.17], "roughness": 0.9, "texture": "T_RoofShingle", "tiling_cm": 290},
    "stone_chimney":   {"color": [0.53, 0.41, 0.3], "roughness": 0.95, "texture": "T_ChimneyStone", "tiling_cm": 200},
    "wood_deck":       {"color": [0.56, 0.47, 0.38], "roughness": 0.8, "texture": "T_DeckPlanks", "tiling_cm": 180},
    "wood_post":       {"color": [0.6, 0.42, 0.26], "roughness": 0.85, "texture": "T_FencePost", "tiling_cm": 100},
    "wood_fence_post": {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FencePost", "tiling_cm": 100},
    "wood_rail":       {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FenceRail", "tiling_cm": 100},
    "wood_gate":       {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FenceRail", "tiling_cm": 100},
}
ARCH_MESH_SLOTS = {
    "SM_Cabin": ("wood_siding", "roof_shingle", "stone_chimney", "wood_deck", "wood_post"),
    "SM_Cabin_PorchRail": ("wood_post",),
    "SM_SideDeck": ("wood_deck", "wood_post"),
    "SM_Pergola": ("wood_post", "wood_rail"),
    "SM_Fence_Post": ("wood_fence_post",),
    "SM_Fence_SplitRail_2": ("wood_fence_post", "wood_rail"),
    "SM_Fence_SplitRail_3": ("wood_fence_post", "wood_rail"),
    "SM_Gate_Plank": ("wood_gate",),
}


def arch_mat(mesh):
    """Native material key for an arch mesh (imported MI_<slot> materials + calibrated slot overrides)."""
    path = ARCH + mesh
    if path not in MATERIALS:
        m = {"color": [1.0, 1.0, 1.0], "roughness": 0.85, "native": True}
        slots = {}
        for s in ARCH_MESH_SLOTS.get(mesh, ()):
            MATERIALS.setdefault("arch_" + s, dict(ARCH_SLOT_MATS[s]))
            slots[s] = "arch_" + s
        if slots:
            m["slots"] = slots
        MATERIALS[path] = m
    return path


def rot_z(yaw, p):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def place_mesh(name, mesh, pivot, yaw, scale=(1.0, 1.0, 1.0), collide=True):
    """Place an arch mesh by its PIVOT (world xy[z], yaw). FSAreaBuilder positions a mesh by its world
    bounds centre and scales each LOCAL axis to `size` (Loc = pos - Rot(origin * scale)), so pos =
    pivot + Rz(yaw)(local bounds centre * scale) and size = local bounds size * scale, for any yaw."""
    mn, mx = ARCH_BOUNDS[mesh]
    size = [(mx[i] - mn[i]) * scale[i] for i in range(3)]
    c = rot_z(yaw, [(mx[i] + mn[i]) / 2 * scale[i] for i in range(3)])
    pz = pivot[2] if len(pivot) > 2 else 0.0
    return add("cube", (pivot[0] + c[0], pivot[1] + c[1], pz + c[2]), size, arch_mat(mesh), (0, yaw, 0), name, collide)


def mesh_point(pivot, yaw, p):
    """World point of a mesh-local point (for expectations / dependent placements)."""
    q = rot_z(yaw, p)
    return [pivot[0] + q[0], pivot[1] + q[1], (pivot[2] if len(pivot) > 2 else 0.0) + q[2]]


ENV = {
    # warm sun from back-left: light travels toward camera-right (yaw 135), 32 deg above horizon.
    # R1: 14 deg + EV 1.5 rendered ~4x too dark with shadows covering the right half (score 28 -> 55 after fix)
    # Units (orchestrator decision, PLAN 3a): sun_intensity = LUX of the UE directional light,
    # exposure_ev = manual EV100. 10 lux @ EV100 1.5 puts a sunlit albedo at ~1:1 on screen
    # (10/pi / (1.2 * 2^1.5) ~= 0.94). Starting point only: the area loop tunes both from real renders.
    # R3 (critic): sun lower (~25 deg) behind the yard's left, lights toward camera-right (same yaw),
    # warmer ~4500 K, more sky fill and light haze so far hills / orchard fade and shadows stay soft.
    "sun_pitch": -25.0, "sun_yaw": 135.0, "sun_intensity": 14.0, "sun_color": [1.0, 0.93, 0.83],
    # R12 A/B (reverted): sky 2.0->3.0 lifted the whole image ("render too bright" x2 cells) and the score
    # fell 61.95->60.26 while the ring band cell barely moved (0.4832->0.4725). The bands are structural
    # thin hard lines, not merely over-dark, so ambient fill cannot remove them. Keep 2.0.
    # R31 (critic: hazy morning sky): the render's horizon band read dark blue-teal vs the ref's pale
    # warm haze (ref hills (188,197,200)/(161,173,171), ref sky ~ (237,238,239)); denser pale-warm
    # height fog fades the hills / far tree line into the haze like the reference morning.
    "sky_intensity": 2.0, "fog_density": 0.012, "fog_height_falloff": 0.2, "fog_color": [0.87, 0.85, 0.78],
    "exposure_ev": 0.6,
}

# ----------------------------------------------------------------------------------------------
# Builder helpers
# ----------------------------------------------------------------------------------------------
OBJ = []
EXPECT = []      # (label, modelled world point, picked pixel)
_counts = {}


def r1(v):
    return [round(float(x), 1) for x in v]


def add(shape, pos, size, mat, rot=(0, 0, 0), name=None, collide=True):
    o = {}
    if name:
        o["name"] = name
    o.update({"shape": shape, "pos": r1(pos), "rot": r1(rot), "size": r1(size), "mat": mat, "collide": bool(collide)})
    OBJ.append(o)
    return o


def expect(label, world, pick_name=None, px=None):
    if px is None:
        p = PICKS[pick_name or label]
        px = (p[0], p[1])
    EXPECT.append((label, list(world), px))


class Frame:
    """Local frame on the ground: x = forward(yaw), y = right, z = up."""
    def __init__(self, origin, yaw):
        self.o, self.yaw = origin, yaw
        self.c, self.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def w(self, x, y, z=0.0):
        return [self.o[0] + x * self.c - y * self.s, self.o[1] + x * self.s + y * self.c, self.o[2] + z]

    def box(self, name, x, y, z, sx, sy, sz, mat, shape="cube", pitch=0.0, roll=0.0, yaw=0.0, collide=True):
        """(x,y,z) = local centre."""
        return add(shape, self.w(x, y, z), (sx, sy, sz), mat, (pitch, self.yaw + yaw, roll), name, collide)


def seg_box(name, a, b, z, thick, height, mat, collide=True):
    """Horizontal beam from ground points a->b at centre height z."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    return add("cube", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (L, thick, height), mat, (0, yaw, 0), name, collide)


def nxt(prefix):
    _counts[prefix] = _counts.get(prefix, 0) + 1
    return f"{prefix}_{_counts[prefix]}"


YARD_YAW = 34.0   # cabin, deck, pergola and A-frame all share this axis (measured from the picks)


# ----------------------------------------------------------------------------------------------
# Layout
# ----------------------------------------------------------------------------------------------
def build_ground():
    g = P("SandRing_T")
    add("plane", (g[0] + 20000, g[1], 0), (600000, 600000, 1), "pasture", name="Ground")
    # mown yard lawn around the training area (slightly greener than the pasture)
    yard = Frame(backproject((800, 560)), YARD_YAW)
    yard.box("Yard_Lawn", 300, 0, 0.5, 4400, 3800, 1, "grass", shape="plane", collide=False)
    front = Frame(backproject((300, 700)), YARD_YAW)
    front.box("Front_Lawn", -400, 0, 0.4, 2200, 3600, 1, "grass", shape="plane", collide=False)
    # far crop strips (left background) and bright meadows
    for i, (px, sx, sy, m) in enumerate([((330, 186), 6000, 2600, "field_far"), ((330, 165), 7000, 1500, "soil"),
                                          ((760, 150), 9000, 6000, "field_far"), ((990, 130), 9000, 5000, "pasture")]):
        add("plane", backproject(px), (sx, sy, 1), m, (0, -8, 0), name=f"Field_{i + 1}", collide=False)
    # gravel drive: lower-left, enters toward the porch steps
    # its right edge runs through picked pixels (215,565) -> (420,756); 5 m wide, it leaves the frame
    # on the left and toward the camera, and stops at the flower bed in front of the porch
    a, b = backproject((215, 565)), backproject((420, 756))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                        # perpendicular pointing left (away from the yard)
    if nx * (-1) + ny * (-1) < 0:
        nx, ny = -nx, -ny
    far_c = [a[0] + nx * 250, a[1] + ny * 250]
    near_c = [far_c[0] + ux * 2600, far_c[1] + uy * 2600]
    seg_box("GravelDrive", far_c, near_c, 1.0, 500, 2, "gravel", collide=False)
    # stepping-stone path (brief 4: flat irregular ~45 cm slabs): porch steps -> drive, and gate ->
    # foreground. Overhaul: the four SM_SteppingStone meshes (6 cm buried, top 3 cm proud), yaw jittered.
    def stone(name, px, k):
        place_mesh(name, f"SM_SteppingStone_{k % 4 + 1}", backproject(px), (k * 37) % 90 - 45 + YARD_YAW, collide=False)
    k = 0
    for px in [(150, 556), (180, 551), (212, 560)]:
        stone(nxt("PathStone"), px, k)
        k += 1
    for px in [(500, 648), (470, 660), (440, 676), (410, 690), (430, 708)]:
        if px == PICKS["PathStone_Start"]:
            stone("PathStone_Start", px, k)
            expect("PathStone_Start", [*backproject(px)[:2], 0])
        else:
            stone(nxt("PathStone"), px, k)
        k += 1


# Hero cabin = SM_Cabin (+ SM_Cabin_Door, SM_Cabin_PorchRail; all three share ONE pivot = ground centre
# of the 8 x 6 m enclosed footprint). Mesh-local (UE axes): walls x +-400, y +-300, porch to y +500
# (front = +Y), ridge along X at y=0 (36 deg, one slope over cabin + porch), gable + fieldstone
# chimney on +X, rear wing + stoop behind it (x 400..700, y -90..-390), porch floor 45 cm, steps at the
# left-front. CABIN_YAW aims the front at the camera (+Y -> -yard axis) with +X toward the deck; the
# extra 3 deg and the pivot come from a least-squares fit of the mesh's porch posts, eaves and chimney
# base to the picks (yaw 124 -> 127 halves the FL post / eave error). The mesh
# is real-size (ridge ~6.2 m, chimney top ~7.75 m): the old 5.4 m apex / 6.15 m chimney picks were
# height GUESSES, so Cabin_Apex_R / Chimney_Top keep a ~45 / ~75 px residual (verify()).
CABIN_YAW = YARD_YAW + 93.0
CABIN_FEATS = {"Porch_Post_FR": (392, 490, 0), "Porch_Post_FL": (-392, 490, 0),
               "Cabin_Eave_FL": (-440, 540, 225), "Cabin_Eave_FR": (440, 540, 225),
               "Cabin_Apex_R": (440, 0, 625), "Chimney_Base": (445, 70, 0), "Chimney_Top": (440, 0, 775)}
DECK_OFFSET = (775.0, 90.0)     # deck pivot in cabin-mesh coords: back edge at the wing wall. Designed x 745; the
                                # ref span (px 545..805) wants ~915, but past ~775 the step box enters the start
                                # walk line (yaw 86.9, smoke / walk_ring), so 775 = furthest walk-clear spot


def build_cabin():
    fr = P("Porch_Post_FR")
    off = rot_z(CABIN_YAW, CABIN_FEATS["Porch_Post_FR"])
    piv = [fr[0] - off[0], fr[1] - off[1], 0.0]       # the mesh's front-right porch post on its pick
    place_mesh("Cabin_Body", "SM_Cabin", piv, CABIN_YAW)
    place_mesh("Cabin_Door", "SM_Cabin_Door", piv, CABIN_YAW)          # 203.5 cm leaf (proportions)
    place_mesh("Porch_Rail", "SM_Cabin_PorchRail", piv, CABIN_YAW)     # 95 cm above the 45 cm floor
    # flower pot on the porch floor (left end, against the wall)
    add("cylinder", mesh_point(piv, CABIN_YAW, (-340, 335, 65)), (40, 40, 40), "flowers", name="Porch_Pot_1", collide=False)
    for n, p in CABIN_FEATS.items():
        expect(n, mesh_point(piv, CABIN_YAW, p))
    return piv


def build_deck(cab_piv):
    # brief 2: SM_SideDeck (5 x 3.5 m, 40 cm, planks along the long X axis = cabin right, two step
    # boxes) against the rear wing under the stoop. First render: the deck's wood_deck tint (0.62,0.48,0.37)
    # read near-white on the plank mesh vs the ref's mid weathered grey -> slot tint lowered to (0.5,0.42,0.34). The old
    # Deck_* picks sit ~2 m further back, which would push the platform into the wing (verify()).
    piv = mesh_point(cab_piv, CABIN_YAW, (*DECK_OFFSET, 0))
    place_mesh("Deck", "SM_SideDeck", piv, CABIN_YAW)
    add("cylinder", mesh_point(piv, CABIN_YAW, (-180, -110, 60)), (40, 40, 40), "flowers", name="Porch_Pot_2", collide=False)
    for n, p in (("Deck_L", (-250, 175, 40)), ("Deck_Front", (250, 175, 40)), ("Deck_R", (250, -175, 40)), ("Deck_Back", (-250, -175, 40))):
        expect(n, mesh_point(piv, CABIN_YAW, p))


def build_training():
    # wing-chun dummy: ~160 cm wooden body on a short post, three arms and a bent leg
    d = P("WingChunDummy")
    wc = Frame(d, YARD_YAW + 180)
    wc.box("WingChunDummy", 0, 0, 80, 30, 30, 160, "wood_sun", shape="cylinder")["gas_target"] = 500
    wc.box("WingChunDummy_Arm_1", 25, -10, 120, 6, 6, 50, "wood", shape="cylinder", pitch=80, yaw=-15)
    wc.box("WingChunDummy_Arm_2", 25, 10, 120, 6, 6, 50, "wood", shape="cylinder", pitch=80, yaw=15)
    wc.box("WingChunDummy_Arm_3", 25, 0, 95, 6, 6, 45, "wood", shape="cylinder", pitch=95)
    wc.box("WingChunDummy_Leg", 30, 0, 40, 8, 8, 60, "wood", shape="cylinder", pitch=40)
    wc.box("WingChunDummy_Foot", 0, 0, 3, 70, 70, 6, "wood_dark")
    expect("WingChunDummy", d)

    # A-frame with the heavy bag: 280 cm tall, beam 300 cm, bag 110 cm tall with its bottom at 90 cm
    a, b = P("BagFrame_A_L"), P("BagFrame_A_R")
    mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0]
    beam_yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    af = Frame(mid, beam_yaw)        # x along beam, y across (leg spread)
    HALF, SPREAD, HGT = 140.0, 85.0, 280.0
    leg_len = math.hypot(SPREAD, HGT)
    tilt = math.degrees(math.atan2(SPREAD, HGT))
    for i, (x, s) in enumerate([(-HALF, -1), (-HALF, 1), (HALF, -1), (HALF, 1)]):
        af.box(f"BagFrame_Leg_{i + 1}", x, s * SPREAD / 2, HGT / 2, 14, 14, leg_len, "wood_sun", roll=s * tilt)
    af.box("BagFrame_Beam", 0, 0, HGT - 8, 2 * HALF + 40, 16, 16, "wood_sun")
    af.box("BagFrame_Brace", 0, 0, 40, 2 * HALF, 10, 10, "wood", collide=False)
    # R3 (critic): bag ~110 cm long, bottom still ~90 cm above ground
    af.box("HeavyBag", 0, 0, 90 + 55, 40, 40, 110, "canvas", shape="cylinder")["gas_target"] = 400
    af.box("HeavyBag_Chain", 0, 0, 236, 3, 3, 72, "metal", shape="cylinder", collide=False)
    expect("BagFrame_A_L", af.w(-HALF, 0, 0))
    expect("BagFrame_A_R", af.w(HALF, 0, 0))
    expect("HeavyBag_Bottom", af.w(0, 0, 90))
    expect("BagFrame_Beam", af.w(0, 0, HGT), px=(795, TOPS["BagFrame_Beam"]))

    # striking posts: 180 / 165 / 150 cm, rope-wrapped middle
    # R9 (critic: 120-180 cm wrapped posts; ref posts read chunky): 24 -> 30 cm shafts, 28 -> 36 wrap
    # R12: wood_post/rope_post = same look, cast_shadow:false (their hard shadows banded the sand ring)
    for i, hgt in enumerate([180, 165, 150]):
        n = f"StrikePost_{i + 1}"
        p = P(n)
        add("cylinder", (p[0], p[1], hgt / 2), (30, 30, hgt), "wood_post", name=n)["gas_target"] = 300
        add("cylinder", (p[0], p[1], hgt * 0.55), (36, 36, hgt * 0.5), "rope_post", collide=False)
        expect(n, p)
        expect(n + "_Top", (p[0], p[1], hgt), px=(PICKS[n][0], TOPS[n]))

    # plum-blossom posts: 3 rows x 4 stumps, 50..100 cm
    a, b = P("PlumPost_Front0"), P("PlumPost_Front3")
    ux, uy = (b[0] - a[0]) / 3, (b[1] - a[1]) / 3            # along a row
    L = math.hypot(ux, uy)
    vx, vy = uy / L * 95, -ux / L * 95                        # perpendicular, away from the camera
    if vx < 0:
        vx, vy = -vx, -vy
    heights = [100, 85, 70, 90, 60, 95, 75, 55, 80, 65, 90, 50]
    k = 0
    for r in range(3):
        for c in range(4):
            x, y = a[0] + ux * c + vx * r, a[1] + uy * c + vy * r
            h = heights[k]
            k += 1
            # R9: ref stumps read chunkier than 22 cm -> 26 cm (heights stay in the 50-100 spec)
            add("cylinder", (x, y, h / 2), (26, 26, h), "wood_sun", name=f"PlumPost_{k}")
    expect("PlumPost_Front0", a)
    expect("PlumPost_Front3", b)

    # sand sparring ring: 650 cm sand disc, rounded stones on a 340 cm radius
    # R7: ref border is a close-set band of pale pebbles; 30 x (42,36,18) read as sparse blobs.
    # R7c note: 36 larger (46,40,20) warm stones looked closer but scored worse (61.37 vs 61.56)
    # - the scorer prefers the smaller close-set ring; keep 40 x (30,26,13).
    cx, cy = _fit_ring_centre()
    add("cylinder", (cx, cy, 2), (650, 650, 4), "sand", name="SandRing", collide=False)
    # R19 (worst cell bottom-centre-right): 40 stones on r340 left ~23 cm grass gaps, so the border
    # read as sparse blue eggs; the ref band is close-set pebbles. 56 stones at the same small size
    # (R7c: the scorer prefers small stones) close the gaps to ~8 cm.
    NSTONE = 56
    for i in range(NSTONE):
        t = 2 * math.pi * i / NSTONE
        # R10: collide=False - the pebble border was the only decorative trim with collision;
        # the walking player was shoved up ~5 cm on it (loc.z 92.1 -> 96.9, height 175.6 -> 157.4),
        # tripping every walk-path measurement. Flat trim, like SandRing/PathStone: no collision.
        add("sphere", (cx + 340 * math.cos(t), cy + 340 * math.sin(t), 6), (30, 26, 13), "stone_ring",
            (0, math.degrees(t), 0), name=f"RingStone_{i + 1}", collide=False)
    for n, ang in (("SandRing_L", None), ("SandRing_R", None), ("SandRing_T", None), ("SandRing_B", None)):
        pts = [project((cx + 345 * math.cos(2 * math.pi * j / 180), cy + 345 * math.sin(2 * math.pi * j / 180), 0)) for j in range(180)]
        key = {"SandRing_L": min(pts, key=lambda q: q[0]), "SandRing_R": max(pts, key=lambda q: q[0]),
               "SandRing_T": min(pts, key=lambda q: q[1]), "SandRing_B": max(pts, key=lambda q: q[1])}[n]
        pk = PICKS[n]
        # compare only the relevant coordinate (extent of the ellipse)
        px = (pk[0], key[1]) if n in ("SandRing_L", "SandRing_R") else (key[0], pk[1])
        EXPECT.append((n, backproject((key[0], key[1])), px))
    return cx, cy


def _fit_ring_centre():
    """Back-project the ellipse centre, then refine so the projected 690 cm stone ring matches the extents."""
    c = backproject((1050, 604))
    best = None
    for dx in range(-200, 201, 10):
        for dy in range(-200, 201, 10):
            x, y = c[0] + dx, c[1] + dy
            pts = [project((x + 345 * math.cos(2 * math.pi * j / 90), y + 345 * math.sin(2 * math.pi * j / 90), 0)) for j in range(90)]
            us, vs = [p[0] for p in pts], [p[1] for p in pts]
            e = (min(us) - 865) ** 2 + (max(us) - 1235) ** 2 + (min(vs) - 528) ** 2 + (max(vs) - 678) ** 2
            if best is None or e < best[0]:
                best = (e, x, y)
    return best[1], best[2]


def build_pergola():
    # brief 3: SM_Pergola (4 rough round 2.4 m posts at +-180 x +-140, knee braces, log beams/purlins,
    # sagging pole + brushwood roof, low board back wall on -Y = away from the camera). Pivot = centre
    # of the 4 post picks; yaw = mean direction of its front/back edges (FL->FR, BL->BR) = mesh +X.
    pts = {k: P(f"Pergola_Post_{k}") for k in ("FL", "FR", "BL", "BR")}
    c = [sum(p[i] for p in pts.values()) / 4 for i in range(2)] + [0.0]
    ex = (pts["FR"][0] - pts["FL"][0] + pts["BR"][0] - pts["BL"][0], pts["FR"][1] - pts["FL"][1] + pts["BR"][1] - pts["BL"][1])
    yaw = math.degrees(math.atan2(ex[1], ex[0]))
    place_mesh("Pergola", "SM_Pergola", c, yaw)
    for k, (x, y) in {"FL": (-180, 140), "FR": (180, 140), "BL": (-180, -140), "BR": (180, -140)}.items():
        expect(f"Pergola_Post_{k}", mesh_point(c, yaw, (x, y, 0)))
    # contents stay primitives for now (props pass): bench + stool on legs, buckets. Same pergola-
    # local layout as before (x = depth toward the back wall, y = right).
    pg = Frame(c, yaw - 90.0)
    DX, DY = 280.0, 360.0
    pg.box("Pergola_Bench", -40, -DY / 2 + 60, 42, 45, 120, 8, "wood_sun")
    pg.box("Pergola_Bench_Leg_1", -40, -DY / 2 + 10, 19, 40, 10, 38, "wood_sun")
    pg.box("Pergola_Bench_Leg_2", -40, -DY / 2 + 110, 19, 40, 10, 38, "wood_sun")
    pg.box("Pergola_Stool", -DX / 2 - 60, -DY / 2 + 60, 40, 40, 60, 8, "wood_sun")
    pg.box("Pergola_Stool_Leg_1", -DX / 2 - 60, -DY / 2 + 35, 18, 34, 8, 36, "wood_sun")
    pg.box("Pergola_Stool_Leg_2", -DX / 2 - 60, -DY / 2 + 85, 18, 34, 8, 36, "wood_sun")
    for i, (x, y) in enumerate([(-10, DY / 2 - 40), (40, DY / 2 - 10), (90, 60)]):
        pg.box(f"Bucket_{i + 1}", x, y, 17, 32, 32, 34, "bucket_blue" if i == 1 else "wood_sun", shape="cylinder", collide=False)
    # agility / climbing racks beside it
    for n in ("Agility_Rack_1", "Agility_Rack_2"):
        p = P(n)
        fr = Frame(p, YARD_YAW + 90)    # ladder width along the yard's cross axis
        fr.box(n + "_Upright_L", -55, 0, 100, 10, 10, 200, "wood_sun")
        fr.box(n + "_Upright_R", 55, 0, 100, 10, 10, 200, "wood_sun")
        for j in range(5):
            fr.box(f"{n}_Rung_{j + 1}", 0, 0, 30 + j * 38, 110, 5, 5, "wood", collide=False)
        fr.box(n, 0, 0, 2, 150, 50, 4, "wood", collide=False)   # base sill = the named rack
        expect(n, p)


def build_fence_line(prefix, pixels, rails=2, gaps=()):
    """Split-rail fence along ground pixels (brief 5): SM_Fence_SplitRail_<rails> bays (post at the mesh
    origin, rails along +X to 250 cm) stretched to fit each segment evenly (~2.5 m), laid END->START so
    every bay's post sits on its far end; a lone SM_Fence_Post opens the run and every run after a gap
    (named {prefix}_Post_k; the first one is Fence_Front_Post_1 for 'proportions')."""
    mesh = f"SM_Fence_SplitRail_{rails}"
    pts = [backproject(px) for px in pixels]
    kp = kb = 0
    for si in range(len(pts) - 1):
        a, b = pts[si], pts[si + 1]
        if si in gaps:
            continue
        if si == 0 or (si - 1) in gaps:
            kp += 1
            place_mesh(f"{prefix}_Post_{kp}", "SM_Fence_Post", a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(L / 250.0))
        yaw = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))      # bay +X points back toward a
        for j in range(n):
            t = (j + 1) / n
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            kb += 1
            place_mesh(f"{prefix}_Bay_{kb}", mesh, q, yaw, scale=(L / n / 250.0, 1.0, 1.0))


def build_fences():
    # front fence with the plank gate (segment 1 = gate gap)
    build_fence_line("Fence_Front", [(362, 565), (472, 625), (548, 650), (692, 690), (865, 752), (1000, 800)], gaps=(1,))
    # SM_Gate_Plank: hinge corner at the Gate_L post, leaf along +X to the Gate_R post; the 182 cm
    # picked opening is spanned by stretching the 100 cm leaf (minus the two half posts).
    gl, gr = P("Gate_L"), P("Gate_R")
    gap = math.hypot(gr[0] - gl[0], gr[1] - gl[1])
    yaw = math.degrees(math.atan2(gr[1] - gl[1], gr[0] - gl[0]))
    ux, uy = (gr[0] - gl[0]) / gap, (gr[1] - gl[1]) / gap
    place_mesh("Gate", "SM_Gate_Plank", (gl[0] + ux * 10, gl[1] + uy * 10), yaw, scale=((gap - 20) / 102.0, 1.0, 1.0))
    expect("Gate_L", gl)
    expect("Gate_R", gr)
    expect("Gate_Top", ((gl[0] + gr[0]) / 2, (gl[1] + gr[1]) / 2, 110), px=(510, TOPS["Gate"]))
    # yard fence (behind the bag frame, in front of the garden): three rails (brief 5)
    build_fence_line("Fence_Back", [(565, 362), (700, 378), (900, 405), (1060, 424), (1290, 452)], rails=3)
    # left fences near the cabin
    build_fence_line("Fence_Left", [(0, 447), (128, 413)])
    build_fence_line("Fence_LeftBack", [(128, 345), (255, 325)])
    # pasture fence lines in the background
    build_fence_line("Fence_FarA", [(265, 222), (560, 200), (700, 190)])
    build_fence_line("Fence_FarB", [(600, 272), (840, 233)])
    build_fence_line("Fence_FarC", [(705, 257), (1000, 268), (1344, 300)])


def build_garden():
    # vegetable garden behind the yard fence: two small plots of thin, low rows on the yard axis.
    # R6: the reference garden sits further back and much subtler than R1-R5 (giant soil slabs with
    # thick bright bars filled the centre-right band). Smaller plots, thin 45 cm rows on 100 cm
    # spacing (grass shows between them), soil bed only a hand-width around the rows; the left plot
    # carries taller crops like the reference's left-hand rows. Shadow check: 35 cm / tan(25 deg)
    # ~ 75 cm < 100 cm spacing, so rows still do not shade each other black (lessons.md).
    # R33 (worst cell upper-left): the reference carries a THIRD crop-row band far left (full-res
    # x ~170-560, y ~165-235) behind the cabin; the render's left background was a flat empty field.
    # (Placed last so Garden_Bed_1/2 keep their scenario-pinned names.)
    for plot, (px, nrows, length, row_h, mat_cycle) in enumerate(
            [((770, 315), 5, 900, 35.0, ("crop", "crop_blue")),
             ((1120, 340), 6, 1100, 22.0, ("crop_blue", "crop")),
             ((255, 197), 6, 2600, 30.0, ("crop", "crop_blue"))]):
        c = backproject(px)
        f = Frame(c, YARD_YAW)
        spacing = 100
        f.box(f"Garden_Bed_{plot + 1}", 0, 0, 1.0, length + 120, nrows * spacing + 40, 2, "soil", shape="plane", collide=False)
        for r in range(nrows):
            y = (r - (nrows - 1) / 2) * spacing
            m = mat_cycle[r % len(mat_cycle)]
            f.box(nxt("Garden_Row"), 0, y, row_h / 2, length, 45, row_h, m, collide=False)


def tree(name, base, height, crown, mat="foliage", trunk_ratio=0.35, crown_h=None, cluster=False, mesh=None):
    if mesh:
        # R30: one content mesh (trunk + crown, feet at its origin); bbox centre at height/2 sits the
        # whole tree on the ground, and `size` maps the bounds onto (crown, crown, height) like any object.
        add("sphere", (base[0], base[1], height / 2), (crown, crown, height), mesh_mat(mesh, mat), name=name, collide=False)
        return
    th = height * trunk_ratio
    if crown_h is None:
        crown_h = min(crown, height - th * 0.6)
    add("cylinder", (base[0], base[1], th / 2 + 20), (max(20, crown * 0.08), max(20, crown * 0.08), th + 40), "wood_dark", name=name + "_Trunk")
    if cluster:
        # R9 (worst cells r1c0/r3c2): a lone sphere reads as a smooth ball vs the ref's irregular
        # leafy mass -> two offset satellite crowns break the silhouette and add self-shadowing
        add("sphere", (base[0] + crown * 0.45, base[1] + crown * 0.25, height - crown_h * 0.8),
            (crown * 0.6, crown * 0.6, crown_h * 0.62), mat, name=name + "_B2", collide=False)
        add("sphere", (base[0] - crown * 0.4, base[1] - crown * 0.35, height - crown_h * 0.5),
            (crown * 0.55, crown * 0.55, crown_h * 0.55), mat, name=name + "_B3", collide=False)
    add("sphere", (base[0], base[1], height - crown_h / 2), (crown, crown, crown_h), mat, name=name, collide=False)


def build_vegetation():
    # orchard rows (right background): 3 rows x 9 trees on a 6 x 7 m grid
    a, b = backproject((875, 262)), backproject((1330, 272))
    ux, uy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    vx, vy = -uy, ux
    if vx < 0:
        vx, vy = -vx, -vy
    # young fruit trees: ~3.4 m tall, 2.7 m crowns (sized from the front row's pixel extents)
    n = 10
    k = 0
    for r in range(4):
        for c in range(n):
            t = (c + 0.5 * (r % 2)) * L / (n - 1)
            base = (a[0] + ux * t + vx * r * 600, a[1] + uy * t + vy * r * 600)
            tree(f"Orchard_Tree_{r * n + c + 1}", base, 300, 210, "foliage", 0.35, 180, mesh=MESHES["tree"][k % 3])   # smaller crowns: 270 cm crowns shaded the garden
            k += 1
    # weeping willows (height from the picture); R7: 900 cm crowns read as giant smooth eggs
    # in the upper-centre-right cell vs the reference's narrower weeping crowns
    # R30: single NormalTree mesh per willow (bbox centre h/2 vs the old crown's h*0.52 keeps the
    # screen.Willow_1.u/v pin inside its band - the pack has no weeping variant, the tint stays).
    for n, w in (("Willow_1", 720), ("Willow_2", 720)):
        p = P(n)
        h = height_for_top(p, TOPS[n])
        add("sphere", (p[0], p[1], h / 2), (w, w, h), mesh_mat(MESHES["tree"][1], "willow"), name=n, collide=False)
        expect(n, p)
    # big shade trees and the back tree line: (base px, top row, crown width px, material)
    trees = [((85, 282), 75, 175, "foliage"), ((222, 268), 185, 100, "foliage"), ((62, 455), 285, 140, "foliage"),
             ((572, 300), 218, 60, "foliage"), ((365, 150), 85, 60, "foliage_dark"), ((440, 155), 92, 60, "foliage_dark"),
             ((480, 162), 92, 70, "foliage_dark"), ((540, 168), 106, 70, "foliage_dark"), ((585, 168), 110, 60, "foliage_dark"),
             ((645, 182), 112, 65, "foliage_dark"), ((215, 140), 78, 60, "foliage_dark"), ((270, 140), 88, 60, "foliage_dark"),
             ((750, 125), 92, 40, "foliage_dark"), ((848, 132), 92, 50, "foliage_dark"), ((1020, 192), 97, 70, "foliage"),
             ((1110, 190), 90, 90, "foliage"), ((1200, 186), 85, 80, "foliage"), ((1300, 192), 70, 100, "foliage"),
             ((1250, 140), 75, 120, "foliage_dark"), ((1140, 130), 70, 120, "foliage_dark"), ((990, 120), 62, 90, "foliage_dark"),
             ((900, 108), 58, 80, "foliage_dark"), ((130, 120), 78, 150, "foliage_dark"), ((30, 130), 80, 100, "foliage_dark")]
    # R48 (worst cell upper-left 0.46; ref u22-300 rows v55-77 read pale haze (147-181,150-190,132-195)
    # while our two leftmost crowns topped at v55/v60 darkened those rows): the ref tree line only
    # starts at v~78-80 on the left edge (ref v80 u100 = (108,116,65) green). Lowered these two tops
    # 60->78 / 55->80; the widened-R37 silhouettes still overlap their neighbours, so the band stays
    # continuous - it just sits lower, exposing the pale haze rows above it.
    # R33 A/B: the 45 px-pitch foliage_dark band across u 0..700 closed the ridge gaps visually but cost
    # 0.2 (top cells 0.26 -> 0.29; the band darkens/occludes the ref's pale hazy hills more than the
    # ridge) - reverted; the hand-picked ridge stands.
    for i, ((bx, by), top, wpx, m) in enumerate(trees):
        base = backproject((bx, by))
        h = height_for_top(base, top)
        w = width_for_pixels(base, wpx)
        # R9: clustering the big foreground crowns improved upper-left (0.402 -> 0.375) but cost
        # ~0.2 global (satellite shadows) -> off; the tree() cluster hook stays for future rounds.
        # R30: content-mesh crowns cycle through the three NormalTree variants for silhouette variety.
        # R37 (worst upper-left 0.46): the ref tree-line band is continuous; ours shows gaps between
        # the hand-picked crowns. R33's added-crown band failed (occluded the pale hills / darkened the
        # cell); widening the EXISTING crowns closes the gaps without new objects: same count, broader
        # silhouette. Big foreground trees (foliage) keep their pixel-fit widths.
        if m == "foliage_dark":
            w *= 1.35
        tree(nxt("Tree"), base, h, w, m, 0.3, h * 0.75, mesh=MESHES["tree"][i % 3])
    # bushes / flower beds (no collision)
    # R7c: foreground bushes were shrunk + darkened, but that cost hist/edges (61.56 -> 61.06) -
    # the reference's shaded foliage reads as a solid green mass; keep the R7b size/colour.
    for (bx, by), top, wpx, m in [((1300, 470), 380, 90, "foliage"), ((1300, 640), 520, 120, "foliage"), ((1275, 756), 640, 180, "foliage"),
                                  ((40, 470), 445, 80, "flowers"), ((110, 515), 485, 90, "foliage"), ((180, 530), 500, 60, "flowers"),
                                  ((255, 560), 525, 70, "foliage"), ((320, 585), 550, 90, "flowers_y"), ((440, 615), 585, 70, "flowers"),
                                  ((470, 520), 495, 70, "foliage"),
                                  # R13 (worst cell bottom-centre-right 0.47): the reference shows open mown
                                  # grass with yellow flowers along the front fence and ONE dark leafy clump on
                                  # the fence line at px ~(575-660, 633-690). The old entries put three big
                                  # bright smooth ellipsoids on the near side of the fence (plus a stray at
                                  # (740,745) where the ref has open grass). Now two overlapping ~1 m spheres
                                  # sit on the fence line as one clump; the stray is gone.
                                  ((610, 668), 610, 60, "bush"), ((648, 680), 620, 60, "bush")]:
        base = backproject((bx, by))
        h = max(40.0, min(height_for_top(base, top), 160.0))
        w = width_for_pixels(base, wpx)
        if m.startswith("flowers"):
            # flower bed: a green mound with a smaller blossom cap (the reference beds read mostly green)
            add("sphere", (base[0], base[1], h * 0.4), (w, w, h * 0.8), "foliage", name=nxt("Bush"), collide=False)
            add("sphere", (base[0], base[1], h * 0.75), (w * 0.55, w * 0.55, h * 0.4), m, name=nxt("Flowers"), collide=False)
        else:
            # R30: bush mound is the SM_Bush mesh (irregular leafy silhouette); the satellite lobes
            # stay (the pack mesh alone reads too tidy at the fence line) and keep the Bush_N numbering.
            add("sphere", (base[0], base[1], h / 2), (w, w, h), mesh_mat(MESHES["bush"], m), name=nxt("Bush"), collide=False)
            if bx > 1200 and wpx >= 90:
                # R9: right-edge bushes near the sand ring were lone smooth balls vs the ref's leafy
                # shrub clusters -> satellite mounds break the silhouette (worst cell r3c2)
                add("sphere", (base[0] + w * 0.7, base[1] + w * 0.3, h * 0.62), (w * 0.7, w * 0.7, h * 0.6), mesh_mat(MESHES["bush"], m), name=nxt("Bush"), collide=False)
                add("sphere", (base[0] - w * 0.55, base[1] - w * 0.45, h * 0.45), (w * 0.6, w * 0.6, h * 0.45), mesh_mat(MESHES["bush"], m), name=nxt("Bush"), collide=False)


def hill(name, u, v_top, dist, width, mat, depth=None):
    d = ray((u, 53))
    L = math.hypot(d[0], d[1])
    cx, cy = CAM_ORIGIN[0] + d[0] / L * dist, CAM_ORIGIN[1] + d[1] / L * dist
    h = height_for_top([cx, cy, 0], v_top)
    add("sphere", (cx, cy, 0), (depth or width * 0.6, width, 2 * h), mat, (0, math.degrees(math.atan2(d[1], d[0])), 0), name=name, collide=False)


def build_hills():
    hill("Hill_1", 150, 44, 90000, 110000, "foliage_far")
    hill("Hill_2", 420, 56, 160000, 120000, "foliage_far")
    hill("Hill_3", 680, 58, 260000, 180000, "hills")
    hill("Hill_4", 1000, 62, 60000, 70000, "foliage_far")
    hill("Hill_5", 1270, 47, 140000, 120000, "foliage_far")
    hill("Hill_6", 900, 66, 30000, 30000, "foliage_dark")
    hill("Hill_7", 1250, 68, 32000, 40000, "foliage_dark")
    hill("Hill_8", 300, 80, 25000, 30000, "foliage_dark")
    # R43 (worst cells upper-left 0.46 / upper-centre-right 0.40, critic "layered rolling hills"):
    # the far band (Hill_1/2/5 foliage_far + Hill_3 hills) rendered as ONE flat pale sheet v46-62
    # while the ref shows a green-grey mid ridge crossing it (tops v58-63, 50-62 km out) in front
    # of the palest ridge tops and behind the dark Hill_6-8 tree line. Same hill() recipe, new
    # hills_mid tone: the band gains a second ridge line without adding objects to the tree band
    # (R33's added-crown lesson - crowns occlude the haze; ridge layers sit BEHIND the crowns).
    # 500-620 m out, in front of Hill_1/2/3/5 and Hill_4 so every far ridge keeps a visible top.
    hill("Hill_9", 240, 58, 62000, 70000, "hills_mid")
    hill("Hill_10", 640, 61, 55000, 66000, "hills_mid")
    hill("Hill_11", 1040, 59, 52000, 72000, "hills_mid")
    hill("Hill_12", 1310, 63, 50000, 50000, "hills_mid")
    # R48 A/B (worst cells upper-left 0.46 / upper-centre-right 0.40): a paler hills_haze ridge layer
    # at 700-850 m (tops v66-71) was tried and REVERTED - the hills_mid spheres (500-620 m) are nearer
    # and their bodies cover every row below their tops v58-63, so a lower ridge behind them is
    # invisible at refcam AND at ground level (score 63.99 flat, horizon crop pixel-identical).
    # The row samples say the real left-band delta is HEIGHT: ref u22-300 stays pale to v~77 and the
    # tree line starts v78-80, while our two leftmost tree-line crowns (tops v55/v60) darkened v55-77.



# ----------------------------------------------------------------------------------------------
# Visuals overhaul (owner 2026-12-13): instanced grass scatter (FSAreaBuilder top-level "scatter").
# ----------------------------------------------------------------------------------------------
# Owner complaint #1: "grass reads as a flat texture on the floor". The mown lawn planes keep their
# calibrated textured albedo, and real 3-D short-lawn tufts (scripts/blender/vegetation/
# build_lawn_tufts.py, 30 cm clumps of 4-9 cm blades, vertex-coloured dark base -> light tips)
# plus a few MegaKit clover / short-grass clumps are scattered over them, ~70 per m2 (~5x tuft
# coverage). Exclusions are DERIVED from the generated objects (anything standing on the ground
# with a footprint >= 0.1 m2: cabin, deck, ring, drive, path stones, garden beds, pergola ...)
# so the grass never pokes through floors and follows future layout edits automatically.
# Budget: ~150-200k instances total (FSAreaBuilder caps 400k); no shadows (perf) and a 60 m cull
# so the refcam (~20-60 m from the lawn) still sees the blades.
# ONE crop-row demo (lettuce, native Quaternius Crops colours) on Garden_Bed_1 between rows 1-2.
# The integration pass places the rest (meadow edges, flower strips, crop beds).
LAWN_MESHES = ["/Game/Meshes/Vegetation/SM_LawnTuft_A", "/Game/Meshes/Vegetation/SM_LawnTuft_B",
               "/Game/Meshes/Vegetation/SM_Clover_1", "/Game/Meshes/Vegetation/SM_Grass_Common_Short"]
LAWN_WEIGHTS = [0.47, 0.41, 0.05, 0.07]
LAWN_DENSITY = 70.0        # tufts per m2
LAWN_CULL = 6000           # cm
NO_GRASS_SKIP = ("Ground", "Yard_Lawn", "Front_Lawn")
NO_GRASS_PREFIX = ("Field_", "Hill_")


def _rect_region(o, margin=0.0):
    t = "ellipse" if o["shape"] in ("cylinder", "sphere", "cone") else "rect"
    return {"type": t, "center": [round(o["pos"][0], 1), round(o["pos"][1], 1)],
            "size": [round(o["size"][0] + 2 * margin, 1), round(o["size"][1] + 2 * margin, 1)],
            "yaw": round(o["rot"][1], 1)}


def grass_exclusions():
    """Ground-contact footprints (bottom <= 25 cm, footprint >= 0.1 m2) from the generated objects."""
    ex = []
    for o in OBJ:
        n = o.get("name", "")
        if n in NO_GRASS_SKIP or n.startswith(NO_GRASS_PREFIX):
            continue
        if o["mat"].startswith("/Game/") and not o["mat"].startswith(tuple(ARCH + m for m in ARCH_GRASS_EXCLUDE)):
            continue                                   # trees / bushes / fence bays keep their grass
        if abs(o["rot"][0]) > 1 or abs(o["rot"][2]) > 1:
            continue                                   # tilted boards (roof slopes, braces)
        bottom = o["pos"][2] - o["size"][2] / 2
        if bottom > 25 or o["size"][0] * o["size"][1] < 1000:
            continue
        ex.append(_rect_region(o, margin=8.0))
    return ex


def build_scatter():
    by = {o.get("name"): o for o in OBJ if o.get("name")}
    ex = grass_exclusions()
    yard, front = by["Yard_Lawn"], by["Front_Lawn"]
    common = {"meshes": LAWN_MESHES, "weights": LAWN_WEIGHTS, "density": LAWN_DENSITY, "height": [4.5, 10.0],
              "scale_z_jitter": 0.25, "tilt_max": 8, "z_offset": 0.0, "tint_jitter": 0.12, "dry_jitter": 0.3,
              "cull_distance": [LAWN_CULL - 1500, LAWN_CULL], "cast_shadow": False}
    lawn_yard = {"name": "Lawn_Yard", **common, "seed": 101, "region": _rect_region(yard), "exclude": ex}
    lawn_front = {"name": "Lawn_Front", **common, "seed": 202, "region": _rect_region(front),
                  "exclude": ex + [_rect_region(yard)]}
    bed = by["Garden_Bed_1"]
    f = Frame(bed["pos"], bed["rot"][1])
    half = (bed["size"][0] - 120) / 2 - 20
    crops = {"name": "Crop_Lettuce_Demo", "meshes": ["/Game/Meshes/Crops/SM_Lettuce_3", "/Game/Meshes/Crops/SM_Lettuce_4"],
             "weights": [0.6, 0.4], "rows": {"start": r1(f.w(-half, -150))[:2], "end": r1(f.w(half, -150))[:2],
                                             "count": 1, "spacing": 100, "step": 42, "jitter": 4},
             "height": [24, 34], "tilt_max": 4, "seed": 303, "tint_jitter": 0.08, "cull_distance": 12000}
    return [lawn_yard, lawn_front, crops]

def build():
    OBJ.clear()
    EXPECT.clear()
    _counts.clear()
    build_ground()
    cab_piv = build_cabin()
    build_deck(cab_piv)
    ring_c = build_training()
    build_pergola()
    build_fences()
    build_garden()
    build_vegetation()
    build_hills()
    # Player starts just INSIDE the (closed) gate, facing the open yard between deck and ring,
    # so the first steps go into the yard instead of into the gate planks.
    path_stone = backproject(PICKS["PathStone_Start"])
    gate_mid = [(a + b) / 2 for a, b in zip(P("Gate_L"), P("Gate_R"))]
    d = (gate_mid[0] - path_stone[0], gate_mid[1] - path_stone[1])
    dl = math.hypot(*d) or 1.0
    start = (gate_mid[0] + d[0] / dl * 180.0, gate_mid[1] + d[1] / dl * 180.0)
    start_yaw = math.degrees(math.atan2(ring_c[1] - start[1], ring_c[0] - start[0]))
    return {
        "name": "training_yard",
        "env": ENV,
        "materials": MATERIALS,
        "player_start": {"pos": r1((start[0], start[1], 2)), "yaw": round(start_yaw, 1)},
        "cameras": {
            "refcam": {"pos": r1(REFCAM["pos"]), "rot": r1(REFCAM["rot"]), "fov": REFCAM["fov"]},
            "overview": {"pos": r1((ring_c[0] - 2600, ring_c[1] - 1400, 1800)), "rot": [-30.0, 25.0, 0.0], "fov": 60.0},
        },
        "objects": OBJ,
        "scatter": build_scatter(),
        # R9 (critic: "remove the two stray humanoid mannequins"; the reference sand ring is empty):
        # the GAS target dummy moves out of the ring to the open field left-behind of the cabin,
        # OUTSIDE the refcam horizontal fov (yaw from the camera ~ -76 deg vs the 25.5 deg half-fov),
        # so refcam shows the empty ring like the reference. gas_basics teleports to it (kept hittable).
        "spawns": [{"class": "dummy", "name": "Dummy_Ring", "pos": [-2200.0, -2600.0, 2.0], "yaw": 45.0}],
    }


def verify(area=None):
    """Forward-project every modelled anchor and print pixel error vs the picked reference pixel."""
    if area is None:
        build()
    errs = []
    print(f"{'anchor':28s} {'picked':>12s} {'model':>14s} {'err px':>7s}")
    for label, w, px in EXPECT:
        u, v, _ = project(w)
        e = math.hypot(u - px[0], v - px[1])
        errs.append(e)
        print(f"{label:28s} ({px[0]:4.0f},{px[1]:4.0f})  ({u:6.1f},{v:6.1f}) {e:7.1f}")
    errs.sort()
    n = len(errs)
    print(f"reprojection: n={n} mean={sum(errs) / n:.1f}px median={errs[n // 2]:.1f}px max={errs[-1]:.1f}px")
    return errs


if __name__ == "__main__":
    verify()
