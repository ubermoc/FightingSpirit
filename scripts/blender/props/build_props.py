"""Training Yard props + training equipment generator (Blender headless).

  blender.exe -b --factory-startup --python scripts/blender/props/build_props.py -- --out assets_src/yard/props
        [--only SM_BagStand,SM_HeavyBag] [--no-preview] [--no-lineup]

Writes <out>/<SM_Name>.fbx, <out>/previews/<SM_Name>.png, <out>/previews/_lineup.png, <out>/manifest.json.
All geometry is procedural and seeded (deterministic). See props_lib.py for unit/axis handling.
"""
import bpy, sys, os, math, json, random
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
import props_lib
importlib.reload(props_lib)
from props_lib import MB, nz, perp, tri_count, world_bbox, export_fbx, setup_preview_scene, frame_camera, render_to

TAU = 2 * math.pi
ASSETS = {}   # name -> (builder, pivot, notes)


def asset(name, pivot='ground centre', notes=''):
    def deco(fn):
        ASSETS[name] = (fn, pivot, notes)
        return fn
    return deco


def rot_z(v, a):
    c, s = math.cos(a), math.sin(a)
    return Vector((v.x * c - v.y * s, v.x * s + v.y * c, v.z))


# ================================================================================ heavy-bag stand + bag
BEAM_AXIS_Z = 2.52      # beam centre line; beam radius 0.08 -> top 2.60 m (brief: ~2.6 m)
BAG_PIVOT_Z = 1.90      # bag pivot = top of canvas body; body 1.00 m -> bottom 0.90 m (brief: ~90 cm)
BAG_HW = 0.14           # strap + ring hardware height above the canvas top
ROPE_LEN = BEAM_AXIS_Z - (BAG_PIVOT_Z + BAG_HW)   # 0.48 m from beam axis to bag ring top


@asset('SM_BagStand', notes='Heavy-bag frame. Beam along X, 2.8 m long, top at 260 cm (axis 252 cm). '
       'Each end: vertical round-ish 15 cm post, knee braces to the beam, two foot struts splayed front/back '
       '(inverted V) on a ground sill cross-tie - construction read from the photo. Hang SM_BagRope at '
       '(0,0,252 cm) and SM_HeavyBag at (0,0,190 cm) in stand space.')
def bag_stand():
    m = MB('SM_BagStand')
    s = 11
    # top beam, slightly squarish rough timber
    m.log((-1.40, 0, BEAM_AXIS_Z), (1.40, 0, BEAM_AXIS_Z), 0.08, mat='wood_rough', segs=12, seed=s, bend=0.012,
          noise_amp=0.05, square=2.6)
    for side, x in ((0, -1.12), (1, 1.12)):
        sd = s + 10 * side
        top = BEAM_AXIS_Z - 0.06
        m.log((x, 0, 0.0), (x + 0.01, 0.005, top), 0.075, 0.07, mat='wood_rough', segs=12, seed=sd + 1,
              bend=0.015, square=2.4)
        # knee braces (post -> beam, inward along X)
        inward = 1 if x < 0 else -1
        m.log((x, 0, 1.98), (x + inward * 0.52, 0, BEAM_AXIS_Z - 0.04), 0.05, mat='wood_rough', segs=8,
              seed=sd + 2, bend=0.006, square=2.4)
        # foot struts: inverted V splayed front/back, meeting the post at ~0.85 m
        for k, y in enumerate((-0.62, 0.62)):
            m.log((x, y, 0.04), (x, y * 0.06, 0.86), 0.055, mat='wood_rough', segs=8, seed=sd + 3 + k,
                  bend=0.008, square=2.4)
        # low cross-tie / ground sill joining the strut feet
        m.log((x, -0.72, 0.06), (x, 0.72, 0.06), 0.06, mat='wood_rough', segs=8, seed=sd + 6, bend=0.01,
              square=3.0)
    # small metal eye bolt under beam centre
    m.tube([(0, 0, BEAM_AXIS_Z - 0.075), (0, 0, BEAM_AXIS_Z - 0.11)], 0.008, 'metal', segs=6)
    return m


@asset('SM_HeavyBag', pivot='top centre of canvas body (z=0); body hangs to z=-100 cm, straps/ring rise to +14 cm',
       notes='Place pivot at 190 cm (bag bottom at 90 cm). Cream canvas, vertical seams, leather band + label, '
       'top gathered by four straps into a steel ring.')
def heavy_bag():
    m = MB('SM_HeavyBag')
    R, H = 0.175, 1.00
    prof = [(0.0, -H), (0.08, -H + 0.004), (0.135, -H + 0.016), (0.162, -H + 0.04), (R, -H + 0.09)]
    zs = [-H + 0.18 + i * (H - 0.30) / 7 for i in range(8)]
    prof += [(R * (1 + 0.012 * math.sin(i * 1.7)), z) for i, z in enumerate(zs)]
    prof += [(R, -0.07), (0.165, -0.03), (0.145, -0.01), (0.11, 0.0), (0.06, 0.02), (0.0, 0.03)]
    m.lathe(prof, 'canvas', segs=24, noise_amp=0.012, seed=3)
    # vertical seams (thin ridges)
    for k in range(4):
        a = TAU * k / 4 + 0.3
        pts = [Vector((math.cos(a) * (R + 0.002), math.sin(a) * (R + 0.002), z)) for z in (-H + 0.09, -0.07)]
        m.tube(pts, 0.004, 'canvas', segs=4, smooth=True)
    # leather band ~ upper third, plus a small label patch
    m.hoop(-0.30, R + 0.001, 0.07, 0.006, 'leather', segs=24)
    m.hoop(-0.88, R - 0.004, 0.04, 0.006, 'leather', segs=24)
    m.box((0, -R - 0.006, -0.30), (0.12, 0.01, 0.10), 'leather', bevel=0.002)
    # straps from the rim to the ring
    ring_z = BAG_HW - 0.03
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4
        p0 = Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.04))
        p1 = Vector((math.cos(a) * 0.02, math.sin(a) * 0.02, ring_z - 0.02))
        m.tube([p0, p0.lerp(p1, 0.5) + Vector((0, 0, 0.01)), p1], 0.007, 'leather', segs=4, square=6, aspect=0.35,
               smooth=False)
    # steel ring (torus in XZ plane)
    pts = [Vector((math.cos(TAU * i / 12) * 0.03, 0, ring_z + math.sin(TAU * i / 12) * 0.03)) for i in range(12)]
    m.tube(pts, 0.005, 'metal', segs=6, closed=True)
    return m


