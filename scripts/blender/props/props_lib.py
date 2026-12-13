"""Shared geometry / material / export / preview helpers for the Training Yard prop generators.

Runs inside Blender (bpy). Units: 1 Blender unit = 1 m (scene unit scale 1.0). The FBX exporter writes
UnitScaleFactor=100 (cm), so Unreal imports at real size in cm with import uniform scale 1.0.
Axes: Z up. "Front" of an asset faces Blender -Y.

Every asset is built with an MB (mesh builder) = one bmesh, one object, material slots named after surfaces.
All randomness is seeded (random.Random(seed) + mathutils.noise with a seed offset) -> deterministic output.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

# --------------------------------------------------------------------------------------------- materials
PALETTE = {
    # timber
    'wood_rough': '#8a7a64',      # weathered grey-brown timber (stumps, frames) - brief 3
    'wood_grey': '#8d8578',       # silver-grey weathered wood (fence-like, bare post parts) - brief 5
    'wood_end_dark': '#5e5242',   # darker end grain / stump tops
    'wood_dark_red': '#6b3a26',   # Wing Chun dummy - brief 3
    'wood_weathered': '#8f8373',  # deck-like silver brown planks - brief 2
    'wood_brown': '#7a5c40',      # chairs, staffs, barrels
    'wood_staff_dark': '#5a4330',
    'bamboo': '#c4ad74',
    'canvas': '#d9d0c0',          # heavy bag - brief 3
    'leather': '#5a4434',
    'rope': '#b59a6b',            # sisal / hemp - brief 3
    'metal': '#4c4a46',
    'metal_rust': '#6e4a33',
    'plastic_blue': '#2c6db8',
    'stone_pale': '#d6d0c4',      # ring stones - brief 3 range #b3ada0..#d6d0c4
    'stone': '#c5beb1',
    'stone_grey': '#b3ada0',
    'terracotta': '#a8613f',
    'soil': '#4e3a28',
    'wicker': '#8a6a44',
    'leaf': '#4f6e2f',
    'leaf_dark': '#3a5226',
    'leaf_silver': '#8e9c80',
    'flower_white': '#eceee4',
    'flower_purple': '#7258a0',
    'flower_yellow': '#e3b22a',
    'flower_center': '#3a2416',
    'flower_pink': '#cf7f97',
    'stem': '#5d7238',
}


def hex_rgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)  # sRGB -> linear


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    rgb = hex_rgb(PALETTE.get(name, '#ff00ff'))
    m.diffuse_color = (*rgb, 1.0)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.85
        if name.startswith('metal'):
            bsdf.inputs['Metallic'].default_value = 0.6
            bsdf.inputs['Roughness'].default_value = 0.55
        if name == 'plastic_blue':
            bsdf.inputs['Roughness'].default_value = 0.45
    return m


# --------------------------------------------------------------------------------------------- helpers
def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def nz(p, seed, freq=1.0):
    """Deterministic 3D noise in [-1,1]."""
    o = Vector((seed * 7.137 + 11.3, seed * 3.711 - 5.1, seed * 1.913 + 2.7))
    return noise.noise(p * freq + o)


def perp(t):
    a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    n = t.cross(a)
    n.normalize()
    return n


class MB:
    """Mesh builder: one bmesh with named material slots and per-loop UVs (metres)."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.mats = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, verts, mat, uvs=None, smooth=False):
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = self.mi(mat)
        f.smooth = smooth
        if uvs is None:
            self._box_uv(f)
        else:
            for l, uv in zip(f.loops, uvs):
                l[self.uv].uv = uv
        return f

    def _box_uv(self, f, mat_inv=None):
        n = f.normal if f.normal.length > 0 else Vector((0, 0, 1))
        if mat_inv is not None:
            n = (mat_inv.to_3x3() @ n)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co if mat_inv is None else mat_inv @ l.vert.co
            if ax == 0:
                uv = (p.y, p.z)
            elif ax == 1:
                uv = (p.x, p.z)
            else:
                uv = (p.x, p.y)
            l[self.uv].uv = uv

    def vert(self, co):
        return self.bm.verts.new(co)

    # ----------------------------------------------------------------- tube / log sweep
    def tube(self, pts, radii, mat, segs=10, cap0=None, cap1=None, noise_amp=0.0, noise_freq=6.0, seed=0,
             square=2.0, grain=0.0, smooth=True, aspect=1.0, closed=False, twist=0.0, up_hint=None):
        """Sweep a (super)elliptic profile along polyline pts. radii: scalar or per-point list.
        noise_amp: relative radial noise. grain: extra vertical-groove noise (wood checks).
        cap0/cap1: material name for start/end cap (None = open)."""
        pts = [Vector(p) for p in pts]
        n = len(pts)
        if not isinstance(radii, (list, tuple)):
            radii = [radii] * n
        tans = []
        for i in range(n):
            if closed:
                t = pts[(i + 1) % n] - pts[(i - 1) % n]
            else:
                t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            t.normalize()
            tans.append(t)
        N = perp(tans[0]) if up_hint is None else (Vector(up_hint) - tans[0] * tans[0].dot(Vector(up_hint))).normalized()
        frames = []
        for i in range(n):
            t = tans[i]
            N = N - t * N.dot(t)
            if N.length < 1e-6:
                N = perp(t)
            N.normalize()
            B = t.cross(N)
            frames.append((N, B))
        L = [0.0]
        for i in range(1, n):
            L.append(L[-1] + (pts[i] - pts[i - 1]).length)
        circ = 2 * math.pi * (sum(radii) / n)
        rings = []
        for i in range(n):
            Nn, Bb = frames[i]
            ring = []
            for j in range(segs):
                a = 2 * math.pi * j / segs + twist * L[i]
                c, s = math.cos(a), math.sin(a)
                if square != 2.0:
                    c = math.copysign(abs(c) ** (2.0 / square), c)
                    s = math.copysign(abs(s) ** (2.0 / square), s)
                r = radii[i]
                if noise_amp or grain:
                    q = Vector((math.cos(a), math.sin(a), L[i] * 0.35))
                    d = noise_amp * nz(q * noise_freq * 0.25 + Vector((0, 0, L[i] * 2.0)), seed)
                    if grain:
                        g = nz(Vector((math.cos(a) * 9, math.sin(a) * 9, L[i] * 0.6)), seed + 17)
                        d -= grain * max(0.0, g) ** 2
                    r *= (1 + d)
                ring.append(self.vert(pts[i] + Nn * (c * r) + Bb * (s * r * aspect)))
            rings.append(ring)
        segN = n if closed else n - 1
        for i in range(segN):
            r0, r1 = rings[i], rings[(i + 1) % n]
            v0, v1 = L[i], (L[i + 1] if i + 1 < n else L[-1] + (pts[0] - pts[-1]).length)
            for j in range(segs):
                j1 = (j + 1) % segs
                u0, u1 = circ * j / segs, circ * (j + 1) / segs
                self.face([r0[j], r0[j1], r1[j1], r1[j]], mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth)
        if not closed:
            for cap, idx, flip in ((cap0, 0, True), (cap1, n - 1, False)):
                if not cap:
                    continue
                ring = rings[idx]
                c = sum((v.co for v in ring), Vector()) / segs
                cv = self.vert(c)
                dup = [self.vert(v.co) for v in ring]  # split verts -> hard edge
                Nn, Bb = frames[idx]
                for j in range(segs):
                    j1 = (j + 1) % segs
                    tri = [cv, dup[j1], dup[j]] if flip else [cv, dup[j], dup[j1]]
                    uvs = [((v.co - c).dot(Nn), (v.co - c).dot(Bb)) for v in tri]
                    self.face(tri, cap, uvs, False)
        return rings

    def log(self, p0, p1, r0, r1=None, mat='wood_rough', segs=10, rings=None, seed=0, bend=0.02, noise_amp=0.09,
            cap=None, grain=0.35, square=2.0, smooth=True):
        """Rough round timber between p0 and p1 with gentle seeded bends and bark-less irregularity."""
        p0, p1 = Vector(p0), Vector(p1)
        r1 = r0 if r1 is None else r1
        length = (p1 - p0).length
        if rings is None:
            rings = max(3, int(length / 0.12) + 2)
        d = (p1 - p0).normalized()
        a = perp(d)
        b = d.cross(a)
        pts, rad = [], []
        for i in range(rings):
            t = i / (rings - 1)
            off = (a * nz(Vector((t * 2.1, 0.3, 0)), seed) + b * nz(Vector((t * 2.1, 5.3, 0)), seed)) * bend * math.sin(math.pi * t)
            pts.append(p0.lerp(p1, t) + off)
            rad.append(r0 + (r1 - r0) * t)
        cap_mat = cap if cap else 'wood_end_dark'
        return self.tube(pts, rad, mat, segs, cap0=cap_mat, cap1=cap_mat, noise_amp=noise_amp, seed=seed,
                         grain=grain, square=square, smooth=smooth)

    # ----------------------------------------------------------------- lathe (revolve profile about Z)
    def lathe(self, prof, mat, segs=24, center=(0, 0, 0), noise_amp=0.0, seed=0, smooth=True, mats=None,
              close_start=False, close_end=False):
        """prof: list of (r, z). mats: optional per-span material list (len(prof)-1)."""
        c = Vector(center)
        rings = []
        for (r, z) in prof:
            ring = []
            for j in range(segs):
                a = 2 * math.pi * j / segs
                rr = r
                if noise_amp:
                    rr *= 1 + noise_amp * nz(Vector((math.cos(a), math.sin(a), z * 3)), seed, 2.0)
                ring.append(self.vert(c + Vector((math.cos(a) * rr, math.sin(a) * rr, z))))
            rings.append(ring)
        v = [0.0]
        for i in range(1, len(prof)):
            v.append(v[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        circ = 2 * math.pi * max(r for r, _ in prof)
        for i in range(len(prof) - 1):
            m = mats[i] if mats else mat
            for j in range(segs):
                j1 = (j + 1) % segs
                u0, u1 = circ * j / segs, circ * (j + 1) / segs
                self.face([rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]], m,
                          [(u0, v[i]), (u1, v[i]), (u1, v[i + 1]), (u0, v[i + 1])], smooth)
        for flag, idx, flip in ((close_start, 0, True), (close_end, -1, False)):
            if not flag:
                continue
            ring = rings[idx]
            cz = prof[idx][1]
            cv = self.vert(c + Vector((0, 0, cz)))
            for j in range(segs):
                j1 = (j + 1) % segs
                tri = [cv, ring[j1], ring[j]] if flip else [cv, ring[j], ring[j1]]
                self.face(tri, flag if isinstance(flag, str) else mat,
                          [((p.co - c).x, (p.co - c).y) for p in tri], smooth)
        return rings

    # ----------------------------------------------------------------- box / plank
    def box(self, center, size, mat, rot=(0, 0, 0), bevel=0.006, jitter=0.0, seed=0):
        """Plank / block. size=(x,y,z) metres, rot=euler XYZ radians. Box UVs in local space (metres)."""
        from mathutils import Euler
        M = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal(
            (size[0], size[1], size[2], 1))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        verts = ret['verts']
        faces = list({f for v in verts for f in v.link_faces})
        mi = self.mi(mat)
        for f in faces:
            f.material_index = mi
            f.smooth = False
        if jitter:
            rng = random.Random(seed)
            for v in verts:
                v.co += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter
        if bevel:
            edges = list({e for v in verts for e in v.link_edges})
            res = bmesh.ops.bevel(self.bm, geom=edges + list(verts), offset=bevel, segments=1, affect='EDGES',
                                  profile=0.5, material=mi, clamp_overlap=True)
            faces = list(set(faces) | set(res.get('faces', [])))
        R = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        Ri = R.inverted()
        for f in faces:
            if f.is_valid:
                f.normal_update()
                f.material_index = mi
                self._box_uv(f, Ri)
        return faces

    # ----------------------------------------------------------------- blobs (stones, foliage volumes)
    def blob(self, center, radii, mat, subdiv=2, noise_amp=0.15, noise_freq=2.0, seed=0, floor=None, smooth=True,
             lumps=0.0, lump_freq=6.0):
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=1.0, matrix=Matrix.Identity(4))
        verts = ret['verts']
        c = Vector(center)
        for v in verts:
            d = v.co.normalized()
            k = 1 + noise_amp * nz(d, seed, noise_freq)
            if lumps:
                k += lumps * abs(nz(d, seed + 31, lump_freq))
            p = Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2])) * k
            v.co = c + p
            if floor is not None and v.co.z < floor:
                v.co.z = floor
        faces = list({f for v in verts for f in v.link_faces})
        mi = self.mi(mat)
        for f in faces:
            f.material_index = mi
            f.smooth = smooth
            f.normal_update()
            # spherical-ish UV in metres (box projection works fine for small rounded objects)
            self._box_uv(f)
        return verts

    # ----------------------------------------------------------------- leaf (bent quad)
    def leaf(self, pos, nrm, tang, length, width, mat, cup=0.25, droop=0.0):
        pos, nrm, tang = Vector(pos), Vector(nrm).normalized(), Vector(tang).normalized()
        side = nrm.cross(tang).normalized()
        base = self.vert(pos)
        tip = self.vert(pos + tang * length - nrm * droop * length)
        mid = pos + tang * (length * 0.42)
        l = self.vert(mid + side * width * 0.5 + nrm * cup * width)
        r = self.vert(mid - side * width * 0.5 + nrm * cup * width)
        self.face([base, r, tip, l], mat, [(0.5, 0), (1, 0.45), (0.5, 1), (0, 0.45)], True)

    # ----------------------------------------------------------------- band ring (barrel hoop etc.)
    def hoop(self, z, radius, height, thick, mat, segs=24, center=(0, 0, 0)):
        prof = [(radius, z - height / 2), (radius + thick, z - height / 2), (radius + thick, z + height / 2),
                (radius, z + height / 2)]
        return self.lathe(prof, mat, segs, center=center, smooth=False)

    # ----------------------------------------------------------------- finish
    def to_object(self, coll=None):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if not v.link_faces], dist=0.0)
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        bm.normal_update()
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(get_mat(m))
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def world_bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


