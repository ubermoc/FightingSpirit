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
    # R54 (owner item 3, LAWN COLOUR): patch-sampled the R53 refcam against the photo - the mown lawn
    # rendered 12-21% too light (fg lawn ref (103,102,50) vs render (131,128,65) = x0.79/0.79/0.77;
    # yard lawn x0.88-0.93), so scale the calibrated mean down per channel toward the ref's sunlit
    # yellow-green; the meadow band read too light AND too blue (ref (124,122,77) vs (170,149,116)),
    # so pasture/field_far lose light and blue the same way (x0.85/0.92/0.72 measured).
    "grass":        {"color": [0.181, 0.185, 0.046], "roughness": 0.95, "texture": "T_GrassLawn", "tiling_cm": 200},
    "grass_shade":  {"color": [0.08, 0.09, 0.02], "roughness": 0.95},
    "pasture":      {"color": [0.187, 0.202, 0.04], "roughness": 0.95, "texture": "T_GrassLawn", "tiling_cm": 200},
    "field_far":    {"color": [0.213, 0.276, 0.072], "roughness": 0.95},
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
    # R50 garden (owner job 1, brief 6): tended beds = dark brown furrow soil + mounded row ridges, with real
    # 3-D Quaternius crop plants scattered in rows (build_garden / garden_scatter). Crop slot colours go
    # through the two-sided foliage shader (white texture x Tint) at ~2x the brief hex in linear, the
    # scene's measured render loss for sunlit MIs (see the arch slot note below).
    "soil_garden":  {"color": [0.2, 0.12, 0.06], "roughness": 1.0},
    "soil_ridge":   {"color": [0.22, 0.135, 0.065], "roughness": 1.0},
    # R52 wear patches (owner job 2, brief s4 "wear"): M_FS_Patch planes of trodden bare dirt where the
    # reference photo shows the grass worn off - bag stand, dummy, deck step landings, gate path.
    # T_MudLeaves gives the mud texture; tint calibrated between the photo samples (dummy ground
    # ~(125,112,89) and gate-path ~(203,171,136) sRGB, both warmer/lighter than the garden soil);
    # macro noise breaks the edge so each patch reads worn, not painted.
    # R57 bug (top-10 #2): patches rendered pink-mauve - the scan's GREEN weeds forced a B 3.6x
    # tint boost that pushed every pixel grey-pink. Content/Data/fix_mudleaves.py dried the weeds
    # to the soil brown (per-pixel, seamless); colour kept - the mean albedo was already right and
    # the dried texture now renders soil (141,125,103), between the photo samples.
    "wear_dirt":    {"color": [0.26, 0.20, 0.13], "roughness": 1.0, "shader": "patch",
                     "texture": "T_MudLeaves", "tiling_cm": 90, "macro_cm": 260, "edge_softness": 0.5},
    # R60 (owner addendum B, worst crop lawn_fg 29.7): the ref foreground fence line carries a MULCHED
    # PLANTING STRIP - dark brown bark mulch (#5a4430 sRGB -> linear ~0.10/0.06/0.03) under the rails on
    # the NEAR side, with a leafy shrub / spiky clumps / ferns in it. Desaturated dark warm brown like
    # wear_dirt (R52 lesson: warm tints read pink under the 4500 K sun); darker than wear so the band
    # reads as bark, not trodden mud. Plain (no scan): the strip is ~1.5 m wide, grain would alias.
    "mulch":        {"color": [0.09, 0.06, 0.032], "roughness": 1.0, "shader": "patch",
                     "texture": "T_MudLeaves", "tiling_cm": 60, "macro_cm": 200, "edge_softness": 0.5},
    "stake":        {"color": [0.42, 0.34, 0.25], "roughness": 0.9},
    "twine":        {"color": [0.7, 0.6, 0.42], "roughness": 0.95, "cast_shadow": False},
    "crop_bean":    {"color": [0.12, 0.24, 0.045], "roughness": 0.85, "shader": "foliage"},
    "crop_kale":    {"color": [0.22, 0.3, 0.19], "roughness": 0.85, "shader": "foliage"},
    "crop_sage":    {"color": [0.4, 0.5, 0.3], "roughness": 0.85, "shader": "foliage"},
    "crop_lettuce": {"color": [0.3, 0.48, 0.09], "roughness": 0.85, "shader": "foliage"},
    "crop_cabbage": {"color": [0.41, 0.2, 0.28], "roughness": 0.85, "shader": "foliage"},
    "crop_grain":   {"color": [0.66, 0.52, 0.2], "roughness": 0.9, "shader": "foliage"},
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
    "foliage_far":  {"color": [0.85, 0.87, 0.84], "roughness": 1.0},
    "hills":        {"color": [0.9, 0.91, 0.87], "roughness": 1.0},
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
# R62 (top-10 #2): the key also carries "native": true so the builder keeps the mesh's own slot
# material (/Game/Materials/MI_Bush, assigned by import_nature_pack.py) - the lit leaf cards
# still read neon paper under the flat BasicShapeMaterial MID (163,162,81 vs ref clumps
# 138,120,58), and at close range the mesh material is what reads (R35). The JSON tint stays as
# the mirror/calibration value (FS.Area.ShippedBushTint) and feeds nothing once native is set.
MATERIALS[MESHES["bush"]] = {"color": [0.16, 0.2, 0.04], "roughness": 0.9, "native": True}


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
    "SM_Cabin": ((-443.5, -428.0, -0.9), (733.5, 589.6, 683.5)),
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
    # R67 (owner modernisation item 1): the SAME pack's matching nor_dx + rough maps (rotated 90 deg like
    # the albedo, 2k -> 1024 8-bit, sRGB off) give the siding grain relief + wear roughness; A/B target.
    "wood_siding":     {"color": [0.51, 0.36, 0.24], "roughness": 0.85, "texture": "T_CabinSiding", "tiling_cm": 200,
                        "normal_texture": "T_CabinSiding_NM", "roughness_texture": "T_CabinSiding_R"},
    "roof_shingle":    {"color": [0.34, 0.24, 0.17], "roughness": 0.9, "texture": "T_RoofShingle", "tiling_cm": 290},
    "stone_chimney":   {"color": [0.53, 0.41, 0.3], "roughness": 0.95, "texture": "T_ChimneyStone", "tiling_cm": 200},
    # R64 (owner addendum C / top-10 #7): deck-top patch medians ref (107.5,105,102) vs render
    # (98,105,107) -> per-channel ratio (1.097,1.0,0.953); rotate the tint warm (R up, B down)
    # by that ratio so the shaded deck reads weathered brown, not cool grey.
    # R67: same pack's nor_dx + rough maps (NO rotation - the albedo's grey/high-pass is colour-only).
    "wood_deck":       {"color": [0.61, 0.47, 0.36], "roughness": 0.8, "texture": "T_DeckPlanks", "tiling_cm": 180,
                        "normal_texture": "T_DeckPlanks_NM", "roughness_texture": "T_DeckPlanks_R"},
    "wood_post":       {"color": [0.6, 0.42, 0.26], "roughness": 0.85, "texture": "T_FencePost", "tiling_cm": 100,
                        # R68 (owner modernisation item 1, "extend to other slots"): same-pack old_planks_02
                        # nor_dx + Rough 2k -> 1024 8-bit, RAW (the post albedo is unrotated).
                        "normal_texture": "T_FencePost_NM", "roughness_texture": "T_FencePost_R"},
    "wood_fence_post": {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FencePost", "tiling_cm": 100,
                        "normal_texture": "T_FencePost_NM", "roughness_texture": "T_FencePost_R"},
    # R68: rail/gate maps rotated 90 deg CCW to match T_FenceRail (T_FencePost rotated CCW, MAD 0.0
    # verified in R68 - same rule as the R67 cabin maps).
    "wood_rail":       {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FenceRail", "tiling_cm": 100,
                        "normal_texture": "T_FenceRail_NM", "roughness_texture": "T_FenceRail_R"},
    "wood_gate":       {"color": [0.6, 0.42, 0.27], "roughness": 0.9, "texture": "T_FenceRail", "tiling_cm": 100,
                        "normal_texture": "T_FenceRail_NM", "roughness_texture": "T_FenceRail_R"},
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