@asset('SM_BagRope', pivot='beam axis (loop centre); rope hangs to z=-48 cm',
       notes='3-strand twisted hemp rope looped around the 16 cm beam with an S-hook at the end. '
       'Place at the bag stand beam axis (0,0,252 cm); hook meets SM_HeavyBag ring at 204 cm.')
def bag_rope():
    m = MB('SM_BagRope')
    # loop around beam (YZ plane), radius beam r + rope r
    rl = 0.092
    loop = [Vector((0.012 * math.sin(TAU * i / 16), math.cos(TAU * i / 16) * rl, math.sin(TAU * i / 16) * rl))
            for i in range(16)]
    m.tube(loop, 0.011, 'rope', segs=6, closed=True)
    # twisted 3-strand drop
    top, bot = -rl, -(ROPE_LEN - 0.07)
    n = 40
    for k in range(3):
        pts = []
        for i in range(n + 1):
            t = i / n
            z = top + (bot - top) * t
            a = TAU * k / 3 + (z * TAU / 0.045)
            pts.append(Vector((math.cos(a) * 0.0055, math.sin(a) * 0.0055, z)))
        m.tube(pts, 0.0065, 'rope', segs=5, cap0='rope', cap1='rope')
    # whipping knot + S hook
    m.lathe([(0.0, bot - 0.012), (0.012, bot - 0.01), (0.014, bot + 0.01), (0.0, bot + 0.02)], 'rope', segs=8)
    hook = []
    for i in range(15):
        a = math.pi * 1.0 * i / 14
        hook.append(Vector((math.sin(a) * 0.022, 0, bot - 0.012 - 0.022 + math.cos(a) * 0.022)))
    for i in range(1, 15):
        a = math.pi * i / 14
        hook.append(Vector((-math.sin(a) * 0.022, 0, bot - 0.012 - 0.066 + math.cos(a) * 0.022)))
    m.tube(hook, 0.004, 'metal', segs=6, cap0='metal', cap1='metal')
    return m


# ================================================================================ Wing Chun dummy
@asset('SM_WingChunDummy', notes='Red-brown 25 cm trunk 160 cm tall (base 12 cm up), two upper arms angled forward '
       '(-Y) in a V, one lower middle arm, one bent leg, on a splayed two-leg sawhorse stand + foot block.')
def wing_chun():
    m = MB('SM_WingChunDummy')
    mat = 'wood_dark_red'
    z0, z1 = 0.12, 1.72
    pts = [Vector((0, 0, z0 + (z1 - z0) * i / 12)) for i in range(13)]
    rad = [0.125] * 12 + [0.12]
    rings = m.tube(pts, rad, mat, segs=20, cap0='wood_end_dark', noise_amp=0.015, grain=0.03, seed=5)
    # domed top
    m.lathe([(0.12, z1), (0.105, z1 + 0.03), (0.06, z1 + 0.05), (0.0, z1 + 0.055)], mat, segs=20)
    # upper arms: from z 1.42, spread +-14 deg, angled slightly up, 50 cm
    for sx in (-1, 1):
        a = math.radians(14) * sx
        d = Vector((math.sin(a), -math.cos(a), 0.12)).normalized()
        p0 = Vector((math.sin(a) * 0.08, -0.08, 1.42))
        m.tube([p0, p0 + d * 0.25, p0 + d * 0.50], [0.03, 0.026, 0.022], mat, segs=8, cap1=mat)
    # middle arm, slightly lower, straight forward, slightly down
    p0 = Vector((0, -0.09, 1.16))
    d = Vector((0, -1, -0.08)).normalized()
    m.tube([p0, p0 + d * 0.25, p0 + d * 0.48], [0.03, 0.027, 0.023], mat, segs=8, cap1=mat)
    # bent leg: out forward-down then down
    p0 = Vector((0.03, -0.10, 0.55))
    p1 = p0 + Vector((0.04, -0.30, -0.06))
    p2 = p1 + Vector((0.06, -0.06, -0.30))
    m.tube([p0, p1 + Vector((0, 0.02, 0.02)), p1, p2], [0.042, 0.04, 0.04, 0.036], mat, segs=8, cap1=mat)
    # sawhorse stand: foot block under trunk + two splayed legs bolted to the trunk at ~0.62 m
    m.box((0, 0, 0.06), (0.30, 0.30, 0.12), mat, bevel=0.012, jitter=0.004, seed=1)
    for k, (dx, dy) in enumerate(((0.55, 0.32), (-0.55, 0.32))):
        m.log((dx * 0.12, 0.10, 0.62), (dx, dy, 0.03), 0.045, mat=mat, segs=8, seed=40 + k, bend=0.006,
              noise_amp=0.03, grain=0.05, cap='wood_end_dark', square=3.0)
    # cross brace between the legs, behind trunk
    m.log((-0.36, 0.25, 0.22), (0.36, 0.25, 0.22), 0.03, mat=mat, segs=6, seed=44, bend=0.0, noise_amp=0.02,
          square=3.0)
    return m


# ================================================================================ rope-wrapped strike posts
def strike_post(name, H, R, seed):
    m = MB(name)
    pts = [Vector((nz(Vector((i * 0.3, 0, 0)), seed) * 0.006, nz(Vector((i * 0.3, 4, 0)), seed) * 0.006,
                   H * i / 14)) for i in range(15)]
    rad = [R] * 14 + [R * 0.93]
    m.tube(pts, rad, 'wood_grey', segs=14, cap1='wood_end_dark', noise_amp=0.035, grain=0.12, seed=seed)
    # chamfered top
    m.lathe([(R * 0.93, H), (R * 0.75, H + 0.025), (0.0, H + 0.03)], 'wood_end_dark', segs=14)
    # rope bands over the top two thirds (bare wood below and a bare cap on top)
    zb, zt = H * 0.36, H - 0.10
    rr = 0.013
    nb = 4 if H > 1.65 else 3
    gap = 0.035
    band_h = (zt - zb - gap * (nb - 1)) / nb
    rng = random.Random(seed)
    Rw = R * 1.03 + rr
    for b in range(nb):
        z0 = zb + b * (band_h + gap) + rng.uniform(-0.01, 0.01)
        z1 = z0 + band_h
        turns = (z1 - z0) / (2 * rr * 0.95)
        nseg = int(turns * 14)
        a0 = rng.uniform(0, TAU)
        hel = [Vector((math.cos(a0 + TAU * turns * i / nseg) * Rw, math.sin(a0 + TAU * turns * i / nseg) * Rw,
                       z0 + (z1 - z0) * i / nseg)) for i in range(nseg + 1)]
        m.tube(hel, rr, 'rope', segs=5, cap0='rope', cap1='rope', smooth=True)
        # binding turn at the band top (slightly proud)
        loop = [Vector((math.cos(TAU * i / 18) * (Rw + 0.008), math.sin(TAU * i / 18) * (Rw + 0.008), z1 + 0.004))
                for i in range(18)]
        m.tube(loop, rr * 0.9, 'rope', segs=5, closed=True)
    return m


