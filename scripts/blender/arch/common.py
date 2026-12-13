"""Shared helpers for the Training Yard architecture generators.

Conventions (all generators):
  * 1 Blender unit = 1 m. FBX export uses apply_unit_scale so UE imports 1 m -> 100 cm.
  * Z-up in Blender; the FBX carries Blender's default axis conversion (-Z forward, Y up)
    which the UE FBX importer converts back (Blender X -> UE X, Blender Y -> UE -Y, Z -> Z).
  * Origin = ground level (z = 0) at the documented pivot of every asset.
  * Geometry is accumulated in a MeshBuilder (one mesh per asset, one material slot per surface).
  * UVs: real-world scale (1 UV = 1 m). Wood parts carry the grain along U.
  * Vertex colour 'Col' carries mottling / ground grime (multiply in UE if wanted).
  * Everything random uses seeded random.Random -> deterministic output.
"""
import bpy, bmesh, math, random, json, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

# Material slot -> sRGB hex base colour (from the art brief; shaded sides come from lighting)
PALETTE = {
    'wood_siding':   '7d6e5c',
    'wall_backing':  '2a241e',
    'wood_trim':     '4a4036',   # dark fascia / rake / door trim
    'window_trim':   'c9c5bb',   # pale grey-white 10 cm trim
    'window_frame':  'b4afa4',   # sash + muntins
    'window_glass':  '1e2427',
    'door':          '6a5642',
    'metal':         '2b2a28',
    'wood_deck':     '8f8373',
    'wood_post':     '7a6d5d',
    'wood_beam':     '6f6252',
    'wood_rail':     '8d8578',   # weathered split rails
    'wood_fence_post': '857c6f',
    'wood_gate':     '8d8578',
    'wood_pole':     '8a7f6e',
    'roof_shingle':  '8b725d',
    'roof_ridge':    '7a6350',
    'stone_chimney': '8c8678',
    'mortar':        'aaa496',
    'stone':         'bfb6a3',
    'thatch':        '8c7a5a',
    'brushwood':     '6e5d47',
}

def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_rgba(h, linear=True):
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    if linear:
        r, g, b = srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b)
    return (r, g, b, 1.0)

def get_material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    col = hex_rgba(PALETTE.get(name, '808080'))
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = col
        bsdf.inputs['Roughness'].default_value = 0.08 if name == 'window_glass' else (0.45 if name == 'metal' else 0.9)
    if name == 'window_glass':
        m.roughness = 0.1
        m.metallic = 0.3
    else:
        m.roughness = 0.9
    return m

def V(*a):
    if len(a) == 1:
        return Vector(a[0])
    return Vector(a)

def basis_from(ax, ay=None):
    """Orthonormal right-handed basis with ax as first axis."""
    ax = Vector(ax).normalized()
    if ay is None:
        ay = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    ay = Vector(ay)
    ay = (ay - ax * ay.dot(ax)).normalized()
    az = ax.cross(ay).normalized()
    return ax, ay, az