# ----------------------------------------------------------------------------------------------
# Visuals overhaul, props pass: training equipment, porch/pergola props, ring stones and the porch
# flower bed = own procedural Blender meshes (scripts/blender/props -> /Game/Meshes/Yard/Props), same
# import conventions as ARCH (UE +Y = mesh front, pivot = ground centre; HeavyBag / BagRope /
# HangingBasket pivot = hang point with the mesh below z=0). Bounds from import_yard_meshes_out.json.
# ----------------------------------------------------------------------------------------------
PROPS = "/Game/Meshes/Yard/Props/"
PROP_BOUNDS = {
    "SM_BagStand": ((-140.1, -72.1, -0.4), (140.0, 72.1, 260.3)),
    "SM_HeavyBag": ((-18.2, -18.2, -100.0), (18.2, 18.6, 14.4)),
    "SM_BagRope": ((-2.5, -10.3, -51.3), (2.5, 10.3, 10.3)),
    "SM_WingChunDummy": ((-58.9, -36.4, -0.4), (58.9, 57.0, 177.5)),
    "SM_StrikePost_Wrapped_A": ((-14.6, -14.4, -0.1), (14.6, 14.4, 153.0)),
    "SM_StrikePost_Wrapped_B": ((-16.1, -15.9, -0.0), (16.1, 15.9, 173.0)),
    "SM_StrikePost_Wrapped_C": ((-17.7, -17.4, -0.2), (17.7, 17.4, 193.0)),
    "SM_Stump_1": ((-11.9, -12.3, -0.1), (11.8, 12.2, 51.8)),
    "SM_Stump_2": ((-10.6, -11.2, -0.2), (10.5, 11.3, 71.8)),
    "SM_Stump_3": ((-12.4, -12.2, -0.1), (12.3, 12.4, 91.8)),
    "SM_Stump_4": ((-11.5, -10.9, -0.1), (11.3, 11.4, 111.8)),
    "SM_StaffRack": ((-74.0, -31.4, -0.9), (74.0, 31.4, 190.0)),
    "SM_StaffRack_Ladder": ((-69.3, -47.7, -0.7), (69.3, 30.2, 196.5)),
    "SM_RingStone_1": ((-11.9, -8.9, -4.3), (10.9, 8.7, 8.5)),
    "SM_RingStone_2": ((-11.7, -9.4, -3.4), (10.9, 9.2, 7.0)),
    "SM_RingStone_3": ((-16.0, -12.5, -4.9), (15.5, 12.5, 9.7)),
    "SM_RingStone_4": ((-11.8, -10.8, -4.1), (11.7, 10.4, 8.1)),
    "SM_RingStone_5": ((-12.8, -9.9, -4.6), (14.6, 10.2, 8.8)),
    "SM_RingStone_6": ((-13.3, -10.6, -4.2), (13.0, 10.9, 9.1)),
    "SM_Bench_Plank": ((-70.2, -15.2, -0.1), (70.2, 15.3, 45.3)),
    "SM_WorkTable": ((-80.2, -31.7, -0.2), (80.3, 31.7, 62.3)),
    "SM_Barrel": ((-30.0, -30.4, -0.0), (30.4, 30.2, 85.5)),
    "SM_BarrelTable": ((-27.2, -27.8, -0.0), (27.3, 27.8, 65.9)),
    "SM_WoodTub": ((-31.5, -29.9, -0.0), (31.5, 29.9, 36.0)),
    "SM_Bucket_Blue": ((-15.8, -15.2, -0.0), (15.8, 15.2, 43.9)),
    "SM_Hoe": ((-8.0, -2.0, -0.0), (8.0, 7.7, 150.0)),
    "SM_Rake": ((-18.0, -1.9, -0.2), (18.0, 3.3, 160.0)),
    "SM_RockingChair": ((-27.7, -51.2, 0.4), (27.7, 43.2, 112.2)),
    "SM_Crate": ((-25.2, -17.7, -0.1), (25.2, 17.7, 32.1)),
    "SM_FlowerPot": ((-23.9, -23.5, -0.0), (24.4, 23.8, 57.7)),
    "SM_HangingBasket": ((-24.7, -25.4, -80.5), (25.5, 23.9, 0.3)),
    "SM_Hydrangea": ((-55.1, -51.3, -4.3), (55.0, 50.1, 78.4)),
    "SM_Lavender": ((-41.5, -43.1, -5.0), (41.5, 41.8, 74.6)),
    "SM_BlackEyedSusan": ((-37.7, -36.8, -5.5), (38.8, 38.1, 61.6)),
    "SM_Shrub_Low": ((-48.1, -39.8, -1.8), (50.0, 36.8, 58.1)),
}
ARCH_BOUNDS.update(PROP_BOUNDS)