@asset('SM_StrikePost_Wrapped_A', notes='150 cm, 22 cm dia, 3 sisal bands (helical rope geometry).')
def sp_a():
    return strike_post('SM_StrikePost_Wrapped_A', 1.50, 0.11, 61)


@asset('SM_StrikePost_Wrapped_B', notes='170 cm, 25 cm dia, 4 sisal bands.')
def sp_b():
    return strike_post('SM_StrikePost_Wrapped_B', 1.70, 0.125, 62)


@asset('SM_StrikePost_Wrapped_C', notes='190 cm, 28 cm dia, 4 sisal bands.')
def sp_c():
    return strike_post('SM_StrikePost_Wrapped_C', 1.90, 0.14, 63)


# ================================================================================ plum-blossom stumps
def stump(name, H, R, seed):
    m = MB(name)
    rings = max(5, int(H / 0.08))
    lean = Vector((nz(Vector((1, 2, 3)), seed) * 0.02, nz(Vector((4, 2, 1)), seed) * 0.02, 0))
    pts = [Vector((0, 0, H * i / rings)) + lean * (i / rings) for i in range(rings + 1)]
    rad = [R * (1.04 if i == 0 else 1.0) for i in range(rings + 1)]
    rad[-1] *= 0.94
    trings = m.tube(pts, rad, 'wood_rough', segs=14, noise_amp=0.05, grain=0.18, seed=seed)
    # slightly tilted, darker top with a soft chamfer
    top = pts[-1]
    tilt = Vector((nz(Vector((7, 1, 0)), seed), nz(Vector((1, 7, 0)), seed), 0)) * 0.03
    prof_r = [rad[-1] * 0.96, rad[-1] * 0.85]
    ring1 = []
    for j in range(14):
        a = TAU * j / 14
        ring1.append(m.vert(top + Vector((math.cos(a) * prof_r[1], math.sin(a) * prof_r[1],
                                          0.015 + tilt.x * math.cos(a) * prof_r[1] + tilt.y * math.sin(a) * prof_r[1]))))
    # connect top tube ring to chamfer ring: rebuild using lathe-like faces from last tube ring verts
    last = trings[-1]
    for j in range(14):
        j1 = (j + 1) % 14
        m.face([last[j], last[j1], ring1[j1], ring1[j]], 'wood_end_dark', None, True)
    c = m.vert(top + Vector((0, 0, 0.018)))
    for j in range(14):
        j1 = (j + 1) % 14
        m.face([c, ring1[j], ring1[j1]], 'wood_end_dark', None, False)
    return m


for _i, (_h, _r) in enumerate(((0.50, 0.115), (0.70, 0.105), (0.90, 0.12), (1.10, 0.11))):
    _n = 'SM_Stump_%d' % (_i + 1)
    ASSETS[_n] = ((lambda n=_n, h=_h, r=_r, s=70 + _i: stump(n, h, r, s)), 'ground centre',
                  'Bark-less plum-blossom stump %d cm tall, ~%d cm dia, darker chamfered top.' % (_h * 100, _r * 200))


# ================================================================================ staff racks
def staffs(m, n, x0, x1, y_base, y_top, seed, hmin=1.62, hmax=1.92):
    rng = random.Random(seed)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1) + rng.uniform(-0.02, 0.02)
        H = rng.uniform(hmin, hmax)
        kind = i % 3
        p0 = Vector((x, y_base + rng.uniform(-0.02, 0.02), 0.0))
        p1 = Vector((x + rng.uniform(-0.05, 0.05), y_top, H))
        if kind == 2:   # bamboo with node rings
            nseg = 8
            pts = [p0.lerp(p1, i2 / nseg) for i2 in range(nseg + 1)]
            m.tube(pts, 0.018, 'bamboo', segs=8, cap0='bamboo', cap1='wood_end_dark', smooth=True)
            for i2 in range(1, nseg):
                p = p0.lerp(p1, i2 / nseg)
                d = (p1 - p0).normalized()
                m.tube([p - d * 0.006, p + d * 0.006], 0.021, 'bamboo', segs=8)
        else:
            m.log(p0, p1, 0.016, 0.013, mat='wood_brown' if kind == 0 else 'wood_staff_dark', segs=6,
                  seed=seed + i, bend=0.008, noise_amp=0.04, grain=0.0, cap='wood_end_dark')


@asset('SM_StaffRack', notes='A-frame weapon rack ~180 cm tall overall: two inverted-V end frames, low and high rails, '
       '8 leaning staffs / poles / bamboo canes.')
def staff_rack():
    m = MB('SM_StaffRack')
    for k, x in enumerate((-0.68, 0.68)):
        for j, y in enumerate((-0.28, 0.28)):
            m.log((x, y, 0.0), (x, y * 0.08, 1.05), 0.035, mat='wood_rough', segs=8, seed=80 + k * 2 + j,
                  bend=0.008, cap='wood_end_dark')
        m.log((x, -0.30, 0.18), (x, 0.30, 0.18), 0.025, mat='wood_rough', segs=6, seed=85 + k, bend=0.0)
    m.log((-0.74, -0.13, 0.30), (0.74, -0.13, 0.30), 0.03, mat='wood_rough', segs=8, seed=88, bend=0.006)
    m.log((-0.74, 0.0, 1.00), (0.74, 0.0, 1.00), 0.03, mat='wood_rough', segs=8, seed=89, bend=0.006)
    staffs(m, 8, -0.56, 0.56, -0.17, 0.04, 90)
    return m