class MeshBuilder:
    def __init__(self, name, seed=1):
        self.name = name
        self.V = []
        self.C = []          # per-vertex tint factor (rgb)
        self.F = []          # (ids, mat, uvs, smooth)
        self.rng = random.Random(seed)
        self.tint = (1.0, 1.0, 1.0)

    # -- primitives ---------------------------------------------------------
    def _v(self, p):
        self.V.append((p[0], p[1], p[2]))
        self.C.append(self.tint)
        return len(self.V) - 1

    def face(self, pts_ids, mat, uvs, smooth=False):
        self.F.append((tuple(pts_ids), mat, tuple(uvs), smooth))

    def hexa(self, pts, mat, frame=None, uvoff=None, smooth=False, tint=None):
        """8 points: bottom ring 0-3, top ring 4-7 (4 above 0). Box-projected UV in `frame`
        (origin, ax, ay, az); grain runs along ax (= U)."""
        pts = [Vector(p) for p in pts]
        if frame is None:
            frame = (Vector((0, 0, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        o, ax, ay, az = frame
        if uvoff is None:
            uvoff = (self.rng.random() * 4.0, self.rng.random() * 4.0)
        old = self.tint
        if tint is not None:
            self.tint = tint
        ids = [self._v(p) for p in pts]
        self.tint = old
        loc = [((p - o).dot(ax), (p - o).dot(ay), (p - o).dot(az)) for p in pts]
        quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for q in quads:
            # dominant local axis of this face's normal
            a, b, c = (pts[q[1]] - pts[q[0]]), (pts[q[2]] - pts[q[0]]), (pts[q[3]] - pts[q[0]])
            n = a.cross(b) + b.cross(c)
            nl = (abs(n.dot(ax)), abs(n.dot(ay)), abs(n.dot(az)))
            k = nl.index(max(nl))
            if k == 2:
                uv = [(loc[i][0], loc[i][1]) for i in q]
            elif k == 1:
                uv = [(loc[i][0], loc[i][2]) for i in q]
            else:
                uv = [(loc[i][2], loc[i][1]) for i in q]
            uv = [(u + uvoff[0], v + uvoff[1]) for u, v in uv]
            self.face([ids[i] for i in q], mat, uv, smooth)

    def box(self, center, size, ax=(1, 0, 0), ay=(0, 1, 0), mat='wood_siding', **kw):
        """Oriented box. size = (len along ax, along ay, along az). Grain along ax."""
        ax, ay, az = basis_from(ax, ay)
        c = Vector(center)
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        pts = []
        for z in (-sz, sz):
            for (x, y) in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
                pts.append(c + ax * x + ay * y + az * z)
        self.hexa(pts, mat, frame=(c, ax, ay, az), **kw)

    def aabb(self, x0, x1, y0, y1, z0, z1, mat, grain='x', **kw):
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        if grain == 'x':
            self.box(c, (dx, dy, dz), (1, 0, 0), (0, 1, 0), mat, **kw)
        elif grain == 'y':
            self.box(c, (dy, dz, dx), (0, 1, 0), (0, 0, 1), mat, **kw)
        else:  # z grain
            self.box(c, (dz, dx, dy), (0, 0, 1), (1, 0, 0), mat, **kw)

    def tube(self, p0, p1, profiles, mat, up=None, offsets=None, caps=True, smooth=True, uvoff=None):
        """Loft a closed profile along p0->p1. profiles: list (one per ring) of lists of 2D pts
        in the (ay, az) plane. offsets: optional per-ring 3D displacement (sag / bend)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        ax, ay, az = basis_from(d, up)
        nr = len(profiles)
        ns = len(profiles[0])
        if uvoff is None:
            uvoff = (self.rng.random() * 4.0, self.rng.random() * 4.0)
        rings = []
        for i, prof in enumerate(profiles):
            t = i / (nr - 1)
            c = p0 + d * t
            if offsets:
                c = c + Vector(offsets[i])
            rings.append([self._v(c + ay * a + az * b) for (a, b) in prof])
        # perimeter coordinate for V
        prof0 = profiles[0]
        per = [0.0]
        for j in range(ns):
            a0, b0 = prof0[j]
            a1, b1 = prof0[(j + 1) % ns]
            per.append(per[-1] + math.hypot(a1 - a0, b1 - b0))
        for i in range(nr - 1):
            u0, u1 = L * i / (nr - 1), L * (i + 1) / (nr - 1)
            for j in range(ns):
                j1 = (j + 1) % ns
                ids = [rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1]]
                uvs = [(u0, per[j]), (u1, per[j]), (u1, per[j + 1]), (u0, per[j + 1])]
                uvs = [(u + uvoff[0], v + uvoff[1]) for u, v in uvs]
                self.face(ids, mat, uvs, smooth)
        if caps:
            for i, rev in ((0, True), (nr - 1, False)):
                ids = list(rings[i])
                prof = profiles[i]
                uvs = [(a + uvoff[0], b + uvoff[1]) for a, b in prof]
                if rev:
                    ids, uvs = ids[::-1], uvs[::-1]
                self.face(ids, mat, uvs, False)

    def rough_log(self, p0, p1, r0, r1=None, mat='wood_post', segs=10, rings=5, noise=0.08,
                  bend=0.0, up=None, flat=None, caps=True):
        """Rough round timber. flat: optional (angle, depth_frac) to make a split face."""
        r1 = r0 if r1 is None else r1
        rng = self.rng
        phase = rng.random() * 6.283
        bdir = rng.random() * 6.283
        profiles, offs = [], []
        p0v, p1v = Vector(p0), Vector(p1)
        ax, ay, az = basis_from(p1v - p0v, up)
        for i in range(rings):
            t = i / (rings - 1)
            r = r0 + (r1 - r0) * t
            prof = []
            for j in range(segs):
                ang = 6.283185 * j / segs
                rr = r * (1 + noise * (rng.random() - 0.5) * 2 + 0.5 * noise * math.sin(3 * ang + phase))
                a, b = math.cos(ang) * rr, math.sin(ang) * rr
                if flat is not None:
                    fa, fd = flat
                    # clip against a plane: points beyond (r*fd) along direction fa get pulled in
                    da = math.cos(ang - fa) * rr
                    lim = r * fd
                    if da > lim:
                        a -= math.cos(fa) * (da - lim)
                        b -= math.sin(fa) * (da - lim)
                prof.append((a, b))
            profiles.append(prof)
            s = math.sin(math.pi * t) * bend
            offs.append(tuple(ay * (s * math.cos(bdir)) + az * (s * math.sin(bdir))))
        self.tube(p0v, p1v, profiles, mat, up=up, offsets=offs, caps=caps)

    def poly_face(self, pts, mat, smooth=False, uvoff=(0, 0)):
        """Single planar face with world box-projected UV."""
        pts = [Vector(p) for p in pts]
        ids = [self._v(p) for p in pts]
        self.face(ids, mat, world_uv(pts, uvoff), smooth)
        return ids

    def raw(self, pts, faces, mat, smooth=False, uvoff=(0, 0)):
        base = len(self.V)
        for p in pts:
            self._v(p)
        for f in faces:
            fp = [Vector(pts[i]) for i in f]
            self.face([base + i for i in f], mat, world_uv(fp, uvoff), smooth)
        return base

    def rock(self, center, radii, mat, rot=None, jitter=0.12, smooth=True):
        """Rounded irregular stone (spherified subdivided cube)."""
        tv, tf = rounded_cube_template()
        rng = self.rng
        R = rot if rot is not None else Matrix.Identity(3)
        c = Vector(center)
        pts = []
        for p in tv:
            q = Vector((p[0] * radii[0], p[1] * radii[1], p[2] * radii[2]))
            q *= (1 + jitter * (rng.random() - 0.5) * 2)
            pts.append(c + R @ q)
        off = (rng.random() * 4, rng.random() * 4)
        self.raw([tuple(p) for p in pts], tf, mat, smooth, off)

    # -- finish ----------------------------------------------------------------
    def build(self, grime=True, grime_height=1.0):
        me = bpy.data.meshes.new(self.name)
        mats = []
        for _, m, _, _ in self.F:
            if m not in mats:
                mats.append(m)
        me.from_pydata(self.V, [], [f[0] for f in self.F])
        me.update()
        for m in mats:
            me.materials.append(get_material(m))
        mi = [mats.index(f[1]) for f in self.F]
        me.polygons.foreach_set('material_index', mi)
        me.polygons.foreach_set('use_smooth', [f[3] for f in self.F])
        uvl = me.uv_layers.new(name='UVMap')
        flat = []
        for f in self.F:
            for uv in f[2]:
                flat.extend(uv)
        uvl.data.foreach_set('uv', flat)
        # vertex colour: tint * ground grime (darker, slightly greener near the ground)
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        cols = []
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                t = self.C[vi]
                z = self.V[vi][2]
                g = 1.0
                if grime:
                    g = 0.72 + 0.28 * min(1.0, max(0.0, z / grime_height))
                cols.extend((t[0] * g * 0.97, t[1] * g, t[2] * g * 0.93, 1.0))
        ca.data.foreach_set('color', cols)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.validate()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def world_uv(pts, off=(0, 0)):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        n += pts[i].cross(pts[(i + 1) % len(pts)])
    a = (abs(n.x), abs(n.y), abs(n.z))
    k = a.index(max(a))
    if k == 2:
        return [(p.x + off[0], p.y + off[1]) for p in pts]
    if k == 1:
        return [(p.x + off[0], p.z + off[1]) for p in pts]
    return [(p.y + off[0], p.z + off[1]) for p in pts]


_RC = None
def rounded_cube_template(cuts=1, spher=0.55):
    global _RC
    if _RC:
        return _RC
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        s = v.co.normalized()
        v.co = v.co.lerp(s * 1.2, spher)
        v.co *= 1.0 / 1.0
    bm.verts.index_update()
    tv = [tuple(v.co) for v in bm.verts]
    # normalise to unit half-extent
    m = max(max(abs(c) for c in p) for p in tv)
    tv = [(p[0] / m, p[1] / m, p[2] / m) for p in tv]
    tf = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    _RC = (tv, tf)
    return _RC


def circle(r, n, rng=None, noise=0.0):
    out = []
    for j in range(n):
        a = 6.283185 * j / n
        rr = r * (1 + (noise * (rng.random() - 0.5) * 2 if rng else 0))
        out.append((math.cos(a) * rr, math.sin(a) * rr))
    return out


# ------------------------------------------------------------------ scene / io
def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = os.path.join(REPO, 'assets_src', 'yard', 'arch')
    preview = True
    only = None
    i = 0
    while i < len(argv):
        if argv[i] == '--out':
            out = argv[i + 1]; i += 1
        elif argv[i] == '--no-preview':
            preview = False
        elif argv[i] == '--only':
            only = argv[i + 1]; i += 1
        i += 1
    if not os.path.isabs(out):
        out = os.path.join(REPO, out)
    return out, preview, only


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0


def export_fbx(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', global_scale=1.0,
        axis_forward='-Z', axis_up='Y', use_triangles=True, mesh_smooth_type='FACE',
        use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
        path_mode='STRIP', embed_textures=False, use_custom_props=False)


def bbox(ob):
    xs = [v.co.x for v in ob.data.vertices]
    ys = [v.co.y for v in ob.data.vertices]
    zs = [v.co.z for v in ob.data.vertices]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def update_manifest(out, entries):
    path = os.path.join(out, 'manifest.json')
    data = {}
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    data.setdefault('_conventions', {
        'units': '1 Blender unit = 1 m; FBX exported with apply_unit_scale (UnitScaleFactor) so UE imports cm at true size',
        'axes': 'Z-up. Blender -Y = asset front (porch/camera side). Default UE FBX import maps Blender +X -> UE +X, Blender +Y -> UE -Y.',
        'uv': 'UV0 real-world box/loft projection, 1 UV unit = 1 m; wood grain along U',
        'vertex_color': "'Col' = per-part mottling x ground grime (optional multiply)",
        'materials': 'slot names describe surfaces; base colours are the brief hex values',
    })
    assets = data.setdefault('assets', {})
    assets.update(entries)
    data['assets'] = dict(sorted(assets.items()))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


# ------------------------------------------------------------------ preview
def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_render(res=(1344, 756)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_shadows = True
    sh.shadow_intensity = 0.55
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0
    sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor = 0.6
    sh.curvature_valley_factor = 0.8
    sc.display.light_direction = (-0.55, -0.45, 0.70)
    sc.display.shadow_shift = 0.05
    try:
        sc.display_settings.display_device = 'sRGB'
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.exposure = 0.9
    except Exception:
        pass
    if sc.world is None:
        sc.world = bpy.data.worlds.new('W')
    sc.world.color = hex_rgba('e4e4de')[:3]
    sc.render.film_transparent = False


def add_preview_helpers(fig_xy, ground_size=60.0):
    mb = MeshBuilder('_preview_ground', 3)
    s = ground_size
    mb.poly_face([(-s, -s, -0.003), (s, -s, -0.003), (s, s, -0.003), (-s, s, -0.003)], 'preview_grass')
    g = mb.build(grime=False)
    m = get_material('preview_grass'); m.diffuse_color = hex_rgba('8a9a4e')
    fb = MeshBuilder('_ref_figure_180cm', 4)
    x, y = fig_xy
    fb.aabb(x - 0.2, x + 0.2, y - 0.12, y + 0.12, 0, 1.55, 'preview_figure')
    fb.box((x, y, 1.68), (0.22, 0.22, 0.24), mat='preview_figure')
    f = fb.build(grime=False)
    m = get_material('preview_figure'); m.diffuse_color = hex_rgba('c0392b')
    return [g, f]


def render_preview(path, target, cam_pos, lens=35, res=(1344, 756)):
    setup_render(res)
    cam_data = bpy.data.cameras.new('PreviewCam')
    cam_data.lens = lens
    cam_data.clip_end = 1000
    cam = bpy.data.objects.new('PreviewCam', cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(cam_pos)
    look_at(cam, target)
    print('[cam]', tuple(cam.location), tuple(target), [ (o.name, tuple(o.location), tuple(o.dimensions)) for o in bpy.context.scene.objects])
    bpy.context.scene.camera = cam
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def auto_camera(ob, az_deg=-50.0, el_deg=30.0, fill=1.35, lens=35, extra=None):
    """Camera at azimuth (deg, from +X toward +Y) / elevation looking at bbox centre."""
    (x0, y0, z0), (x1, y1, z1) = bbox(ob)
    if extra:
        x0, y0 = min(x0, extra[0] - 0.25), min(y0, extra[1] - 0.25)
        x1, y1 = max(x1, extra[0] + 0.25), max(y1, extra[1] + 0.25)
        z1 = max(z1, 1.8)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    rad = max(x1 - x0, y1 - y0, z1 - z0, 1.9) * 0.5 * math.sqrt(2)
    fov = 2 * math.atan(36 / 2 / lens)
    dist = rad * fill / math.tan(fov / 2) + 0.5
    az, el = math.radians(az_deg), math.radians(el_deg)
    pos = c + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * dist
    return c, pos


def run_assets(builders, script_name):
    """builders: list of (asset_name, fn() -> (obj, info dict))."""
    out, preview, only = args()
    entries = {}
    for name, fn in builders:
        if only and name != only:
            continue
        clear_scene()
        ob, info = fn()
        ob.name = name
        fbx = os.path.join(out, name + '.fbx')
        export_fbx(ob, fbx)
        (x0, y0, z0), (x1, y1, z1) = bbox(ob)
        slots = [m.name for m in ob.data.materials]
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        entries[name] = {
            'fbx': os.path.relpath(fbx, REPO).replace('\\', '/'),
            'generator': 'scripts/blender/arch/' + script_name,
            'pivot': info.get('pivot', 'ground level, centre of footprint'),
            'bbox_cm': [round((x1 - x0) * 100, 1), round((y1 - y0) * 100, 1), round((z1 - z0) * 100, 1)],
            'bbox_min_cm': [round(x0 * 100, 1), round(y0 * 100, 1), round(z0 * 100, 1)],
            'bbox_max_cm': [round(x1 * 100, 1), round(y1 * 100, 1), round(z1 * 100, 1)],
            'material_slots': slots,
            'triangles': tris,
            'notes': info.get('notes', ''),
            'preview': 'assets_src/yard/arch/previews/%s.png' % name,
        }
        print('[arch] %s bbox_cm=%s tris=%d slots=%s' % (name, entries[name]['bbox_cm'], tris, slots))
        if preview:
            fig = info.get('figure_xy', (x0 - 0.6, y1))
            add_preview_helpers(fig)
            tgt, pos = auto_camera(ob, info.get('cam_az', -55), info.get('cam_el', 28), info.get('cam_fill', 1.25), extra=fig)
            render_preview(os.path.join(out, 'previews', name + '.png'), tgt, pos)
    update_manifest(out, entries)
    return entries