# Prop slot overrides, same reasoning as ARCH_SLOT_MATS: the imported MI_<slot> brief-hex tints render
# ~2x too dark here, so the wood / stone slots take area materials on the same M_FS_Textured scans with
# scene-calibrated means (rope, canvas, metal, foliage, flowers, plastic stay native). Slot 0 of the
# GAS / textured-checked meshes (posts, stumps, dummy, ring stones) is one of these textured overrides.
PROP_SLOT_MATS = {
    # R68 (owner modernisation item 1): the old_planks_02 / weathered_brown_planks packs now have
    # nor_dx + rough maps too (raw for the T_FencePost slots, no rotation on the T_DeckPlanks ones -
    # the deck albedo's grey/high-pass is colour-only), so the strike posts / stumps / bag stand /
    # benches stop reading as smooth boxes like the critic flagged.
    "wood_rough":      {"color": [0.55, 0.38, 0.22], "roughness": 0.9, "texture": "T_FencePost", "tiling_cm": 100,
                        "normal_texture": "T_FencePost_NM", "roughness_texture": "T_FencePost_R"},
    "wood_grey":       {"color": [0.6, 0.45, 0.31], "roughness": 0.9, "texture": "T_FencePost", "tiling_cm": 100,
                        "normal_texture": "T_FencePost_NM", "roughness_texture": "T_FencePost_R"},
    "wood_brown":      {"color": [0.46, 0.31, 0.19], "roughness": 0.85, "texture": "T_PorchWood", "tiling_cm": 100},
    "wood_weathered":  {"color": [0.56, 0.47, 0.38], "roughness": 0.85, "texture": "T_DeckPlanks", "tiling_cm": 120,
                        "normal_texture": "T_DeckPlanks_NM", "roughness_texture": "T_DeckPlanks_R"},
    "wood_dark_red":   {"color": [0.3, 0.11, 0.055], "roughness": 0.8, "texture": "T_PorchWood", "tiling_cm": 100},
    "rope":            {"color": [0.78, 0.55, 0.28], "roughness": 0.95, "texture": "T_FenceRail", "tiling_cm": 40},
    "stone_pale":      {"color": [0.66, 0.6, 0.48], "roughness": 0.95, "texture": "T_RingPebbles", "tiling_cm": 60},
    "stone":           {"color": [0.6, 0.545, 0.42], "roughness": 0.95, "texture": "T_RingPebbles", "tiling_cm": 60},
    "stone_grey":      {"color": [0.52, 0.48, 0.4], "roughness": 0.95, "texture": "T_RingPebbles", "tiling_cm": 60},
    # first props render: the native MI_canvas bag read mid-grey in the frame's shade vs the ref's cream bag
    "canvas":          {"color": [0.86, 0.78, 0.6], "roughness": 0.9},
}
# mesh -> slots the mesh really has (overrides for absent slots only log a warning in the builder)
PROP_HAS_SLOTS = {
    "SM_BagStand": ("wood_rough",), "SM_HeavyBag": ("canvas",), "SM_BagRope": ("rope",), "SM_WingChunDummy": ("wood_dark_red",),
    "SM_StrikePost_Wrapped_A": ("wood_grey", "rope"), "SM_StrikePost_Wrapped_B": ("wood_grey", "rope"),
    "SM_StrikePost_Wrapped_C": ("wood_grey", "rope"), "SM_StaffRack": ("wood_rough", "wood_brown"),
    "SM_StaffRack_Ladder": ("wood_rough", "wood_brown"), "SM_Bench_Plank": ("wood_weathered",),
    "SM_WorkTable": ("wood_weathered",), "SM_Barrel": ("wood_brown",), "SM_BarrelTable": ("wood_brown",),
    "SM_WoodTub": ("wood_brown",), "SM_Hoe": ("wood_brown",), "SM_Rake": ("wood_brown",),
    "SM_RockingChair": ("wood_brown",), "SM_Crate": ("wood_weathered",),
    "SM_RingStone_1": ("stone_pale",), "SM_RingStone_2": ("stone",), "SM_RingStone_3": ("stone_grey",),
    "SM_RingStone_4": ("stone_pale",), "SM_RingStone_5": ("stone",), "SM_RingStone_6": ("stone_grey",),
}
for _k in range(1, 5):
    PROP_HAS_SLOTS[f"SM_Stump_{_k}"] = ("wood_rough",)
# meshes whose whole component skips shadows (R12: striking-post shadows banded the sand ring)
PROP_NO_SHADOW = ("SM_StrikePost_Wrapped_A", "SM_StrikePost_Wrapped_B", "SM_StrikePost_Wrapped_C", "SM_RingStone_")


def arch_mat(mesh):
    """Native material key for an arch / prop mesh (imported MI_<slot> materials + calibrated slot overrides)."""
    prop = mesh in PROP_BOUNDS
    path = (PROPS if prop else ARCH) + mesh
    if path not in MATERIALS:
        m = {"color": [1.0, 1.0, 1.0], "roughness": 0.85, "native": True}
        slots = {}
        if prop:
            for s in PROP_HAS_SLOTS.get(mesh, ()):
                MATERIALS.setdefault("prop_" + s, dict(PROP_SLOT_MATS[s]))
                slots[s] = "prop_" + s
            if mesh.startswith(PROP_NO_SHADOW):
                m["cast_shadow"] = False
        else:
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


def rot_pyr(pitch, yaw, roll, p):
    """UE FRotator (pitch, yaw, roll) applied to a local vector (FRotationMatrix axes)."""
    sp, cp = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))
    sy, cy = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    sr, cr = math.sin(math.radians(roll)), math.cos(math.radians(roll))
    X = (cp * cy, cp * sy, sp)
    Y = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    Z = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    return tuple(p[0] * X[i] + p[1] * Y[i] + p[2] * Z[i] for i in range(3))