@asset('SM_StaffRack_Ladder', notes='Ladder-rung variant: front ladder (2 rails + 6 rungs) leaning back on two rear '
       'legs, 8 poles standing through the rungs.')
def staff_rack_ladder():
    m = MB('SM_StaffRack_Ladder')
    for k, x in enumerate((-0.66, 0.66)):
        m.log((x, -0.20, 0.0), (x, 0.02, 1.78), 0.032, mat='wood_rough', segs=8, seed=100 + k, bend=0.01)
        m.log((x, 0.45, 0.0), (x, 0.04, 1.65), 0.028, mat='wood_rough', segs=8, seed=104 + k, bend=0.01)
    for i in range(6):
        z = 0.25 + i * 0.27
        y = -0.20 + 0.22 * z / 1.78
        m.log((-0.68, y, z), (0.68, y, z), 0.022, mat='wood_rough', segs=6, seed=110 + i, bend=0.004,
              noise_amp=0.05)
    staffs(m, 8, -0.52, 0.52, -0.27, -0.04, 120, hmin=1.70, hmax=1.98)
    return m


# ================================================================================ ring stones
for _i in range(6):
    def _stone(i=_i):
        name = 'SM_RingStone_%d' % (i + 1)
        m = MB(name)
        rng = random.Random(200 + i)
        rx = rng.uniform(0.11, 0.15)
        ry = rx * rng.uniform(0.72, 0.95)
        rz = rx * rng.uniform(0.62, 0.82)
        mat = ('stone_pale', 'stone', 'stone_grey')[i % 3]
        vs = m.blob((0, 0, rz * 0.25), (rx, ry, rz), mat, subdiv=3, noise_amp=0.22, noise_freq=1.1, seed=200 + i,
                    floor=-rz * 0.45, lumps=0.05, lump_freq=3.0)
        # flatten the crown a little and skew it (water-worn river stone, not a ball)
        sk = rng.uniform(-0.25, 0.25)
        for v in vs:
            if v.co.z > rz * 0.55:
                v.co.z = rz * 0.55 + (v.co.z - rz * 0.55) * 0.55
            v.co.z += v.co.x * sk * 0.3
        return m
    ASSETS['SM_RingStone_%d' % (_i + 1)] = (_stone, 'ground centre (ground line z=0; ~40% of the stone is below z=0)',
                                            'Rounded irregular river stone, half buried (flat base below z=0).')


# ================================================================================ pergola furniture + tools
@asset('SM_Bench_Plank', notes='Rustic plank bench 140 x 30 cm, seat top 45 cm, slab legs + stretcher.')
def bench():
    m = MB('SM_Bench_Plank')
    m.box((0, 0, 0.425), (1.40, 0.30, 0.05), 'wood_weathered', bevel=0.008, jitter=0.003, seed=1)
    for x in (-0.52, 0.52):
        m.box((x, 0, 0.20), (0.06, 0.28, 0.40), 'wood_weathered', bevel=0.008, jitter=0.004, seed=int(x * 10) + 5)
    m.box((0, 0, 0.14), (1.00, 0.05, 0.08), 'wood_weathered', bevel=0.006, jitter=0.002, seed=9)
    return m


@asset('SM_WorkTable', notes='Low work table 160 x 65 cm, 62 cm tall; gapped plank top, apron, rough legs.')
def work_table():
    m = MB('SM_WorkTable')
    H = 0.62
    for i in range(4):
        y = -0.24 + i * 0.16
        m.box((0, y, H - 0.02), (1.60, 0.15, 0.04), 'wood_weathered', bevel=0.006, jitter=0.003, seed=20 + i)
    for y in (-0.27, 0.27):
        m.box((0, y, H - 0.08), (1.40, 0.03, 0.08), 'wood_weathered', bevel=0.004, seed=30)
    for x in (-0.66, 0.66):
        for y in (-0.25, 0.25):
            m.box((x, y, (H - 0.04) / 2), (0.07, 0.07, H - 0.04), 'wood_weathered', bevel=0.008, jitter=0.004,
                  seed=int(x * 7 + y * 13) + 40)
        m.box((x, 0, 0.12), (0.04, 0.50, 0.05), 'wood_weathered', bevel=0.004, seed=50)
    return m


def staves(m, H, prof_r, n, mat, thick=0.022, gap=0.004, seed=0, z0=0.0, nz_=8):
    """Barrel-like staved wall. prof_r(t) gives outer radius at t in [0,1]."""
    rng = random.Random(seed)
    for k in range(n):
        a0 = TAU * k / n + gap / 0.3
        a1 = TAU * (k + 1) / n - gap / 0.3
        off = rng.uniform(-0.004, 0.004)
        hh = H + rng.uniform(-0.006, 0.006)
        grid_o, grid_i = [], []
        for zi in range(nz_ + 1):
            t = zi / nz_
            r = prof_r(t) + off
            z = z0 + hh * t
            ro, ri = [], []
            for ai in range(3):
                a = a0 + (a1 - a0) * ai / 2
                ro.append(m.vert((math.cos(a) * r, math.sin(a) * r, z)))
                ri.append(m.vert((math.cos(a) * (r - thick), math.sin(a) * (r - thick), z)))
            grid_o.append(ro)
            grid_i.append(ri)
        w = (a1 - a0) * prof_r(0.5)
        for zi in range(nz_):
            v0, v1 = hh * zi / nz_, hh * (zi + 1) / nz_
            for ai in range(2):
                u0, u1 = w * ai / 2, w * (ai + 1) / 2
                m.face([grid_o[zi][ai], grid_o[zi][ai + 1], grid_o[zi + 1][ai + 1], grid_o[zi + 1][ai]], mat,
                       [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], True)
                m.face([grid_i[zi][ai + 1], grid_i[zi][ai], grid_i[zi + 1][ai], grid_i[zi + 1][ai + 1]], mat,
                       [(u1, v0), (u0, v0), (u0, v1), (u1, v1)], True)
            m.face([grid_i[zi][0], grid_o[zi][0], grid_o[zi + 1][0], grid_i[zi + 1][0]], mat, None, False)
            m.face([grid_o[zi][2], grid_i[zi][2], grid_i[zi + 1][2], grid_o[zi + 1][2]], mat, None, False)
        for zi, flip in ((0, True), (nz_, False)):
            for ai in range(2):
                q = [grid_o[zi][ai], grid_o[zi][ai + 1], grid_i[zi][ai + 1], grid_i[zi][ai]]
                m.face(q[::-1] if flip else q, 'wood_end_dark', None, False)