def export_fbx(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_NONE', global_scale=1.0, axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False,
                             bake_anim=False, use_custom_props=False, path_mode='STRIP')


# --------------------------------------------------------------------------------------------- preview scene
def setup_preview_scene():
    sc = bpy.context.scene
    engine_ok = False
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = eng
            engine_ok = True
            break
        except TypeError:
            pass
    if not engine_ok:
        sc.render.engine = 'BLENDER_WORKBENCH'
    try:
        sc.view_settings.view_transform = 'Standard'
    except TypeError:
        pass
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('PreviewWorld')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (*hex_rgb('#e4e4dc'), 1)
        bg.inputs[1].default_value = 0.9
    w.color = hex_rgb('#e4e4dc')
    sc.world = w
    # ground
    gm = bpy.data.materials.new('_ground')
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hex_rgb('#8a9a4e'), 1)
    gm.diffuse_color = (*hex_rgb('#8a9a4e'), 1)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = '_Ground'
    g.data.materials.append(gm)
    # sun: low, from the left and slightly behind the camera (brief 0)
    sd = bpy.data.lights.new('_Sun', 'SUN')
    sd.energy = 4.0
    sd.angle = math.radians(3)
    sun = bpy.data.objects.new('_Sun', sd)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(58), 0, math.radians(-120))
    # camera
    cd = bpy.data.cameras.new('_Cam')
    cd.type = 'ORTHO'
    cam = bpy.data.objects.new('_Cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # 180 cm reference box (wire bars, orange)
    rm = bpy.data.materials.new('_refbox')
    rm.use_nodes = True
    rm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.9, 0.35, 0.05, 1)
    rm.diffuse_color = (0.9, 0.35, 0.05, 1)
    mb = MB('_RefBox180')
    W, D, H, t = 0.45, 0.25, 1.80, 0.012
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            mb.box((x, y, H / 2), (t, t, H), '_refbox', bevel=0)
    for z in (t / 2, H - t / 2, 0.9):
        for y in (-D / 2, D / 2):
            mb.box((0, y, z), (W, t, t), '_refbox', bevel=0)
        for x in (-W / 2, W / 2):
            mb.box((x, 0, z), (t, D, t), '_refbox', bevel=0)
    ref = mb.to_object()
    ref.data.materials.clear()
    ref.data.materials.append(rm)
    return cam, ref


def frame_camera(cam, mn, mx, res=(900, 700), elev=28.0, azim=-35.0, margin=1.12):
    """Ortho 3/4 view from front-left (camera at -Y, -X side) looking down elev degrees."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    c = (mn + mx) / 2
    e, a = math.radians(elev), math.radians(azim)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    dist = (mx - mn).length * 2 + 5
    cam.location = c + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    Mi = cam.matrix_world.inverted()
    xs, ys = [], []
    for x in (mn.x, mx.x):
        for y in (mn.y, mx.y):
            for z in (mn.z, mx.z):
                p = Mi @ Vector((x, y, z))
                xs.append(p.x)
                ys.append(p.y)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    asp = res[0] / res[1]
    cam.data.ortho_scale = max(w, h * asp) * margin
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    cam.data.clip_end = dist * 3


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