def place_mesh(name, mesh, pivot, yaw, scale=(1.0, 1.0, 1.0), collide=True, pitch=0.0, roll=0.0):
    """Place an arch / prop mesh by its PIVOT (world xy[z], yaw[, pitch, roll]). FSAreaBuilder positions a
    mesh by its world bounds centre and scales each LOCAL axis to `size` (Loc = pos - Rot(origin * scale)),
    so pos = pivot + Rot(local bounds centre * scale) and size = local bounds size * scale."""
    mn, mx = ARCH_BOUNDS[mesh]
    size = [(mx[i] - mn[i]) * scale[i] for i in range(3)]
    c = rot_pyr(pitch, yaw, roll, [(mx[i] + mn[i]) / 2 * scale[i] for i in range(3)])
    pz = pivot[2] if len(pivot) > 2 else 0.0
    return add("cube", (pivot[0] + c[0], pivot[1] + c[1], pz + c[2]), size, arch_mat(mesh), (pitch, yaw, roll), name, collide)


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
    # R66 (owner 14:25/15:30 LIGHTING IS NEXT): golden-hour tune with the 81950d4 env fields.
    # Reference patch samples (r66-shadow.py): ref lit pixels ~1.15-1.2x the render's lit level while the
    # render's shadow interiors read ~15% too dark and hard-edged; front fence ground 1.14x too bright.
    # -> soft light source (~3 deg, engine default 0.5357 gives the hard edges), lifted shadows (0.85),
    # warmer late-afternoon sun, exposure_ev 0.6 -> 0.5 pulls the too-bright foreground down.
    "sun_pitch": -25.0, "sun_yaw": 135.0, "sun_intensity": 14.0, "sun_color": [1.0, 0.90, 0.78],
    "sun_source_angle": 3.0, "sun_shadow_amount": 0.85,
    # R12 A/B (reverted): sky 2.0->3.0 lifted the whole image ("render too bright" x2 cells) and the score
    # fell 61.95->60.26 while the ring band cell barely moved (0.4832->0.4725). The bands are structural
    # thin hard lines, not merely over-dark, so ambient fill cannot remove them. Keep 2.0.
    # R31 (critic: hazy morning sky): the render's horizon band read dark blue-teal vs the ref's pale
    # warm haze (ref hills (188,197,200)/(161,173,171), ref sky ~ (237,238,239)); denser pale-warm
    # height fog fades the hills / far tree line into the haze like the reference morning.
    "sky_intensity": 2.0, "fog_density": 0.012, "fog_height_falloff": 0.2, "fog_color": [0.87, 0.85, 0.78],
    # R61 (top-10 #1 sky band): SkyAtmosphere SkyLuminanceFactor brightens the sky pixels only (NOT aerial
    # perspective / fog), but it FEEDS the captured skylight, and the tonemapper compresses the linear lift:
    # A/B [1.6,1.6,1.8]+sky1.8 -> sky 0.85->0.885 but fg 1.17-1.36, score 61.5; [1.25,1.25,1.45]+sky1.8 ->
    # sky 0.86, fg 1.10-1.22, score 63.89 (-1.19). Sky rows are ~0.85x at ANY cheap lift -> the lever is
    # coupled to the foreground; keep the field for future rounds and stay neutral here (see progress.md).
    "sky_luminance": [1.0, 1.0, 1.0],
    # R66 A/B: exposure_ev 0.4 (deeper fg pull-down) cost -0.17 (64.91 vs 65.08 at 0.5, 20261213-154221 vs
    # -154106); the fg overbright the owner saw is shadow-lift-compensated, keep 0.5.
    "exposure_ev": 0.5,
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
    # R63 (bugs, top-10 #3 / brief 7+8.7 "no visible ground-disc edge"): the 6 km plane ended in a hard
    # straight edge against the sky with a dark green grazing-angle band in EVERY ground-level shot
    # (walk_ring/walk_chase/gas_*/proportions). The far hills are metres tall at 0.3-2.6 km (sub-pixel
    # from the ground), so the edge WAS the horizon. Extend the pasture to +-24 km so the edge sits far
    # inside the height fog and the ground fades to haze before it ends; triplanar tiling_cm keeps the
    # texture world-scaled (no stretch). Refcam rows 5-45 are pure white sky in the ref, so NO ridge
    # meshes were added (a ground-readable ridge would print against the sky in refcam).
    # +-24 km is a measured ceiling, not a preference: at +-36/60 km the huge plane stops rendering
    # past a straight boundary (a sharp black band on the horizon in walk_ring/refcam, overview camera
    # black beyond ~100 m), while +-12 and +-24 km render clean (refcam 64.70-64.74 vs best 65.08).
    # Self-shadowing was A/B-tested and ruled out (cast_shadow:false on pasture changed nothing).
    add("plane", (g[0] + 20000, g[1], 0), (4800000, 4800000, 1), "pasture", name="Ground")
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
# (front = +Y), ridge along X at y=0 (R55: 29 deg, one slope over cabin + porch), gable + fieldstone
# chimney on +X, rear wing + stoop behind it (x 400..700, y -90..-390), porch floor 45 cm, steps at the
# left-front. CABIN_YAW aims the front at the camera (+Y -> -yard axis) with +X toward the deck; the
# extra 3 deg and the pivot come from a least-squares fit of the mesh's porch posts, eaves and chimney
# base to the picks (yaw 124 -> 127 halves the FL post / eave error). The mesh
# is real-size (R55: ridge ~5.5 m, chimney top ~6.7 m after the owner item-6 pitch/chimney pass;
# 36 deg put them ~50-75 px above the photo picks).
CABIN_YAW = YARD_YAW + 93.0
CABIN_FEATS = {"Porch_Post_FR": (392, 490, 0), "Porch_Post_FL": (-392, 490, 0),
               "Cabin_Eave_FL": (-440, 540, 225), "Cabin_Eave_FR": (440, 540, 225),
               "Cabin_Apex_R": (440, 0, 550), "Chimney_Base": (445, 70, 0), "Chimney_Top": (440, 0, 670)}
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
    # porch props (brief 1): two rocking chairs facing out with a barrel side table between them, a
    # hanging flower basket under the eave at the right end, terracotta pots on the floor (Porch_Pot_1
    # keeps its name/spot at the left end against the wall) and one by the porch steps. Floor = 45 cm.
    def pp(name, mesh, x, y, z=45.0, dyaw=0.0, **kw):
        return place_mesh(name, mesh, mesh_point(piv, CABIN_YAW, (x, y, z)), CABIN_YAW + dyaw, collide=False, **kw)
    pp("Porch_Chair_1", "SM_RockingChair", 70, 395, dyaw=-12)
    pp("Porch_Chair_2", "SM_RockingChair", 250, 400, dyaw=10)
    pp("Porch_BarrelTable", "SM_BarrelTable", 160, 410)
    pp("Porch_Basket", "SM_HangingBasket", 335, 478, z=238)
    pp("Porch_Pot_1", "SM_FlowerPot", -340, 335, dyaw=30, scale=(0.85, 0.85, 0.85))
    pp("Porch_Pot_3", "SM_FlowerPot", 370, 335, dyaw=70, scale=(0.75, 0.75, 0.75))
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
    # R64 (critic side_deck 3.0 / top-10 #7): tried restoring the R14 deck_seam plank strips on the
    # mesh deck because the T_DeckPlanks seams minify under ~1 px at refcam (R72). BOTH A/Bs cost:
    # 2.5 cm proud strips zebra'd (lit ridge + cast-shadow band; side_deck 39.0 -> 31.9, score -0.30)
    # and flush 0.7 cm strips still read as hard zebra lines (side_deck 35.8, score -0.11). The ref's
    # seams are low-contrast tone shifts at this distance, not geometry; REVERTED per R7 - the deck's
    # cool-grey read is shadow/lighting + distance minification, not missing seams.
    place_mesh("Porch_Pot_2", "SM_FlowerPot", mesh_point(piv, CABIN_YAW, (-180, -110, 40)), CABIN_YAW + 15, collide=False)
    place_mesh("Deck_Pot_2", "SM_FlowerPot", mesh_point(piv, CABIN_YAW, (-120, -135, 40)), CABIN_YAW + 50,
               scale=(0.8, 0.8, 0.8), collide=False)
    place_mesh("Deck_Crate", "SM_Crate", mesh_point(piv, CABIN_YAW, (-200, -40, 40)), CABIN_YAW + 80, collide=False)
    for n, p in (("Deck_L", (-250, 175, 40)), ("Deck_Front", (250, 175, 40)), ("Deck_R", (250, -175, 40)), ("Deck_Back", (-250, -175, 40))):
        expect(n, mesh_point(piv, CABIN_YAW, p))