def barrel_body(m, H, rmid, rend, n=16, seed=0, hoops=(0.08, 0.30, 0.70, 0.92), head=True):
    prof = lambda t: rend + (rmid - rend) * math.sin(math.pi * t)
    staves(m, H, prof, n, 'wood_brown', seed=seed)
    for t in hoops:
        m.hoop(H * t, prof(t) - 0.001, 0.035, 0.005, 'metal', segs=32)
    if head:
        # recessed top head of planks
        r = rend - 0.02
        for i in range(5):
            y = -r + (i + 0.5) * 2 * r / 5
            half = math.sqrt(max(r * r - y * y, 0.0004))
            m.box((0, y, H - 0.035), (2 * half, 2 * r / 5 - 0.004, 0.02), 'wood_end_dark', bevel=0.002)
        m.lathe([(rend - 0.02, 0.03), (0.0, 0.03)], 'wood_end_dark', segs=16)


@asset('SM_Barrel', notes='Wooden barrel 85 cm tall, 60 cm bulge dia: 16 gapped staves, 4 steel hoops, plank head.')
def barrel():
    m = MB('SM_Barrel')
    barrel_body(m, 0.85, 0.30, 0.255, seed=5)
    return m


@asset('SM_BarrelTable', notes='Small barrel table: 62 cm barrel + 56 cm round plank top (porch).')
def barrel_table():
    m = MB('SM_BarrelTable')
    barrel_body(m, 0.62, 0.22, 0.19, n=14, seed=6, hoops=(0.1, 0.9), head=False)
    r = 0.28
    for i in range(4):
        y = -r + (i + 0.5) * 2 * r / 4
        half = math.sqrt(max(r * r - y * y, 0.004))
        m.box((0, y, 0.64), (2 * half, 2 * r / 4 - 0.006, 0.035), 'wood_brown', bevel=0.004, jitter=0.002,
              seed=60 + i)
    m.box((0, 0, 0.61), (0.40, 0.05, 0.025), 'wood_brown', bevel=0.003)
    return m


@asset('SM_WoodTub', notes='Wide low staved wash tub 60 cm dia, 34 cm tall, 2 hoops, two stave handles.')
def wood_tub():
    m = MB('SM_WoodTub')
    H = 0.30
    prof = lambda t: 0.27 + 0.03 * t
    staves(m, H, prof, 18, 'wood_brown', seed=7, nz_=3)
    for t in (0.18, 0.82):
        m.hoop(H * t, prof(t) - 0.001, 0.03, 0.005, 'metal', segs=32)
    m.lathe([(0.255, 0.03), (0.0, 0.03)], 'wood_end_dark', segs=20)
    for sx in (-1, 1):
        m.box((sx * 0.30, 0, 0.32), (0.025, 0.12, 0.08), 'wood_brown', bevel=0.004)
        m.box((sx * 0.30, 0, 0.345), (0.03, 0.05, 0.025), 'wood_end_dark', bevel=0.0)
    return m


@asset('SM_Bucket_Blue', notes='Blue plastic bucket 30 cm top dia, 30 cm tall, rim + grip ribs, steel bail handle.')
def bucket():
    m = MB('SM_Bucket_Blue')
    prof = [(0.0, 0.0), (0.118, 0.0), (0.122, 0.008), (0.128, 0.10), (0.134, 0.20), (0.14, 0.27), (0.142, 0.272),
            (0.152, 0.28), (0.152, 0.30), (0.140, 0.30), (0.136, 0.27), (0.124, 0.10), (0.114, 0.018), (0.0, 0.018)]
    m.lathe(prof, 'plastic_blue', segs=28, smooth=True)
    for z in (0.24, 0.255):
        m.hoop(z, 0.139, 0.006, 0.003, 'plastic_blue', segs=28)
    # bail handle
    pts = [Vector((math.cos(math.pi * i / 16) * 0.155, 0, 0.27 + math.sin(math.pi * i / 16) * 0.16))
           for i in range(17)]
    m.tube(pts, 0.0035, 'metal', segs=6, cap0='metal', cap1='metal')
    m.tube([(-0.05, 0, 0.428), (0.05, 0, 0.428)], 0.011, 'plastic_blue', segs=8, cap0='plastic_blue',
           cap1='plastic_blue')
    return m


def handle(m, H, seed):
    m.log((0, 0, 0.0), (0, 0, H), 0.016, 0.015, mat='wood_brown', segs=8, seed=seed, bend=0.004,
          noise_amp=0.02, grain=0.0, cap='wood_end_dark')


@asset('SM_Hoe', notes='Garden hoe stood upright, blade down at ground: 150 cm ash handle, steel blade 16 cm.')
def hoe():
    m = MB('SM_Hoe')
    handle(m, 1.50, 301)
    m.tube([(0, 0, 0.0), (0, 0, 0.06), (0, -0.05, 0.10)], 0.012, 'metal', segs=6, cap1='metal')
    m.box((0, -0.06, 0.055), (0.16, 0.004, 0.10), 'metal', rot=(math.radians(-18), 0, 0), bevel=0.0015)
    m.lathe([(0.02, 0.06), (0.019, 0.12), (0.0165, 0.13)], 'metal', segs=8)
    return m


@asset('SM_Rake', notes='Bow/garden rake stood upright, head down: 160 cm handle, 36 cm steel head, 12 tines.')
def rake():
    m = MB('SM_Rake')
    handle(m, 1.60, 302)
    m.box((0, 0, 0.09), (0.36, 0.025, 0.02), 'metal', bevel=0.003)
    for i in range(12):
        x = -0.165 + i * 0.03
        m.tube([(x, 0, 0.09), (x, -0.01, 0.03), (x, -0.03, 0.0)], 0.0035, 'metal', segs=4, cap1='metal')
    for sx in (-1, 1):
        m.tube([(sx * 0.15, 0, 0.10), (sx * 0.05, 0, 0.17), (0, 0, 0.21)], 0.004, 'metal', segs=5)
    m.lathe([(0.019, 0.08), (0.019, 0.15), (0.016, 0.16)], 'metal', segs=8)
    return m


