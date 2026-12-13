#!/usr/bin/env python3
"""S8 step (2): create /Game/Materials/M_FS_Textured (fix_plan.md, owner asked 2026-12-12).

One-shot editor-Python asset generator (headless):
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Content/Data/make_textured_material.py ...

Material contract (FSAreaBuilder step (3) will drive these through dynamic instances):
  BaseTexture      texture-object parameter - the tiling albedo (T_Wood / T_Shingle / T_Grass / T_Stone)
  Tint             vector parameter, default white - multiplies the texture (area JSON material color)
  TileSize         scalar parameter, default 200 - world cm covered by one texture tile (world-scale tiling)
  Roughness        scalar parameter, default 0.85 - flat roughness fallback
  NormalTexture    texture-object parameter, default none (R67, owner modernisation item 1) - DX-convention
                   tangent-space normal sampled with the SAME triplanar UVs as the albedo
  RoughnessTexture texture-object parameter, default none (R67) - greyscale roughness, same triplanar UVs
  NormalStrength   scalar parameter, default 0 - 0 = flat normal (0,0,1), 1 = full decoded texture normal
  RoughnessMix     scalar parameter, default 0 - 0 = flat Roughness scalar, 1 = roughness texture

UVs are world-scale triplanar: AbsoluteWorldPosition / TileSize projected on XY/XZ/YZ and blended by
the L1-normalised, sharpened (|N|^4) normal-axis weights, so the tile size is constant in the world on every face orientation
(BasicShapes are scaled per object, mesh UVs would stretch). Idempotent: re-running overwrites.

Deterministic: no clock, no randomness. Pure asset generation; nothing is rendered by this script.
"""
import unreal

MAT_NAME = "M_FS_Textured"
MAT_PACKAGE = "/Game/Materials"
MAT_PATH = MAT_PACKAGE + "/" + MAT_NAME

LINES = []


def note(msg):
    LINES.append(str(msg))
    unreal.log("[make_textured_material] " + str(msg))


def fail(msg):
    note("FAIL " + str(msg))
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))
    raise RuntimeError(str(msg))


import os
_OUT = os.path.join(os.environ.get("TEMP", "."), "make_textured_material_out.txt")

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

# --- asset -------------------------------------------------------------------
if not eal.does_directory_exist(MAT_PACKAGE):
    eal.make_directory(MAT_PACKAGE)
tools = unreal.AssetToolsHelpers.get_asset_tools()
mat = tools.create_asset(MAT_NAME, MAT_PACKAGE, unreal.Material,
                         unreal.MaterialFactoryNew(), overwrite_existing=True)
if mat is None:
    fail("create_asset returned None for " + MAT_PATH)
note("material " + MAT_PATH)


