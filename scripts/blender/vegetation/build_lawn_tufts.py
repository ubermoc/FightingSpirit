"""Procedural short-lawn / meadow grass tufts for the Training Yard scatter (visuals overhaul).

Run headless:
  blender.exe -b --factory-startup --python scripts/blender/vegetation/build_lawn_tufts.py -- <out_dir> [<preview_dir>]

Writes <out_dir>/SM_LawnTuft_A.fbx, SM_LawnTuft_B.fbx, SM_MeadowTuft_A.fbx (+ tufts.json with tri counts / bounds)
and, when a preview dir is given, a PNG preview per tuft. Real scale (Blender metres -> UE cm via
apply_unit_scale). Each blade is a curved, tapered strip (2 quads + tip triangle = 5 tris) with a
per-vertex colour ramp (dark olive base -> lighter tip, a few straw-yellow blades) that M_FS_Foliage
multiplies in (VertexColor). Pivot at the tuft base centre, Z up. Deterministic (seeded).
"""
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath("assets_src/yard/vegetation")
PREV = os.path.abspath(argv[1]) if len(argv) > 1 else None
os.makedirs(OUT, exist_ok=True)
if PREV:
    os.makedirs(PREV, exist_ok=True)


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


BASE = hexc("#3d5222")      # shaded blade base (sRGB)
MID = hexc("#6d8a3e")       # brief mid lawn
TIP = hexc("#94a858")       # sunlit tips
STRAW = hexc("#a59a5a")     # dry blades


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def make_tuft(name, seed, n_blades, radius, h_range, w_range, lean_max, dry_frac):
    rnd = random.Random(seed)
    bm = bmesh.new()
    col = bm.loops.layers.color.new("Col")
    for _ in range(n_blades):
        # clustered toward the centre (real tufts), sqrt for an even disc otherwise
        r = radius * (rnd.random() ** 0.75)
        a = rnd.uniform(0, 2 * math.pi)
        base = Vector((r * math.cos(a), r * math.sin(a), -0.004))
        h = rnd.uniform(*h_range)
        w = rnd.uniform(*w_range)
        face_yaw = rnd.uniform(0, 2 * math.pi)
        # lean outward from the centre + random, curving more toward the tip
        lean_dir = Vector((math.cos(a), math.sin(a), 0)) * 0.6 + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * 0.4
        if lean_dir.length > 1e-6:
            lean_dir.normalize()
        lean = rnd.uniform(0.15, 1.0) * lean_max
        side = Vector((math.cos(face_yaw), math.sin(face_yaw), 0))
        dry = rnd.random() < dry_frac
        shade = rnd.uniform(0.85, 1.12)
        pts = []
        for t, wt in ((0.0, 1.0), (0.45, 0.8), (0.8, 0.45), (1.0, 0.0)):
            bend = lean * (t ** 1.7) * h
            z = h * (t - 0.18 * lean * t * t)
            c = base + lean_dir * bend + Vector((0, 0, z))
            pts.append((c, wt * w * 0.5, t))
        ring = []
        for c, hw, t in pts:
            if hw > 0:
                ring.append((bm.verts.new(c - side * hw), bm.verts.new(c + side * hw), t))
            else:
                ring.append((bm.verts.new(c), None, t))

        def vcol(t):
            if dry:
                c = lerp3(lerp3(BASE, STRAW, 0.5), STRAW, t)
            else:
                c = lerp3(BASE, MID, min(1.0, t * 1.6)) if t < 0.6 else lerp3(MID, TIP, (t - 0.6) / 0.4)
            return tuple(min(1.0, x * shade) for x in c) + (1.0,)

        faces = []
        for i in range(len(ring) - 1):
            l0, r0, t0 = ring[i]
            l1, r1, t1 = ring[i + 1]
            if r1 is None:
                f = bm.faces.new((l0, r0, l1))
                faces.append((f, (t0, t0, t1)))
            else:
                f = bm.faces.new((l0, r0, r1, l1))
                faces.append((f, (t0, t0, t1, t1)))
        for f, ts in faces:
            for loop, t in zip(f.loops, ts):
                loop[col] = vcol(t)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.get("Grass") or bpy.data.materials.new("Grass")
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export_fbx(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    kw = dict(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
              apply_scale_options='FBX_SCALE_NONE', global_scale=1.0, axis_forward='-Z', axis_up='Y',
              mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
              use_custom_props=False, path_mode='STRIP')
    try:
        bpy.ops.export_scene.fbx(colors_type='SRGB', **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)


def preview(ob, path):
    sc = bpy.context.scene
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH'):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.render.resolution_x, sc.render.resolution_y = 700, 500
    mat = ob.data.materials[0]
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    if not sc.world:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0.8, 0.82, 0.85)
    if not bpy.data.objects.get("_Ground"):
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
        g = bpy.context.active_object
        g.name = "_Ground"
        gm = bpy.data.materials.new("_g")
        gm.diffuse_color = (0.25, 0.2, 0.12, 1)
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.2, 0.12, 1)
        g.data.materials.append(gm)
        sd = bpy.data.lights.new("_Sun", "SUN")
        sd.energy = 4.0
        sun = bpy.data.objects.new("_Sun", sd)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(50), 0, math.radians(-120))
        cd = bpy.data.cameras.new("_Cam")
        cam = bpy.data.objects.new("_Cam", cd)
        sc.collection.objects.link(cam)
        sc.camera = cam
    for o in sc.objects:
        if o.type == 'MESH' and not o.name.startswith("_"):
            o.hide_render = o is not ob
    h = max(v.co.z for v in ob.data.vertices)
    cam = sc.camera
    dist = max(0.5, h * 4.0)
    cam.location = (0, -dist, h * 1.3 + 0.05)
    cam.rotation_euler = (math.radians(75), 0, 0)
    cam.data.lens = 50
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# clear factory scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

JOBS = [
    # name, seed, blades, footprint radius (m), blade height (m), blade width (m), lean, dry fraction
    ("SM_LawnTuft_A", 11, 56, 0.15, (0.04, 0.09), (0.006, 0.010), 0.55, 0.06),
    ("SM_LawnTuft_B", 23, 44, 0.14, (0.035, 0.075), (0.006, 0.011), 0.75, 0.12),
    ("SM_MeadowTuft_A", 37, 60, 0.17, (0.20, 0.40), (0.007, 0.012), 0.45, 0.18),
]
report = {}
for name, seed, n, rad, hr, wr, lean, dry in JOBS:
    ob = make_tuft(name, seed, n, rad, hr, wr, lean, dry)
    path = os.path.join(OUT, name + ".fbx")
    export_fbx(ob, path)
    cs = [v.co for v in ob.data.vertices]
    bb = [[round(min(c[i] for c in cs) * 100, 1) for i in range(3)], [round(max(c[i] for c in cs) * 100, 1) for i in range(3)]]
    report[name] = {"tris": len(ob.data.polygons), "bounds_cm": bb, "fbx": os.path.basename(path)}
    if PREV:
        preview(ob, os.path.join(PREV, name + ".png"))
with open(os.path.join(OUT, "tufts.json"), "w") as f:
    json.dump(report, f, indent=1)
print("TUFTS", json.dumps(report))