@asset('SM_Crate', notes='Slatted wooden crate 50 x 35 x 32 cm, corner posts, 3 side slats with gaps.')
def crate():
    m = MB('SM_Crate')
    W, D, H = 0.50, 0.35, 0.32
    mat = 'wood_weathered'
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((sx * (W / 2 - 0.02), sy * (D / 2 - 0.02), H / 2), (0.035, 0.035, H), mat, bevel=0.003,
                  jitter=0.002, seed=sx * 3 + sy + 10)
    for i in range(3):
        z = 0.05 + i * 0.105
        for sy in (-1, 1):
            m.box((0, sy * (D / 2 - 0.006), z), (W, 0.012, 0.085), mat, bevel=0.002, jitter=0.002, seed=20 + i)
        for sx in (-1, 1):
            m.box((sx * (W / 2 - 0.006), 0, z), (0.012, D - 0.024, 0.085), mat, bevel=0.002, jitter=0.002,
                  seed=30 + i)
    for i in range(4):
        m.box((-W / 2 + 0.07 + i * 0.12, 0, 0.012), (0.09, D - 0.03, 0.012), mat, bevel=0.002)
    return m


@asset('SM_RockingChair', notes='Porch rocking chair: 112 cm tall, seat 44 cm, 7 spindle back, arms, curved rockers. '
       'Faces -Y.')
def rocking_chair():
    m = MB('SM_RockingChair')
    mat = 'wood_brown'
    # rockers
    for sx in (-0.25, 0.25):
        pts = []
        for i in range(13):
            t = i / 12
            y = -0.42 + 0.92 * t
            z = 0.035 + 0.9 * (y - 0.03) ** 2 * 0.55
            pts.append(Vector((sx, y, z)))
        m.tube(pts, 0.022, mat, segs=6, square=5, aspect=1.5, cap0=mat, cap1=mat, smooth=False)
    seat_z = 0.44
    # legs
    for sx in (-0.23, 0.23):
        m.log((sx, -0.20, 0.08), (sx, -0.21, 0.66), 0.02, mat=mat, segs=8, seed=1, bend=0, noise_amp=0.0, grain=0,
              cap=mat)
        m.log((sx, 0.20, 0.10), (sx, 0.30, 1.12), 0.022, mat=mat, segs=8, seed=2, bend=0, noise_amp=0.0, grain=0,
              cap=mat)
        # arm
        m.box((sx * 1.05, -0.02, 0.67), (0.07, 0.50, 0.025), mat, bevel=0.004)
        # side stretcher
        m.box((sx, 0.0, 0.22), (0.02, 0.40, 0.025), mat, bevel=0.003)
    # seat slats
    for i in range(5):
        y = -0.20 + i * 0.09
        m.box((0, y, seat_z - 0.01 * i * 0.3), (0.50, 0.075, 0.02), mat, bevel=0.003, jitter=0.0015, seed=40 + i)
    # back: top rail + spindles
    m.box((0, 0.295, 1.08), (0.50, 0.035, 0.08), mat, rot=(math.radians(-12), 0, 0), bevel=0.005)
    m.box((0, 0.22, 0.52), (0.46, 0.03, 0.05), mat, bevel=0.004)
    for i in range(7):
        x = -0.18 + i * 0.06
        m.tube([(x, 0.225, 0.52), (x, 0.29, 1.05)], 0.011, mat, segs=6)
    return m


# ================================================================================ plants
def scatter_leaves(m, rng, center, radii, n, L, W, mat, zmin=None, up_bias=0.3, droop=0.15):
    c = Vector(center)
    for _ in range(n):
        while True:
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) + up_bias))
            if d.length > 1e-3:
                break
        d.normalize()
        p = c + Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2])) * rng.uniform(0.82, 1.05)
        if zmin is not None and p.z < zmin:
            p.z = zmin + rng.uniform(0, 0.03)
        nrm = (d + Vector((0, 0, 0.6))).normalized()
        t = perp(nrm)
        t = t * math.cos(rng.uniform(0, TAU)) + nrm.cross(t) * math.sin(rng.uniform(0, TAU))
        t = (t + d * 0.6).normalized()
        s = rng.uniform(0.75, 1.2)
        m.leaf(p - t * L * 0.3 * s, nrm, t, L * s, W * s, mat, cup=0.25, droop=droop)


@asset('SM_Hydrangea', notes='Hydrangea shrub ~85 cm tall, 100 cm wide: dark leaf mass + 16 white lumpy flower balls. '
       'Leaf/flower materials should be two-sided in UE.')
def hydrangea():
    m = MB('SM_Hydrangea')
    rng = random.Random(400)
    m.blob((0, 0, 0.33), (0.44, 0.40, 0.33), 'leaf_dark', subdiv=3, noise_amp=0.12, noise_freq=2.2, seed=400,
           floor=0.0)
    scatter_leaves(m, rng, (0, 0, 0.35), (0.50, 0.46, 0.38), 900, 0.11, 0.07, 'leaf', zmin=0.02)
    for i in range(16):
        a = rng.uniform(0, TAU)
        el = rng.uniform(0.25, 1.2)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        p = Vector((0, 0, 0.35)) + Vector((d.x * 0.46, d.y * 0.42, d.z * 0.36))
        r = rng.uniform(0.08, 0.115)
        m.blob(p, (r, r, r * 0.9), 'flower_white', subdiv=3, noise_amp=0.08, seed=410 + i, lumps=0.28, lump_freq=11)
    return m


@asset('SM_Lavender', notes='Lavender clump ~65 cm tall, 70 cm wide: silver-green base + 70 stems with purple spikes.')
def lavender():
    m = MB('SM_Lavender')
    rng = random.Random(500)
    m.blob((0, 0, 0.10), (0.26, 0.26, 0.12), 'leaf_silver', subdiv=2, noise_amp=0.15, seed=500, floor=0.0)
    scatter_leaves(m, rng, (0, 0, 0.12), (0.30, 0.30, 0.15), 260, 0.09, 0.012, 'leaf_silver', zmin=0.01,
                   up_bias=0.8, droop=0.0)
    for i in range(70):
        a = rng.uniform(0, TAU)
        rr = math.sqrt(rng.uniform(0, 1)) * 0.12
        base = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.05))
        out = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.12, 0.30)
        H = rng.uniform(0.45, 0.62)
        tip = base + out + Vector((0, 0, H))
        mid = base.lerp(tip, 0.5) - out * 0.15
        m.tube([base, mid, tip], 0.0028, 'stem', segs=3, smooth=True)
        d = (tip - mid).normalized()
        L = rng.uniform(0.07, 0.11)
        sp = [tip + d * L * k / 5 for k in range(6)]
        m.tube(sp, [0.004, 0.009, 0.010, 0.009, 0.007, 0.003], 'flower_purple', segs=5, noise_amp=0.2,
               noise_freq=14, seed=520 + i, cap1='flower_purple')
    return m