def build_training():
    # Props pass: every training piece is its own Blender mesh (brief 3), placed on the same picks the
    # primitives used. GAS names + gas_target stay on the replacing mesh objects (gas_props), and the
    # bag / dummy / posts / stumps keep collision (complex-as-simple mesh collision).
    # Wing Chun dummy (SM_WingChunDummy): red-brown trunk, 3 arms + bent leg on a splayed sawhorse stand.
    # Mesh front (+Y, the arms) aims at YARD_YAW + 180 like the old primitive arms (toward camera-left).
    # R58 (owner item 7, photo wins over the brief's 1.6 m trunk): on the aligned wing_chun crop the ref
    # dummy's trunk top reaches the deck board line while the render's sits ~40 px below it (210 vs 170
    # sheet px, x1.24) -> uniform x1.25 (178 -> 222 cm total). No proportions check covers the dummy.
    d = P("WingChunDummy")
    place_mesh("WingChunDummy", "SM_WingChunDummy", d, YARD_YAW + 90, scale=(1.25, 1.25, 1.25))["gas_target"] = 500
    expect("WingChunDummy", d)

    # Heavy-bag A-frame (SM_BagStand: 280 cm beam along X, A ends splayed along Y, beam top 260 cm) with
    # the canvas bag (SM_HeavyBag, pivot = hang point, 100 cm body below it) on SM_BagRope from the beam.
    a, b = P("BagFrame_A_L"), P("BagFrame_A_R")
    mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0]
    beam_yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    af = Frame(mid, beam_yaw)        # x along beam, y across (leg spread)
    # First render: the 36 x 100 cm bag read half the ref's bag (crop bag_stand: ref bag fills ~2/3 of
    # the frame height) -> 45 cm wide (x1.25) and 108 cm body (z x1.08: proportions caps the bag mesh
    # incl. its top hardware at 125 cm), rope z-scaled to span hang point -> beam underside (~247 cm).
    # R58 (owner item 7 re-check): the pin-derived photo scale (beam top row 337 @ z260, bag bottom row
    # 425 @ z90 -> 1.93 cm/px at bag depth) puts the ref bag at ~122 cm = the current 123.6, i.e. the
    # length is at the proportions cap and right per the photo; the ref bag only hangs lower -> bottom
    # 85 -> 90 cm, matching the PICKS z and the brief's "bottom about 90 cm".
    HALF, HGT, BAG_BOTTOM, BAG_S, BAG_W, BEAM_UNDER = 125.0, 260.0, 90.0, 1.08, 1.25, 247.0
    place_mesh("BagFrame", "SM_BagStand", mid, beam_yaw)
    hang_z = BAG_BOTTOM + 100.0 * BAG_S
    place_mesh("HeavyBag", "SM_HeavyBag", af.w(0, 0, hang_z), beam_yaw, scale=(BAG_W, BAG_W, BAG_S))["gas_target"] = 400
    rs = (BEAM_UNDER - hang_z) / 51.3
    place_mesh("HeavyBag_Rope", "SM_BagRope", af.w(0, 0, BEAM_UNDER), beam_yaw, scale=(1.0, 1.0, rs), collide=False)
    expect("BagFrame_A_L", af.w(-HALF, 0, 0))
    expect("BagFrame_A_R", af.w(HALF, 0, 0))
    expect("HeavyBag_Bottom", af.w(0, 0, BAG_BOTTOM))
    expect("BagFrame_Beam", af.w(0, 0, HGT), px=(795, TOPS["BagFrame_Beam"]))

    # rope-wrapped striking posts (SM_StrikePost_Wrapped_C/B/A, 29-35 cm, tan rope over the top two
    # thirds), each z-scaled to the height its picked top implies (183 / 177 / 172 cm). The mesh mat keeps
    # R12's cast_shadow:false (hard post shadows banded the sand ring).
    for i, mesh in enumerate(("SM_StrikePost_Wrapped_C", "SM_StrikePost_Wrapped_B", "SM_StrikePost_Wrapped_A")):
        n = f"StrikePost_{i + 1}"
        p = P(n)
        hgt = height_for_top(p, TOPS[n])
        sz = hgt / ARCH_BOUNDS[mesh][1][2]
        place_mesh(n, mesh, p, YARD_YAW + 40 * i, scale=(1.0, 1.0, sz))["gas_target"] = 300
        expect(n, p)
        expect(n + "_Top", (p[0], p[1], hgt), px=(PICKS[n][0], TOPS[n]))

    # plum-blossom stump field: 3 irregular rows x 4 bark-less stumps (SM_Stump_1..4 = 52/72/92/112 cm),
    # nearest variant z-scaled to the 50..110 cm heights, rows jittered so the grid reads hand-set.
    a, b = P("PlumPost_Front0"), P("PlumPost_Front3")
    ux, uy = (b[0] - a[0]) / 3, (b[1] - a[1]) / 3            # along a row
    L = math.hypot(ux, uy)
    # props pass: rows ~60 cm apart (brief 3 "about 50 cm"; the old 95 cm spread the field far wider
    # than the ref's tight cluster)
    vx, vy = uy / L * 60, -ux / L * 60                        # perpendicular, away from the camera
    if vx < 0:
        vx, vy = -vx, -vy
    heights = [100, 85, 70, 90, 60, 95, 75, 55, 80, 65, 110, 50]
    jit = [(0, 0), (8, -10), (-6, 9), (0, 0), (12, 6), (-9, -7), (7, 12), (-10, 4), (5, -12), (-7, 8), (10, -5), (-4, -9)]
    k = 0
    for r in range(3):
        for c in range(4):
            jx, jy = jit[k]
            x, y = a[0] + ux * c + vx * r + jx, a[1] + uy * c + vy * r + jy
            h = heights[k]
            k += 1
            v = min(range(1, 5), key=lambda q: abs(ARCH_BOUNDS[f"SM_Stump_{q}"][1][2] - h))
            mesh = f"SM_Stump_{v}"
            place_mesh(f"PlumPost_{k}", mesh, (x, y), (k * 53) % 360, scale=(1.0, 1.0, h / ARCH_BOUNDS[mesh][1][2]))
    expect("PlumPost_Front0", a)
    expect("PlumPost_Front3", b)

    # sand sparring ring: 650 cm sand disc; border = 60 half-buried irregular river stones
    # (SM_RingStone_1..6, brief 3: 20-30 cm, #b3ada0..#d6d0c4) replacing the R19 56 pebble spheres.
    # Stones sit tangent to the ring with jittered yaw / size and sink 2-4 cm (half-buried); no
    # collision (R10: the border shoved the walking player up). RingStone_N names stay for the checks.
    cx, cy = _fit_ring_centre()
    add("cylinder", (cx, cy, 2), (650, 650, 4), "sand", name="SandRing", collide=False)
    NSTONE = 60
    for i in range(NSTONE):
        t = 2 * math.pi * i / NSTONE + 0.02 * math.sin(i * 2.3)
        rr = 340 + 6 * math.sin(i * 1.7)
        mesh = f"SM_RingStone_{(i * 5 + i // 6) % 6 + 1}"
        # first render: the band read thinner than the ref's chunky pale stones -> ~1.12 mean size
        s = 1.12 + 0.12 * math.sin(i * 3.1)
        if mesh == "SM_RingStone_3":
            s = min(s, 0.98)             # the 31 cm one stays inside the R7c <= 34 cm AABB band
        yaw = math.degrees(t) + 90 + 25 * math.sin(i * 2.9)
        sink = 2.0 + 1.5 * (1 + math.sin(i * 4.1))
        place_mesh(f"RingStone_{i + 1}", mesh, (cx + rr * math.cos(t), cy + rr * math.sin(t), -sink), yaw,
                   scale=(s, s, s), collide=False)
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
    # Props pass (brief 3 "under it"): plank bench inside on the left, low work table along the back
    # wall with a barrel at its right end, blue bucket + wooden tub outside the front-right post with
    # the hoe and rake leaning on that post, and a short plank stool on the grass left of the front
    # (Pergola_Stool, R36). Pergola-mesh coords: posts at (+-180, +-140), +Y = front (camera).
    def pm(name, mesh, x, y, dyaw, **kw):
        return place_mesh(name, mesh, mesh_point(c, yaw, (x, y, 0)), yaw + dyaw, **kw)
    pm("Pergola_Bench", "SM_Bench_Plank", -110, 10, 75)
    pm("Pergola_Table", "SM_WorkTable", 30, -95, 0)
    pm("Pergola_Barrel", "SM_Barrel", 150, -95, 20)
    pm("Pergola_Stool", "SM_Bench_Plank", -130, 205, 10, scale=(0.5, 1.0, 1.0))
    pm("Bucket_1", "SM_WoodTub", 205, 185, 0, collide=False)
    pm("Bucket_2", "SM_Bucket_Blue", 235, 130, 0, collide=False)
    # tools: feet ~35 cm in front-left of the FR post, top leaning back onto it (pitch tilts local +Z
    # toward -X, so X points from the post to the foot)
    post = mesh_point(c, yaw, (180, 140, 0))
    for n, mesh, ang, pitch in (("Pergola_Hoe", "SM_Hoe", 125.0, 13.0), ("Pergola_Rake", "SM_Rake", 150.0, 12.0)):
        u = yaw + ang
        foot = (post[0] + 34 * math.cos(math.radians(u)), post[1] + 34 * math.sin(math.radians(u)), 0)
        place_mesh(n, mesh, foot, u, collide=False, pitch=pitch)
    # staff / weapon racks beside it (brief 3): Agility_Rack_1 = the ladder-rung rack, _2 = A-frame staff
    # rack; mesh X = rack width along the yard's cross axis like the old primitive uprights.
    for n, mesh in (("Agility_Rack_1", "SM_StaffRack_Ladder"), ("Agility_Rack_2", "SM_StaffRack")):
        p = P(n)
        place_mesh(n, mesh, p, YARD_YAW + 90)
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


