#!/usr/bin/env python3
"""Visuals overhaul (owner 2026-12-13): create the Training Yard parent materials FSAreaBuilder's
material "shader" key instances at runtime (FSAreaBuilder::MakeShaderMaterial / ShaderMaterialPath).

One-shot editor-Python asset generator (headless), patterned on make_textured_material.py:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<abs>/Content/Data/make_yard_materials.py -unattended -nosplash -nullrhi
Result file: %TEMP%/make_yard_materials_out.txt (print() is invisible in -run=pythonscript).

/Game/Materials/M_FS_Ground  (shader "ground", opaque) - non-tiling lawn:
  BaseTexture/DetailTexture (texture objects) sampled world-aligned at TileSize / Tile2Size cm and
  blended by DetailBlend; their luminance / DetailMean only MODULATES a large-scale colour ramp
  ColorDark -> ColorMid -> ColorSun driven by MacroTexture (greyscale noise) at MacroSize cm plus a
  0.31x octave, so the lawn has sun/shade/dry patches instead of a repeating scan. Roughness.
/Game/Materials/M_FS_Patch   (shader "patch", masked, dithered) - dirt wear patch / footpath on a plane:
  BaseTexture world-aligned at TileSize x Tint; opacity = soft radial falloff of the plane UVs broken
  by MacroTexture noise (MacroSize cm), EdgeSoftness = ramp width. Roughness.
/Game/Materials/M_FS_Foliage (shader "foliage", masked, two-sided, ISM usage) - grass / plants:
  BaseTexture (mesh UV0; alpha = opacity mask) x Tint x VertexColor (VertexColorAmount); per-instance
  custom data 0 = brightness jitter (x(1+d0)), 1 = dry amount (lerp toward luminance x DryColor).
Idempotent (re-running overwrites). Deterministic.
"""
import os
import unreal

PKG = "/Game/Materials"
LINES = []
_OUT = os.path.join(os.environ.get("TEMP", "."), "make_yard_materials_out.txt")


def note(msg):
    LINES.append(str(msg))
    unreal.log("[make_yard_materials] " + str(msg))


def flush():
    with open(_OUT, "w") as f:
        f.write("\n".join(LINES))


def fail(msg):
    note("FAIL " + str(msg))
    flush()
    raise RuntimeError(str(msg))


mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
WHITE = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
if WHITE is None:
    WHITE = unreal.load_asset("/Engine/EngineResources/DefaultTexture")