@asset('SM_BlackEyedSusan', notes='Black-eyed susan clump ~60 cm tall, 70 cm wide: leaf mound + 28 yellow daisies '
       'with dark centres.')
def black_eyed_susan():
    m = MB('SM_BlackEyedSusan')
    rng = random.Random(600)
    m.blob((0, 0, 0.16), (0.28, 0.28, 0.16), 'leaf_dark', subdiv=2, noise_amp=0.15, seed=600, floor=0.0)
    scatter_leaves(m, rng, (0, 0, 0.18), (0.33, 0.33, 0.22), 420, 0.12, 0.04, 'leaf', zmin=0.01, up_bias=0.5)
    for i in range(28):
        a = rng.uniform(0, TAU)
        rr = math.sqrt(rng.uniform(0, 1)) * 0.28
        base = Vector((math.cos(a) * rr * 0.4, math.sin(a) * rr * 0.4, 0.1))
        top = Vector((math.cos(a) * rr, math.sin(a) * rr, rng.uniform(0.42, 0.60)))
        m.tube([base, base.lerp(top, 0.5) + Vector((0, 0, 0.02)), top], 0.003, 'stem', segs=3)
        nrm = (Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.1, 0.5) + Vector((0, 0, 1))).normalized()
        t0 = perp(nrm)
        b0 = nrm.cross(t0)
        for k in range(12):
            ang = TAU * k / 12 + rng.uniform(-0.1, 0.1)
            t = (t0 * math.cos(ang) + b0 * math.sin(ang))
            m.leaf(top + t * 0.008, nrm, t, 0.042, 0.013, 'flower_yellow', cup=0.1, droop=0.25)
        m.blob(top + nrm * 0.008, (0.011, 0.011, 0.011), 'flower_center', subdiv=1, noise_amp=0.1, seed=i)
    return m


@asset('SM_Shrub_Low', notes='Low rounded dark-green shrub ~55 cm tall, 90 cm wide, dense small leaves over a lumpy '
       'core (no leaf cards).')
def shrub_low():
    m = MB('SM_Shrub_Low')
    rng = random.Random(700)
    lobes = [((0, 0, 0.26), (0.36, 0.32, 0.27)), ((0.20, 0.08, 0.20), (0.24, 0.22, 0.20)),
             ((-0.22, -0.05, 0.18), (0.22, 0.22, 0.18))]
    for k, (c, r) in enumerate(lobes):
        m.blob(c, r, 'leaf_dark', subdiv=2, noise_amp=0.14, seed=700 + k, floor=0.0)
    for k, (c, r) in enumerate(lobes):
        scatter_leaves(m, rng, c, tuple(x * 1.1 for x in r), 700 if k == 0 else 380, 0.06, 0.035,
                       'leaf' if k != 1 else 'leaf_dark', zmin=0.02)
    return m


@asset('SM_FlowerPot', notes='Terracotta pot 32 cm dia, 28 cm tall with soil and a leafy plant + pink blooms; '
       'total ~60 cm tall.')
def flower_pot():
    m = MB('SM_FlowerPot')
    prof = [(0.0, 0.0), (0.11, 0.0), (0.135, 0.22), (0.162, 0.225), (0.162, 0.28), (0.145, 0.28), (0.14, 0.255),
            (0.0, 0.255)]
    m.lathe(prof, 'terracotta', segs=24, mats=['terracotta'] * 6 + ['soil'], smooth=False)
    rng = random.Random(800)
    m.blob((0, 0, 0.36), (0.16, 0.16, 0.12), 'leaf_dark', subdiv=2, noise_amp=0.15, seed=800, floor=0.25)
    scatter_leaves(m, rng, (0, 0, 0.38), (0.21, 0.21, 0.17), 260, 0.08, 0.06, 'leaf', zmin=0.27)
    for i in range(7):
        a = rng.uniform(0, TAU)
        p = Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, rng.uniform(0.48, 0.56)))
        m.blob(p, (0.04, 0.04, 0.035), 'flower_pink', subdiv=1, noise_amp=0.1, seed=810 + i, lumps=0.25)
    return m


@asset('SM_HangingBasket', pivot='top centre (hook, z=0); basket hangs to ~-75 cm',
       notes='Hanging flower basket: hook + 3 chains (45 cm), 36 cm wicker bowl, trailing greenery + pink/white '
       'blooms. Place pivot at porch beam underside.')
def hanging_basket():
    m = MB('SM_HangingBasket')
    rng = random.Random(900)
    rim = -0.47
    hook = [Vector((0, math.sin(TAU * i / 10) * 0.02, -0.02 + math.cos(TAU * i / 10) * 0.02)) for i in range(10)]
    m.tube(hook, 0.003, 'metal', segs=5, closed=True)
    for k in range(3):
        a = TAU * k / 3
        m.tube([(0, 0, -0.04), (math.cos(a) * 0.17, math.sin(a) * 0.17, rim)], 0.0025, 'metal', segs=4)
    prof = [(0.0, rim - 0.17), (0.08, rim - 0.16), (0.14, rim - 0.11), (0.175, rim - 0.04), (0.18, rim),
            (0.17, rim), (0.165, rim - 0.04)]
    m.lathe(prof, 'wicker', segs=20, noise_amp=0.02, seed=901)
    m.hoop(rim - 0.01, 0.18, 0.02, 0.006, 'wicker', segs=20)
    m.blob((0, 0, rim + 0.02), (0.20, 0.20, 0.10), 'leaf_dark', subdiv=2, noise_amp=0.15, seed=902)
    scatter_leaves(m, rng, (0, 0, rim + 0.03), (0.23, 0.23, 0.12), 260, 0.06, 0.04, 'leaf')
    # trailing strands
    for k in range(9):
        a = TAU * k / 9 + rng.uniform(-0.2, 0.2)
        L = rng.uniform(0.15, 0.30)
        for j in range(8):
            t = j / 7
            p = Vector((math.cos(a) * (0.19 + 0.04 * t), math.sin(a) * (0.19 + 0.04 * t), rim - L * t))
            m.leaf(p, Vector((math.cos(a), math.sin(a), 0.2)), Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), -1)),
                   0.05, 0.035, 'leaf')
    for i in range(12):
        a = rng.uniform(0, TAU)
        p = Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, rim + rng.uniform(-0.04, 0.08)))
        m.blob(p, (0.032, 0.032, 0.028), 'flower_pink' if i % 3 else 'flower_white', subdiv=1, noise_amp=0.1,
               seed=910 + i, lumps=0.25)
    return m