# R50 (owner job 1 "GARDEN", brief 6 + 8.4; crops garden_beds 31.1 / crop_field 46.4 were the worst):
# the flat green box rows on a tan slab become TENDED beds - a dark brown furrow-soil plane, a low mounded
# soil ridge under every planted row, and real 3-D crop plants (Quaternius Crops via the "rows" scatter,
# slot colours through the foliage shader) - plus stakes + twine. Rows run lower-left -> upper-right in
# frame: the right plot turns to yaw 45 (row slope 0.29 px/px like the ref's ~0.28; yaw 34 gave 0.54),
# the left beds to yaw 40 (0.24, ref ~0.24) and 1100 cm long (ref beds span ~200 px of frame).
# Plot centres keep the scenario-pinned Garden_Bed_1..3 names (u/v windows in area_refcam).
# kind -> (meshes, weights, slot overrides, height cm, step cm along the row)
CROP_KINDS = {
    # bushy tall rows: Carrot_4 is the densest leafy mass in the pack (Tomato_3/4 rendered as bare stalks)
    # Its carrot root (slot LightOrange, z -0.61..+0.09 m of a 1.28 m mesh = bottom 48%) must sit UNDER the
    # soil: total height 150-170 cm sunk 76 cm (CROP_SINK) leaves a 70-90 cm leafy top over the ridge.
    "bean":    (["SM_Carrot_4"], [1.0], {"Green": "crop_bean", "DarkGreen2": "crop_bean", "LightOrange": "crop_bean"}, [150, 170], 34),
    "kale":    (["SM_Lettuce_3", "SM_Lettuce_4"], [0.5, 0.5], {"DarkGreen": "crop_kale"}, [40, 55], 40),
    "sage":    (["SM_Corn_2", "SM_Corn_1"], [0.6, 0.4], {"Green": "crop_sage"}, [30, 45], 22),
    "lettuce": (["SM_Lettuce_3", "SM_Lettuce_4"], [0.6, 0.4], {"DarkGreen": "crop_lettuce"}, [24, 34], 36),
    "cabbage": (["SM_Lettuce_3", "SM_Lettuce_2"], [0.7, 0.3], {"DarkGreen": "crop_cabbage"}, [28, 38], 40),
    "grain":   (["SM_Wheat_4"], [1.0], {"Yellow": "crop_grain"}, [45, 65], 14),
}
# (centre px, yaw, row length cm, row spacing cm, rows from back-left (-y) to front-right (+y); None = bare furrow)
GARDEN_PLOTS = [
    ((770, 315), 40.0, 1100, 100, ["bean", "bean", "kale", "sage", "lettuce"]),
    ((1080, 340), 45.0, 1000, 45, ["lettuce", "lettuce", "sage", None, None, "bean", "bean", "lettuce",
                                   "kale", "kale", "cabbage", "kale", "cabbage", "kale"]),
    ((255, 197), YARD_YAW, 2600, 100, ["bean", "lettuce", "bean", "lettuce", "bean", "lettuce"]),
]
CROP_SINK = {"bean": -76.0}   # z_offset cm (mesh part that belongs below ground)
GARDEN_SCATTER = []
CROP_DEMO = (0, 4)      # (plot, row) that keeps the scatter_closeup-pinned name Crop_Lettuce_Demo


def _crop_row(name, kind, a, b, seed, far=False, count=1, spacing=100):
    meshes, weights, slots, height, step = CROP_KINDS[kind]
    return {"name": name, "meshes": ["/Game/Meshes/Crops/" + m for m in meshes], "weights": weights,
            "slots": slots, "rows": {"start": r1(a)[:2], "end": r1(b)[:2], "count": count, "spacing": spacing,
                                     "step": step * (1.2 if far else 1.0), "jitter": 4},
            "height": height, "tilt_max": 6, "scale_z_jitter": 0.15, "seed": seed, "tint_jitter": 0.1,
            "dry_jitter": 0.15, "cast_shadow": not far, "cull_distance": 20000 if far else 12000,
            "z_offset": CROP_SINK.get(kind, 0.0)}


def _stake_line(f, x0, y0, x1, y1, n, h, twine_z):
    """n round stakes from local (x0,y0) to (x1,y1), h cm tall, with twine strung at the given heights."""
    pts = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1)) for i in range(n)]
    for x, y in pts:
        f.box(nxt("Garden_Stake"), x, y, h / 2, 4, 4, h, "stake", shape="cylinder", collide=False)
    L = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for z in twine_z:
        f.box(nxt("Garden_Twine"), (x0 + x1) / 2, (y0 + y1) / 2, z, L, 1.2, 1.2, "twine", yaw=yaw, collide=False)


def build_garden():
    global GARDEN_SCATTER
    GARDEN_SCATTER = []
    for plot, (px, yaw, length, spacing, rows) in enumerate(GARDEN_PLOTS):
        f = Frame(backproject(px), yaw)
        far = plot == 2
        n = len(rows)
        f.box(f"Garden_Bed_{plot + 1}", 0, 0, 1.0, length + 80, n * spacing + 30, 2, "soil_garden", shape="plane", collide=False)
        half = length / 2
        for r, kind in enumerate(rows):
            y = (r - (n - 1) / 2) * spacing
            if kind is None:
                continue                                 # bare brown furrow (ref right plot, between the leafy blocks)
            f.box(nxt("Garden_Ridge"), 0, y, 4.0, length + 20, spacing * 0.6, 8, "soil_ridge", collide=False)
            name = "Crop_Lettuce_Demo" if (plot, r) == CROP_DEMO else f"Crop_{plot + 1}_{r + 1}"
            GARDEN_SCATTER.append(_crop_row(name, kind, f.w(-half, y), f.w(half, y), 300 + plot * 40 + r, far))
        if plot == 0:
            # bean/tomato rows on low stakes with a twine line (ref: thin verticals behind the tall rows)
            for r in (0, 1):
                y = (r - (n - 1) / 2) * spacing - 18
                _stake_line(f, -half, y, half, y, 7, 110, (95,))
        if plot == 1:
            # stakes + twine trellis across the right (upper-right, +x) end of the cabbage/kale block,
            # and the golden ripening-grain strip beyond the last row (ref x ~1225-1290, y 320-385)
            yb = (n - 1) / 2 * spacing
            _stake_line(f, half + 30, spacing, half + 30, yb, 4, 150, (60, 120))
            g0 = yb + 70
            GARDEN_SCATTER.append(_crop_row("Crop_Grain", "grain", f.w(-half, g0), f.w(half, g0), 390,
                                            count=5, spacing=22))
            f.box("Garden_Grain_Bed", 0, g0 + 44, 1.0, length + 40, 140, 2, "soil_garden", shape="plane", collide=False)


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
    for entry in [((1300, 470), 380, 90, "foliage"), ((1300, 640), 520, 120, "foliage"), ((1275, 756), 640, 180, "foliage"),
                                  # Props pass: the primitive porch-bed mounds (old Bush_10..16 + Flowers_*)
                                  # are now the FlowerBed_* meshes (build_flower_bed); the counter skips their
                                  # numbers so the scenario-pinned fence clump keeps Bush_17 / Bush_18.
                                  None,
                                  # R13 (worst cell bottom-centre-right 0.47): the reference shows open mown
                                  # grass with yellow flowers along the front fence and ONE dark leafy clump on
                                  # the fence line at px ~(575-660, 633-690). The old entries put three big
                                  # bright smooth ellipsoids on the near side of the fence (plus a stray at
                                  # (740,745) where the ref has open grass). Now two overlapping ~1 m spheres
                                  # sit on the fence line as one clump; the stray is gone.
                                  ((610, 668), 610, 60, "bush"), ((648, 680), 620, 60, "bush")]:
        if entry is None:
            _counts["Bush"] = 16
            continue
        (bx, by), top, wpx, m = entry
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