class G:
    """Tiny graph builder around MaterialEditingLibrary."""

    def __init__(self, name):
        if not eal.does_directory_exist(PKG):
            eal.make_directory(PKG)
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        self.mat = tools.create_asset(name, PKG, unreal.Material, unreal.MaterialFactoryNew(), overwrite_existing=True)
        if self.mat is None:
            fail("create_asset failed for " + name)
        self.name = name
        self.x = -2400
        self.y = -800

    def e(self, cls, **props):
        self.y += 90
        if self.y > 1200:
            self.y, self.x = -800, self.x + 260
        n = mel.create_material_expression(self.mat, cls, self.x, self.y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def conn(self, src, dst, pin, sout=""):
        names = [n.lower() for n in mel.get_material_expression_input_names(dst)]
        low = pin.lower()
        match = [n for n in names if n == low] or [n for n in names if low in n]
        if not match and len(names) == 1:
            match = names
        if not match:
            fail("%s: no input %r on %s (has %s)" % (self.name, pin, dst.get_name(), names))
        if not mel.connect_material_expressions(src, sout, dst, match[0]):
            fail("%s: connect %s.%s -> %s.%s rejected" % (self.name, src.get_name(), sout, dst.get_name(), match[0]))

    # --- parameters
    def tex(self, pname):
        n = self.e(unreal.MaterialExpressionTextureObjectParameter, parameter_name=pname)
        if WHITE:
            n.set_editor_property("texture", WHITE)
        return n

    def scalar(self, pname, v):
        return self.e(unreal.MaterialExpressionScalarParameter, parameter_name=pname, default_value=float(v))

    def vec(self, pname, rgb):
        return self.e(unreal.MaterialExpressionVectorParameter, parameter_name=pname,
                      default_value=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))

    def const3(self, rgb):
        return self.e(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))

    def const(self, v):
        return self.e(unreal.MaterialExpressionConstant, r=float(v))

    # --- math
    def bin(self, cls, a, b):
        n = self.e(cls)
        self.conn(a, n, "a")
        self.conn(b, n, "b")
        return n

    def mul(self, a, b):
        return self.bin(unreal.MaterialExpressionMultiply, a, b)

    def div(self, a, b):
        return self.bin(unreal.MaterialExpressionDivide, a, b)

    def add(self, a, b):
        return self.bin(unreal.MaterialExpressionAdd, a, b)

    def sub(self, a, b):
        return self.bin(unreal.MaterialExpressionSubtract, a, b)

    def dot(self, a, b):
        return self.bin(unreal.MaterialExpressionDotProduct, a, b)

    def lerp(self, a, b, t):
        n = self.e(unreal.MaterialExpressionLinearInterpolate)
        self.conn(a, n, "a")
        self.conn(b, n, "b")
        self.conn(t, n, "alpha")
        return n

    def sat(self, a):
        n = self.e(unreal.MaterialExpressionSaturate)
        self.conn(a, n, "input")
        return n

    def power(self, a, exp):
        n = self.e(unreal.MaterialExpressionPower, const_exponent=float(exp))
        self.conn(a, n, "base")
        return n

    def mask(self, a, chans):
        n = self.e(unreal.MaterialExpressionComponentMask)
        for c in ("r", "g", "b", "a"):
            n.set_editor_property(c, c in chans)
        self.conn(a, n, "input")
        return n

    def sample(self, texobj, uv, sout=""):
        s = self.e(unreal.MaterialExpressionTextureSample)
        self.conn(texobj, s, "tex")
        self.conn(uv, s, "uv")
        return s

    def world_xy(self):
        return self.mask(self.e(unreal.MaterialExpressionWorldPosition), "rg")

    def out(self, node, prop, sout=""):
        if not mel.connect_material_property(node, sout, prop):
            fail("%s: output %s rejected" % (self.name, prop))

    def finish(self, want_params):
        self.mat.set_editor_property("used_with_instanced_static_meshes", True)
        try:
            mel.recompile_material(self.mat)   # needs a renderer; -nullrhi commandlets compile on first use instead
        except Exception as ex:
            note("%s: recompile skipped (%s)" % (self.name, str(ex).split(":")[0]))
        if not eal.save_loaded_asset(self.mat):
            fail(self.name + ": save failed")
        got = [str(p) for p in list(mel.get_scalar_parameter_names(self.mat)) + list(mel.get_vector_parameter_names(self.mat))
               + list(mel.get_texture_parameter_names(self.mat))]
        missing = [p for p in want_params if p not in got]
        if missing:
            fail("%s: parameters missing %s (got %s)" % (self.name, missing, got))
        note("%s OK params %s" % (self.name, sorted(got)))


LUM = (0.2126, 0.7152, 0.0722)


def macro_value(g, macro_tex, size_param):
    """0..1 large-scale noise: two octaves of the macro texture (sRGB-decoded, re-encoded by ^0.4545)."""
    xy = g.world_xy()
    uv1 = g.div(xy, size_param)
    uv2 = g.div(xy, g.mul(size_param, g.const(0.31)))
    m1 = g.mask(g.sample(macro_tex, uv1), "r")
    m2 = g.mask(g.sample(macro_tex, uv2), "r")
    m = g.lerp(m1, m2, g.const(0.35))
    return g.power(m, 0.4545)


# =============================================================================== M_FS_Ground
g = G("M_FS_Ground")
base, detail, macro = g.tex("BaseTexture"), g.tex("DetailTexture"), g.tex("MacroTexture")
tile, tile2, msize = g.scalar("TileSize", 200), g.scalar("Tile2Size", 47), g.scalar("MacroSize", 2400)
blend, dmean, rough = g.scalar("DetailBlend", 0.45), g.scalar("DetailMean", 0.25), g.scalar("Roughness", 0.95)
csun, cmid, cdark = g.vec("ColorSun", (0.275, 0.356, 0.085)), g.vec("ColorMid", (0.147, 0.250, 0.048)), g.vec("ColorDark", (0.080, 0.144, 0.027))
xy = g.world_xy()
s1 = g.sample(base, g.div(xy, tile))
s2 = g.sample(detail, g.div(xy, tile2))
tex = g.lerp(s1, s2, blend)
lum = g.div(g.dot(tex, g.const3(LUM)), dmean)
m = macro_value(g, macro, msize)
m2 = g.mul(m, g.const(2.0))
low = g.lerp(cdark, cmid, g.sat(m2))
ramp = g.lerp(low, csun, g.sat(g.sub(m2, g.const(1.0))))
color = g.mul(ramp, g.power(lum, 1.0))
g.out(color, unreal.MaterialProperty.MP_BASE_COLOR)
g.out(rough, unreal.MaterialProperty.MP_ROUGHNESS)
g.finish(["BaseTexture", "DetailTexture", "MacroTexture", "TileSize", "Tile2Size", "MacroSize", "DetailBlend",
          "DetailMean", "Roughness", "ColorSun", "ColorMid", "ColorDark"])