def expr(cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def input_names(e):
    return [n.lower() for n in mel.get_material_expression_input_names(e)]


def conn(src, sout, dst, din_want):
    """Connect src.sout -> dst input: exact name, else substring, else the sole input of a
    single-input node (Abs/Normalize/ComponentMask name their pin 'Input'). No silent wrong-pin fallback."""
    names = input_names(dst)
    low = din_want.lower()
    match = [n for n in names if n == low] or [n for n in names if low in n]
    if not match and len(names) == 1:
        match = names
    if not match:
        fail("no input containing %r on %s (has %s)" % (din_want, dst.get_name(), names))
    if not mel.connect_material_expressions(src, sout, dst, match[0]):
        fail("connect %s.%s -> %s.%s rejected" % (src.get_name(), sout, dst.get_name(), match[0]))


# --- parameters --------------------------------------------------------------
tex_param = expr(unreal.MaterialExpressionTextureObjectParameter, -1200, -400)
tex_param.set_editor_property("parameter_name", "BaseTexture")

tint = expr(unreal.MaterialExpressionVectorParameter, -400, 600)
tint.set_editor_property("parameter_name", "Tint")
tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

tile = expr(unreal.MaterialExpressionScalarParameter, -1200, 200)
tile.set_editor_property("parameter_name", "TileSize")
tile.set_editor_property("default_value", 200.0)

rough = expr(unreal.MaterialExpressionScalarParameter, -400, 800)
rough.set_editor_property("parameter_name", "Roughness")
rough.set_editor_property("default_value", 0.85)

# --- PBR maps (R67, owner modernisation item 1): optional normal + roughness ---------------
nrm_param = expr(unreal.MaterialExpressionTextureObjectParameter, -1200, -600)
nrm_param.set_editor_property("parameter_name", "NormalTexture")

rgh_param = expr(unreal.MaterialExpressionTextureObjectParameter, -1200, -900)
rgh_param.set_editor_property("parameter_name", "RoughnessTexture")

nstr = expr(unreal.MaterialExpressionScalarParameter, -1200, 400)
nstr.set_editor_property("parameter_name", "NormalStrength")
nstr.set_editor_property("default_value", 0.0)   # flat until the builder binds a map + sets 1

rmix = expr(unreal.MaterialExpressionScalarParameter, -1200, 600)
rmix.set_editor_property("parameter_name", "RoughnessMix")
rmix.set_editor_property("default_value", 0.0)   # flat Roughness scalar until a map is bound

# --- world position / TileSize ------------------------------------------------
world = expr(unreal.MaterialExpressionWorldPosition, -1400, 0)
pos = expr(unreal.MaterialExpressionDivide, -1000, 0)          # P = world / TileSize
conn(world, "", pos, "a")
conn(tile, "", pos, "b")

# --- normal-axis weights -------------------------------------------------------
nrm = expr(unreal.MaterialExpressionVertexNormalWS, -1400, -200)
nabs = expr(unreal.MaterialExpressionAbs, -1200, -200)
conn(nrm, "", nabs, "a")
# R24: weights must SUM to 1 (L1), not have unit length: Normalize(|N|) summed to up to 1.41 on faces between
# two axes (1.39 at the cabin's 34 deg yaw), brightening every non-axis-aligned face and breaking the builder's
# mean-preserving Tint. Sharpen (|N|^4) so one projection dominates (less ghosting of the two plank patterns),
# then divide by the component sum.
npow = expr(unreal.MaterialExpressionPower, -1150, -200)
conn(nabs, "", npow, "base")
npow.set_editor_property("const_exponent", 4.0)
ones = expr(unreal.MaterialExpressionConstant3Vector, -1150, -100)
ones.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
nsum = expr(unreal.MaterialExpressionDotProduct, -1100, -150)
conn(npow, "", nsum, "a")
conn(ones, "", nsum, "b")
nnrm = expr(unreal.MaterialExpressionDivide, -1050, -200)   # w = |N|^4 / sum(|N|^4)
conn(npow, "", nnrm, "a")
conn(nsum, "", nnrm, "b")


def weight(ch, x, y):
    m = expr(unreal.MaterialExpressionComponentMask, x, y)
    for c in ("r", "g", "b", "a"):
        m.set_editor_property(c, c == ch)
    conn(nnrm, "", m, "input")
    return m


wx = weight("r", -900, -300)
wy = weight("g", -900, -200)
wz = weight("b", -900, -100)

# --- triplanar projections + samples -------------------------------------------
def projection(axes, x, y):
    m = expr(unreal.MaterialExpressionComponentMask, x, y)
    for c in ("r", "g", "b", "a"):
        m.set_editor_property(c, c in axes)
    conn(pos, "", m, "input")
    return m


def sample(uv, x, y):
    s = expr(unreal.MaterialExpressionTextureSample, x, y)
    conn(tex_param, "", s, "tex")
    conn(uv, "", s, "uv")
    return s


uv_xy = projection(("r", "g"), -700, -400)
uv_xz = projection(("r", "b"), -700, -200)
uv_yz = projection(("g", "b"), -700, 0)
s_xy = sample(uv_xy, -500, -400)
s_xz = sample(uv_xz, -500, -200)
s_yz = sample(uv_yz, -500, 0)


def blend(src, weight_expr, x, y):
    m = expr(unreal.MaterialExpressionMultiply, x, y)
    conn(src, "", m, "a")
    conn(weight_expr, "", m, "b")
    return m


c_xy = blend(s_xy, wz, -200, -400)   # top/bottom faces sample XY
c_xz = blend(s_xz, wy, -200, -200)   # +/-Y faces sample XZ
c_yz = blend(s_yz, wx, -200, 0)      # +/-X faces sample YZ
add1 = expr(unreal.MaterialExpressionAdd, 0, -300)
conn(c_xy, "", add1, "a")
conn(c_xz, "", add1, "b")
add2 = expr(unreal.MaterialExpressionAdd, 200, -200)
conn(add1, "", add2, "a")
conn(c_yz, "", add2, "b")

tinted = expr(unreal.MaterialExpressionMultiply, 400, 0)
conn(add2, "", tinted, "a")
conn(tint, "", tinted, "b")


# --- PBR maps: same triplanar UVs/weights, decoded normal + roughness mix (R67) ------------
def sample_param(tp, uv, x, y):
    s = expr(unreal.MaterialExpressionTextureSample, x, y)
    conn(tp, "", s, "tex")
    conn(uv, "", s, "uv")
    return s


def tri_blend(pairs, x, y):
    """sum_i sample_i * weight_i (same pattern as the albedo blend above, factored for reuse)."""
    acc = None
    for i, (s, w) in enumerate(pairs):
        mul = expr(unreal.MaterialExpressionMultiply, x + i * 90, y)
        conn(s, "", mul, "a")
        conn(w, "", mul, "b")
        if acc is None:
            acc = mul
        else:
            add = expr(unreal.MaterialExpressionAdd, x + i * 90 + 45, y)
            conn(acc, "", add, "a")
            conn(mul, "", add, "b")
            acc = add
    return acc


n_tex = tri_blend([(sample_param(nrm_param, uv_xy, -500, -650), wz),
                   (sample_param(nrm_param, uv_xz, -500, -750), wy),
                   (sample_param(nrm_param, uv_yz, -500, -850), wx)], 100, -650)
# N = tex * 2 - 1, then lerp(flat (0,0,1), N, NormalStrength), normalised -> MP_NORMAL
n_two = expr(unreal.MaterialExpressionConstant3Vector, 200, -600)
n_two.set_editor_property("constant", unreal.LinearColor(2.0, 2.0, 2.0, 1.0))
n_mul = expr(unreal.MaterialExpressionMultiply, 300, -650)
conn(n_tex, "", n_mul, "a")
conn(n_two, "", n_mul, "b")
n_one = expr(unreal.MaterialExpressionConstant3Vector, 200, -550)
n_one.set_editor_property("constant", unreal.LinearColor(-1.0, -1.0, -1.0, 0.0))
n_dec = expr(unreal.MaterialExpressionAdd, 400, -650)
conn(n_mul, "", n_dec, "a")
conn(n_one, "", n_dec, "b")
n_flat = expr(unreal.MaterialExpressionConstant3Vector, 400, -550)
n_flat.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
n_lerp = expr(unreal.MaterialExpressionLinearInterpolate, 550, -650)
conn(n_flat, "", n_lerp, "a")
conn(n_dec, "", n_lerp, "b")
conn(nstr, "", n_lerp, "alpha")
n_norm = expr(unreal.MaterialExpressionNormalize, 650, -650)
conn(n_lerp, "", n_norm, "input")

r_tex = tri_blend([(sample_param(rgh_param, uv_xy, -500, -950), wz),
                   (sample_param(rgh_param, uv_xz, -500, -1050), wy),
                   (sample_param(rgh_param, uv_yz, -500, -1150), wx)], 100, -950)
r_rough = expr(unreal.MaterialExpressionLinearInterpolate, 550, -950)
conn(rough, "", r_rough, "a")
conn(r_tex, "", r_rough, "b")
conn(rmix, "", r_rough, "alpha")

# --- outputs --------------------------------------------------------------------
if not mel.connect_material_property(tinted, "", unreal.MaterialProperty.MP_BASE_COLOR):
    fail("BaseColor connection rejected")
if not mel.connect_material_property(r_rough, "", unreal.MaterialProperty.MP_ROUGHNESS):
    fail("Roughness connection rejected")
if not mel.connect_material_property(n_norm, "", unreal.MaterialProperty.MP_NORMAL):
    fail("Normal connection rejected")
note("graph: 6 parameters, triplanar world-scale UVs, BaseColor+Roughness+Normal connected")

saved = eal.save_loaded_asset(mat)
note("saved=%s" % saved)
if not saved:
    fail("save_loaded_asset returned false")

# sanity: parameter names registered on the asset
vparams = mel.get_vector_parameter_names(mat)
sparams = mel.get_scalar_parameter_names(mat)
tparams = mel.get_texture_parameter_names(mat)
note("vector params: %s" % vparams)
note("scalar params: %s" % sparams)
note("texture params: %s" % tparams)
for want, got in (("Tint", vparams), ("TileSize", sparams), ("Roughness", sparams), ("BaseTexture", tparams),
                  ("NormalStrength", sparams), ("RoughnessMix", sparams),
                  ("NormalTexture", tparams), ("RoughnessTexture", tparams)):
    if want not in [str(g) for g in got]:
        fail("parameter %s missing (got %s)" % (want, got))

with open(_OUT, "w") as f:
    f.write("\n".join(LINES))
unreal.log("[make_textured_material] OK " + MAT_PATH)