def build_flower_bed():
    """Props pass (brief 1 + 7): dense, untidy porch-front flower bed of SM_Hydrangea (white balls),
    SM_Lavender (purple), SM_BlackEyedSusan (yellow) and SM_Shrub_Low (dark green), 40-90 cm, on the
    reference's bed pixels: left bed beside the porch steps, the long bed between the porch front and
    the front fence, and the shrubs by the chimney. Ground-contact picks, jittered yaw, no collision."""
    H, L, S, B = "SM_Hydrangea", "SM_Lavender", "SM_BlackEyedSusan", "SM_Shrub_Low"
    plants = [
        # left bed by the big tree / porch steps (ref x 70-200, y 455-540)
        ((92, 476), H, 0.8), ((122, 466), H, 0.7), ((80, 500), B, 0.95), ((128, 503), B, 0.85),
        ((165, 514), B, 0.9), ((190, 508), S, 0.7), ((108, 522), L, 0.65), ((150, 488), S, 0.6),
        # porch-front bed down to the front fence (ref x 220-470, y 520-640)
        ((232, 540), B, 0.95), ((256, 556), H, 0.75), ((282, 548), L, 0.75), ((292, 568), B, 1.0),
        ((318, 582), S, 0.9), ((342, 574), B, 0.85), ((357, 594), S, 0.8), ((372, 581), L, 0.8),
        ((396, 600), L, 0.9), ((421, 613), B, 0.9), ((447, 618), B, 0.8), ((440, 600), L, 0.7),
        ((330, 600), S, 0.75), ((268, 577), L, 0.65), ((305, 556), H, 0.6), ((246, 528), S, 0.6),
        # by the gate post / chimney base (ref white hydrangea ~(425,540), shrubs ~(460-490,510-525))
        ((425, 541), H, 0.8), ((458, 516), B, 1.1), ((487, 509), B, 0.9), ((470, 528), L, 0.6),
    ]
    # first render: the bed read sparse and low vs the ref's lush 40-90 cm bed -> x1.3 + fill-in plants
    plants += [((210, 532), B, 0.8), ((312, 566), L, 0.7), ((380, 596), B, 0.8), ((408, 588), S, 0.7),
               ((262, 545), B, 0.7), ((350, 560), H, 0.6), ((140, 520), S, 0.6), ((100, 488), B, 0.7)]
    for i, ((u, v), mesh, s) in enumerate(plants):
        s *= 1.3 * (1.0 + 0.08 * math.sin(i * 2.7))
        place_mesh(nxt("FlowerBed"), mesh, backproject((u, v)), (i * 67) % 360, scale=(s, s, s), collide=False)


# R60 (owner addendum B, worst crop lawn_fg 29.7): the ref foreground shows a MULCHED PLANTING STRIP on
# the near side of the front fence - dark brown bark mulch under the rails with a big leafy shrub, spiky
# iris/daylily blade clumps and low ferns in it - plus small yellow flowers (black-eyed susan) scattered
# on the mown grass BEYOND the fence and clover patches. Meshes: the already-imported MegaKit vegetation
# (SM_Bush_Common / SM_Plant_1 / SM_Fern_1 / SM_Clover_2, native MI_Veg_* slot materials - the fence-line
# clump's dark SM_Bush spheres read as blobs) + the props SM_BlackEyedSusan. Bounds = import report
# size_cm + min_z (Quaternius pivots sit at the base centre, so x/y are centred on the pivot).
VEG = "/Game/Meshes/Vegetation/"
VEG_BOUNDS = {
    "SM_Bush_Common": (191.5, 196.5, 158.2, -23.5),
    "SM_Plant_1":     (127.3, 138.6, 101.4, -3.5),
    "SM_Fern_1":      (904.6, 848.7, 268.9, -24.7),
    "SM_Clover_2":    (85.1, 83.7, 126.4, -0.2),
}
# Flat foliage tints, NOT the imported native MI_Veg_*: the pack's Leaves_TwistedTree_C texture is a
# flat RED placeholder (first render: the bush mesh read maroon) and Leaves.png mixes blue/orange/magenta
# leaf variants whose alpha-mask edges rendered white halos. One tint per mesh through the same
# two-sided foliage shader the crop rows use = the ref's solid green masses (R7c lesson).
VEG_TINT = {
    # the shrub shell renders ~2x darker than the ref's lit clumps (inner shells face the camera);
    # lift the tint so the mass reads sunlit like the ref without blowing the lit card edges
    "SM_Bush_Common": [0.52, 0.62, 0.15],
    "SM_Plant_1":     [0.12, 0.17, 0.05],
    "SM_Fern_1":      [0.25, 0.35, 0.10],
    "SM_Clover_2":    [0.30, 0.45, 0.12],
}


def place_veg(name, mesh, pivot, yaw, scale=(1.0, 1.0, 1.0)):
    """MegaKit vegetation mesh at real size with its base on the pivot; flat foliage tint on every slot."""
    sx, sy, sz, mz = VEG_BOUNDS[mesh]
    size = (sx * scale[0], sy * scale[1], sz * scale[2])
    c = rot_z(yaw, (0.0, 0.0, mz + size[2] / 2))
    path = VEG + mesh
    if path not in MATERIALS:
        MATERIALS[path] = {"color": list(VEG_TINT[mesh]), "roughness": 0.85, "shader": "foliage"}
    return add("cube", (pivot[0] + c[0], pivot[1] + c[1], c[2]), size, path, (0, yaw, 0), name, False)