# ================================================================================ main
PREVIEW_LIFT = {'SM_HeavyBag': BAG_PIVOT_Z, 'SM_BagRope': BEAM_AXIS_Z, 'SM_HangingBasket': 1.9}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = 'assets_src/yard/props'
    only = None
    preview = '--no-preview' not in argv
    lineup = '--no-lineup' not in argv
    for i, a in enumerate(argv):
        if a == '--out':
            out = argv[i + 1]
        if a == '--only':
            only = set(argv[i + 1].split(','))
    out = os.path.abspath(out)
    os.makedirs(os.path.join(out, 'previews'), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    cam, ref = setup_preview_scene() if preview else (None, None)

    man_path = os.path.join(out, 'manifest.json')
    manifest = {}
    if os.path.exists(man_path):
        manifest = json.load(open(man_path))
    built = []
    for name, (fn, pivot, notes) in ASSETS.items():
        if only and name not in only:
            continue
        mb = fn()
        ob = mb.to_object()
        ob.name = name
        bpy.context.view_layer.update()
        fbx = os.path.join(out, name + '.fbx')
        export_fbx(ob, fbx)
        mn, mx = world_bbox(ob)
        manifest[name] = {
            'fbx': name + '.fbx',
            'pivot': pivot,
            'bbox_cm': {'min': [round(v * 100, 1) for v in mn], 'max': [round(v * 100, 1) for v in mx],
                        'size': [round((b - a) * 100, 1) for a, b in zip(mn, mx)]},
            'tris': tri_count(ob),
            'material_slots': list(mb.mats),
            'source': 'procedural (scripts/blender/props/build_props.py, seeded) - own work, CC0',
            'notes': notes,
        }
        print('[props] %-26s tris=%6d size_cm=%s slots=%s' % (name, tri_count(ob), manifest[name]['bbox_cm']['size'],
                                                              mb.mats))
        built.append(ob)
        if preview:
            for o in built:
                o.hide_render = o is not ob
            lift = PREVIEW_LIFT.get(name, 0.0)
            ob.location.z = lift
            bpy.context.view_layer.update()
            mn, mx = world_bbox(ob)
            ref.hide_render = False
            ref.location = (mx.x + 0.45, (mn.y + mx.y) / 2, 0)
            bpy.context.view_layer.update()
            rmn, rmx = world_bbox(ref)
            amn = Vector((min(mn.x, rmn.x), min(mn.y, rmn.y), min(mn.z, 0)))
            amx = Vector((max(mx.x, rmx.x), max(mx.y, rmx.y), max(mx.z, rmx.z)))
            frame_camera(cam, amn, amx)
            render_to(os.path.join(out, 'previews', name + '.png'))
            manifest[name]['preview'] = 'previews/' + name + '.png'
            if max(mx - mn) < 0.8:   # small prop: extra close-up without the reference box
                ref.hide_render = True
                frame_camera(cam, Vector((mn.x, mn.y, min(mn.z, 0))), mx, margin=1.25)
                render_to(os.path.join(out, 'previews', name + '_detail.png'))
                manifest[name]['preview_detail'] = 'previews/' + name + '_detail.png'
                ref.hide_render = False
            ob.location.z = 0.0
    json.dump(dict(sorted(manifest.items())), open(man_path, 'w'), indent=1)

    if preview and lineup and not only:
        # lineup: two rows, sorted big -> small-ish by category order
        for o in built:
            o.hide_render = False
            o.location.z = 0.0
        ref.hide_render = False
        x = 0.0
        row_y = [3.4, 1.5, 0.0]
        rows = [[], [], []]
        for o in built:
            n = o.name
            if n in ('SM_HeavyBag', 'SM_BagRope'):
                continue
            if any(k in n for k in ('BagStand', 'HeavyBag', 'BagRope', 'WingChun', 'StrikePost', 'Stump', 'StaffRack')):
                rows[0].append(o)
            elif any(k in n for k in ('RingStone', 'Hydrangea', 'Lavender', 'Susan', 'Shrub', 'FlowerPot', 'Hanging')):
                rows[2].append(o)
            else:
                rows[1].append(o)
        gmn = Vector((1e9, 1e9, 0))
        gmx = Vector((-1e9, -1e9, -1e9))
        for ri, row in enumerate(rows):
            x = 0.0
            for o in row:
                mn, mx = world_bbox(o)
                w = mx.x - mn.x
                dz = 0.0
                if o.name == 'SM_HeavyBag':
                    dz = BAG_PIVOT_Z
                if o.name == 'SM_BagRope':
                    dz = BEAM_AXIS_Z
                if o.name == 'SM_HangingBasket':
                    dz = 1.9
                o.location = (x - mn.x, row_y[ri], dz)
                x += w + 0.25
            bpy.context.view_layer.update()
        # bag + rope hang in the stand
        st = bpy.data.objects.get('SM_BagStand')
        if st:
            for nm, dz in (('SM_HeavyBag', BAG_PIVOT_Z), ('SM_BagRope', BEAM_AXIS_Z)):
                o = bpy.data.objects.get(nm)
                if o:
                    o.location = (st.location.x, st.location.y, dz)
        bpy.context.view_layer.update()
        for o in built + [ref]:
            mn, mx = world_bbox(o)
            gmn = Vector((min(gmn.x, mn.x), min(gmn.y, mn.y), 0))
            gmx = Vector((max(gmx.x, mx.x), max(gmx.y, mx.y), max(gmx.z, mx.z)))
        ref.location = (gmn.x - 0.6, 0, 0)
        bpy.context.view_layer.update()
        gmn.x -= 0.9
        frame_camera(cam, gmn, gmx, res=(2000, 1000), elev=24.0, azim=-18.0, margin=1.04)
        render_to(os.path.join(out, 'previews', '_lineup.png'))
    print('[props] done: %d assets -> %s' % (len(built), out))


main()