# =============================================================================== M_FS_Patch
g = G("M_FS_Patch")
g.mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
g.mat.set_editor_property("opacity_mask_clip_value", 0.5)
base, macro = g.tex("BaseTexture"), g.tex("MacroTexture")
tile, msize, soft = g.scalar("TileSize", 150), g.scalar("MacroSize", 300), g.scalar("EdgeSoftness", 0.35)
tint, rough = g.vec("Tint", (1, 1, 1)), g.scalar("Roughness", 1.0)
xy = g.world_xy()
color = g.mul(g.sample(base, g.div(xy, tile)), tint)
uv = g.e(unreal.MaterialExpressionTextureCoordinate)
c = g.mul(g.sub(uv, g.const(0.5)), g.const(2.0))
d = g.e(unreal.MaterialExpressionLength)
g.conn(c, d, "input")
noise = macro_value(g, macro, msize)
edge = g.add(g.sub(g.const(1.0), d), g.mul(g.sub(noise, g.const(0.5)), g.const(0.8)))
alpha = g.sat(g.div(edge, g.add(soft, g.const(0.01))))
# (DitherTemporalAA is not exposed to editor Python: the noise-broken edge itself reads irregular.)
g.out(color, unreal.MaterialProperty.MP_BASE_COLOR)
g.out(rough, unreal.MaterialProperty.MP_ROUGHNESS)
g.out(alpha, unreal.MaterialProperty.MP_OPACITY_MASK)
g.finish(["BaseTexture", "MacroTexture", "TileSize", "MacroSize", "EdgeSoftness", "Tint", "Roughness"])

# =============================================================================== M_FS_Foliage
g = G("M_FS_Foliage")
g.mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
g.mat.set_editor_property("two_sided", True)
g.mat.set_editor_property("opacity_mask_clip_value", 0.33)
base = g.tex("BaseTexture")
tint, rough = g.vec("Tint", (1, 1, 1)), g.scalar("Roughness", 0.85)
vca, dryc = g.scalar("VertexColorAmount", 1.0), g.vec("DryColor", (1.25, 1.05, 0.55))
uv = g.e(unreal.MaterialExpressionTextureCoordinate)
s = g.sample(base, uv)
rgb = g.mask(s, "rgb")
# FBX vertex colours arrive as raw sRGB bytes (VertexColor node = byte/255, not decoded): ^2.2 -> linear,
# otherwise the lawn-tuft blades (#3d5222..#94a858 authored) render pale washed-out straw.
vc = g.power(g.mask(g.e(unreal.MaterialExpressionVertexColor), "rgb"), 2.2)
vcol = g.lerp(g.const3((1, 1, 1)), vc, vca)
c0 = g.mul(g.mul(rgb, tint), vcol)
d0 = g.e(unreal.MaterialExpressionPerInstanceCustomData, data_index=0)
d1 = g.e(unreal.MaterialExpressionPerInstanceCustomData, data_index=1)
c1 = g.mul(c0, g.add(g.const(1.0), d0))
dry = g.mul(g.dot(c1, g.const3(LUM)), dryc)
c2 = g.lerp(c1, dry, g.sat(d1))
# Opacity = the sample's "A" output pin. (Was ComponentMask(A) of the default output, which is the float3
# RGB pin -> "not enough components" -> M_FS_Foliage failed to compile and every foliage MI rendered with
# the grey/black Default Material: the "black lawn blades" bug.)
# Two-sided foliage shading: blades/leaves transmit sun from behind (SubsurfaceColor = albedo x
# Transmission) instead of reading black on the side facing away from the sun.
g.mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
trans = g.scalar("Transmission", 0.6)
g.out(c2, unreal.MaterialProperty.MP_BASE_COLOR)
g.out(rough, unreal.MaterialProperty.MP_ROUGHNESS)
g.out(g.mul(c2, trans), unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
g.out(s, unreal.MaterialProperty.MP_OPACITY_MASK, "A")
g.finish(["BaseTexture", "Tint", "Roughness", "VertexColorAmount", "DryColor", "Transmission"])

note("OK")
flush()
unreal.log("[make_yard_materials] OK")