def build_fence_bed():
    """R60 fence-line planting strip (owner addendum B). The strip hugs the NEAR side of the front
    fence right of the gate (ref crop u 560-810): mulch patches first (their ground-contact footprints
    feed grass_exclusions() automatically, so no tufts grow through the bark), then the shrub / spiky /
    fern / clover clumps in it; small black-eyed susans scatter on the mown grass beyond the fence.
    Pixel picks read off loop/reference/training_yard.jpg in the lawn_fg band (u 591-1156, v 650-756)."""
    segs = [((555, 655), (692, 690)), ((692, 690), (800, 730))]
    for i, (pa, pb) in enumerate(segs):
        a, b = backproject(pa), backproject(pb)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
        # near side = the normal pointing TOWARD the camera origin (the camera side of the fence)
        cx, cy = CAM_ORIGIN[0], CAM_ORIGIN[1]
        if (mid[0] + nx - cx) ** 2 + (mid[1] + ny - cy) ** 2 > (mid[0] - nx - cx) ** 2 + (mid[1] - ny - cy) ** 2:
            nx, ny = -nx, -ny
        c = [mid[0] + nx * (95.0 / 2 - 10.0), mid[1] + ny * (95.0 / 2 - 10.0)]
        add("plane", [c[0], c[1], 1.2], [L + 60, 95.0, 0.6], "mulch",
            rot=(0.0, math.degrees(math.atan2(dy, dx)), 0.0), name=f"Mulch_Fence_{i + 1}", collide=False)

    def bed(name, mesh, px, scale):
        return place_veg(name, mesh, backproject(px), (px[0] * 37 + px[1] * 13) % 360, scale)

    # shrubs over the old dark SM_Bush spheres (Bush_17/18 keep their names for the scenarios).
    # Pack meshes are real-world size (bush 1.6 m tall, clover 1.3 m!); the ref strip reads ~1.2 m
    # shrubs, ~0.7 m spiky clumps, ~0.3 m ferns, low clover -> scale down (first render was oversized).
    # Pivots sit ON the mulch band (NEAR side = fence-line v + ~8-15 px, first render had them a few
    # px far side so the rails crossed in front of every plant).
    # 0.85/0.7 not 0.7/0.55: at 0.7 the shrub top (94 cm) sat BELOW the pinned dark Bush_17/18
    # spheres (103 cm) and their smooth silhouettes dominated the clump as a dark blob
    bed(nxt("BedShrub"), "SM_Bush_Common", (622, 681), (0.85, 0.85, 0.85))
    bed(nxt("BedShrub"), "SM_Bush_Common", (658, 691), (0.7, 0.7, 0.7))
    # spiky iris/daylily blade clumps along the strip
    for px, s in [((700, 701), 0.8), ((735, 713), 0.65), ((772, 727), 0.75)]:
        bed(nxt("BedPlant"), "SM_Plant_1", px, (s, s, s))
    # low ferns (904 cm pack mesh at 0.1 = ~90 cm spread, ~27 cm tall) + clover patches in the strip
    for px, s in [((668, 700), 0.1), ((790, 733), 0.08)]:
        bed(nxt("BedFern"), "SM_Fern_1", px, (s, s, s))
    for px, s in [((600, 682), 0.4), ((748, 718), 0.35)]:
        bed(nxt("BedClover"), "SM_Clover_2", px, (s, s, s))
    # small yellow flowers scattered on the mown grass BEYOND the fence (ref: yellow dots right of u~820)
    for i, px in enumerate([(830, 690), (872, 706), (915, 690), (962, 714), (1010, 700), (1062, 726),
                            (1105, 710), (852, 668), (940, 668), (1030, 678), (1092, 690), (985, 742)]):
        place_mesh(nxt("LawnFlower"), "SM_BlackEyedSusan", backproject(px), (i * 67) % 360,
                   scale=(0.42, 0.42, 0.42), collide=False)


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
# R50: the garden crop rows (build_garden -> GARDEN_SCATTER) are appended here; Crop_Lettuce_Demo is now
# the front lettuce row of Garden_Bed_1 (scatter_closeup pin).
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
    # R54 (owner item 3, MEADOW): longer, yellower tufts on the far fields/slopes (brief s4: 20-40 cm,
    # lighter and yellower #a7aa66 than the mown lawn). SM_MeadowTuft_A (the generator's 20-40 cm tuft,
    # imported but unused until now) + the MegaKit tall grasses; dry_jitter 0.55 pushes each instance
    # toward the straw DryColor so the band reads yellow-green, not the lawn's deep green. The 60 m lawn
    # cull cannot see the 105-195 m field band, so the meadow gets its own 160-210 m cull. Exclusions:
    # the far crop strip (Garden_Bed_3 rows must stay planted) and the bare soil strip Field_2.
    meadow = {"name": "Meadow_Fields", "meshes": ["/Game/Meshes/Vegetation/SM_MeadowTuft_A",
              "/Game/Meshes/Vegetation/SM_Grass_Common_Tall", "/Game/Meshes/Vegetation/SM_Grass_Wispy_Tall"],
              "weights": [0.5, 0.25, 0.25], "density": 1.0, "height": [20.0, 40.0], "scale_z_jitter": 0.3,
              "tilt_max": 10, "z_offset": 0.0, "tint_jitter": 0.15, "dry_jitter": 0.55,
              "cull_distance": [16000, 21000], "cast_shadow": False, "seed": 303,
              "region": {"type": "rect", "center": [12140.0, 645.0], "size": [13000.0, 20000.0], "yaw": 0.0},
              "exclude": [_rect_region(by["Garden_Bed_3"], margin=150.0), _rect_region(by["Field_2"], margin=150.0)]}
    return [lawn_yard, lawn_front, meadow] + GARDEN_SCATTER

def build_wear():
    """R52 (owner job 2): bare-dirt wear patches (brief s4 "wear", photo-confirmed): M_FS_Patch planes
    on top of the lawn under the bag stand, the Wing Chun dummy, the two deck step landings and along
    the gate path. Their ground-contact footprints (bottom <= 25 cm, >= 0.1 m2) feed grass_exclusions()
    automatically, so no tufts grow on the dirt. z: 1.0..1.6, sitting exactly on the lawn top (1.0)."""
    def patch(name, center, yaw, sx, sy):
        add("plane", [center[0], center[1], 1.3], [sx, sy, 0.6], "wear_dirt",
            rot=(0.0, yaw, 0.0), name=name, collide=False)

    # under the bag stand: centred on the beam midpoint, aligned with the beam
    a, b = P("BagFrame_A_L"), P("BagFrame_A_R")
    patch("Wear_Bag", [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
          math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 500, 400)
    # under the Wing Chun dummy (same yaw as its sawhorse stand)
    patch("Wear_Dummy", P("WingChunDummy")[:2], YARD_YAW + 90, 340, 300)
    # deck step landings: SM_SideDeck local front = -Y, two 2-tread step boxes (front-left edge,
    # right corner on +X); each patch ~75 cm outward from its step box.
    deck = next(o for o in OBJ if o.get("name") == "Deck")
    for i, (lx, ly) in enumerate([(-130.0, -250.0), (320.0, -100.0)]):
        w = mesh_point(deck["pos"], deck["rot"][1], (lx, ly, 0.0))
        patch(f"Wear_Deck_{i + 1}", w[:2], deck["rot"][1], 280, 240)
    # along the gate path: gate plank -> PathStone_Start -> PathStone_7 (stepping stones already
    # exclude grass; the dirt patches read as the trodden ground between and around them)
    gl, gr = P("Gate_L"), P("Gate_R")
    gm = [(gl[0] + gr[0]) / 2, (gl[1] + gr[1]) / 2]
    ps = next(o for o in OBJ if o.get("name") == "PathStone_Start")["pos"][:2]
    patch("Wear_Path_1", [(gm[0] + ps[0]) / 2, (gm[1] + ps[1]) / 2],
          math.degrees(math.atan2(ps[1] - gm[1], ps[0] - gm[0])), 460, 280)
    p7 = next(o for o in OBJ if o.get("name") == "PathStone_7")["pos"][:2]
    patch("Wear_Path_2", [(ps[0] + p7[0]) / 2, (ps[1] + p7[1]) / 2],
          math.degrees(math.atan2(p7[1] - ps[1], p7[0] - ps[0])), 360, 260)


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
    build_wear()
    build_garden()
    build_vegetation()
    build_flower_bed()
    build_fence_bed()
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
