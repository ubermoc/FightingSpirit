"""Hero cabin (brief s1): board-and-batten walls, one continuous gable roof over cabin + porch,
right-facing gable, rear wing with one-post stoop, fieldstone chimney outside the right gable,
six-pane windows, plank doors, porch floor / posts / baluster rail / steps.

Outputs (all share ONE pivot so they assemble with identical transforms):
  SM_Cabin            everything except the front door leaf and the porch rail
  SM_Cabin_Door       front door leaf only (scene name Cabin_Door, 205 cm)
  SM_Cabin_PorchRail  porch rail + balusters (scene name Porch_Rail, 95 cm above porch floor)

Pivot: ground level (z=0) at the centre of the main enclosed footprint. Porch / front faces -Y.
Run: blender.exe -b --factory-startup --python scripts/blender/arch/cabin.py -- --out assets_src/yard/arch
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

# ---------------------------------------------------------------- dimensions (m)
HX = 4.0             # main walls x -4..4
HY = 3.0             # main walls y -3..3
PORCH_Y = -5.0       # porch front edge
FLOOR = 0.45         # floor / porch deck top
PITCH = math.radians(29.0)  # R55 (owner item 6 / top-10 #1): 36 deg rendered the ridge + chimney
                            # ~50-75 px too high against the photo; 29 deg lands them on the picks.
T = math.tan(PITCH)
EAVE = 0.40          # eave overhang
RAKE = 0.40          # gable overhang
ROOF_TH = 0.12       # sheathing + rafter thickness (perpendicular)
TH_V = ROOF_TH / math.cos(PITCH)
Y_FE = PORCH_Y - EAVE        # front eave line -5.4
Y_RE = HY + EAVE             # rear eave 3.4
BEAM_Y = -4.90
ZR = 2.60 + abs(BEAM_Y - 0.075) * T  # roof underside at ridge (porch beam top = 2.60)

def zb(y):
    return ZR - abs(y) * T

# rear wing (behind + right of the chimney), ridge along X, same pitch, lower
WX0, WX1 = HX, 7.0
WY0, WY1 = 0.90, 3.90
WRY = (WY0 + WY1) / 2
WZR = 3.00 + (WRY - WY0) * T

def zwb(y):
    return WZR - abs(y - WRY) * T

# chimney (outside right gable wall, centred on it)
CH_BASE = (HX, HX + 0.90, -0.70, 0.70)
CH_SHAFT = (HX + 0.05, HX + 0.75, -0.50, 0.50)
CH_SHOULDER = 3.55
CH_TOP = ZR + TH_V + 1.20   # R55: ~1.2 m above the ridge (was 1.5; refchimney read ~75 px too tall)


# ---------------------------------------------------------------- walls
def wall(mb, origin, udir, ndir, length, top_fn, openings, seed_skip=None, corner=(True, True)):
    """Board-and-batten wall. Local coords: u along udir (0..length), v up from z=0,
    w along ndir (outward). Backing (dark) w -0.12..0, boards w 0..0.022, battens to 0.04.
    openings: list of (u0, u1, v0, v1)."""
    rng = mb.rng
    o = Vector(origin); U = Vector(udir); N = Vector(ndir); Z = Vector((0, 0, 1))

    def P(u, v, w):
        return o + U * u + Z * v + N * w

    def solid_segments(a, b, top_a, top_b):
        lo_top = min(top_a, top_b)
        segs = [(0.0, None)]
        cuts = sorted([op for op in openings if op[0] < b - 1e-4 and op[1] > a + 1e-4], key=lambda op: op[2])
        out = []
        v = 0.0
        for op in cuts:
            if op[2] > v + 1e-3:
                out.append((v, op[2]))
            v = max(v, op[3])
        out.append((v, None))  # to top
        return out

    def vbox(a, b, w0, w1, mat, tint=None):
        ta, tb = top_fn(a), top_fn(b)
        for (v0, v1) in solid_segments(a, b, ta, tb):
            if v1 is None:
                t0, t1 = ta, tb
            else:
                t0 = t1 = v1
            if min(t0, t1) - v0 < 0.01:
                continue
            pts = [P(a, v0, w0), P(b, v0, w0), P(b, v0, w1), P(a, v0, w1),
                   P(a, t0, w0), P(b, t1, w0), P(b, t1, w1), P(a, t0, w1)]
            frame = (o, Z, U, N)  # grain vertical
            mb.hexa(pts, mat, frame=frame, tint=tint)

    # backing split at opening edges and at the top peak (sample points)
    edges = {0.0, length}
    for op in openings:
        edges.add(max(0.0, min(length, op[0]))); edges.add(max(0.0, min(length, op[1])))
    for k in range(1, 12):
        edges.add(length * k / 12)
    peak = getattr(top_fn, 'peak', None)
    if peak is not None:
        edges.add(peak)
    edges = sorted(edges)
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a > 1e-4:
            vbox(a, b, -0.12, 0.0, 'wall_backing', tint=(1, 1, 1))
    # boards
    u = 0.0
    seams = []
    while u < length - 1e-4:
        w = 0.20 + rng.random() * 0.10
        if peak is not None and u < peak < u + w + 0.08:
            w = peak - u if peak - u > 0.08 else w
        if length - (u + w) < 0.10:
            w = length - u
        b = min(length, u + w)
        g = 0.006
        shade = 0.82 + rng.random() * 0.26
        vbox(u + (g if u > 0 else 0), b - (g if b < length else 0), 0.0, 0.022, 'wood_siding', tint=(shade, shade, shade * 0.98))
        if b < length:
            seams.append(b)
        u = b
    # battens over seams
    for s in seams:
        shade = 0.85 + rng.random() * 0.2
        bw = 0.05 + rng.random() * 0.012
        vbox(s - bw / 2, s + bw / 2, 0.022, 0.040, 'wood_siding', tint=(shade,) * 3)
    # corner boards
    for end, on in ((0.0, corner[0]), (length, corner[1])):
        if not on:
            continue
        a, b = (end - 0.02, end + 0.11) if end == 0 else (end - 0.11, end + 0.02)
        ta = top_fn(max(0, min(length, a))); tb = top_fn(max(0, min(length, b)))
        top = min(ta, tb)
        pts = [P(a, 0, 0.0), P(b, 0, 0.0), P(b, 0, 0.045), P(a, 0, 0.045),
               P(a, top, 0.0), P(b, top, 0.0), P(b, top, 0.045), P(a, top, 0.045)]
        mb.hexa(pts, 'wood_siding', frame=(o, Z, U, N), tint=(0.8, 0.8, 0.8))
    return P


def window(mb, P, u0, u1, v0, v1, cols=2, rows=3):
    """Six-pane window in opening (u0..u1, v0..v1) of a wall frame function P(u,v,w)."""
    tw = 0.10
    # outer pale trim (over battens)
    def slab(a, b, c, d, w0, w1, mat, grain='v'):
        pts = [P(a, c, w0), P(b, c, w0), P(b, c, w1), P(a, c, w1),
               P(a, d, w0), P(b, d, w0), P(b, d, w1), P(a, d, w1)]
        o = P(0, 0, 0)
        U = (P(1, 0, 0) - o); N = (P(0, 0, 1) - o); Z = Vector((0, 0, 1))
        frame = (o, Z, U, N) if grain == 'v' else (o, U, Z, N)
        mb.hexa(pts, mat, frame=frame)
    slab(u0 - tw, u0, v0, v1 + tw, 0.035, 0.06, 'window_trim')
    slab(u1, u1 + tw, v0, v1 + tw, 0.035, 0.06, 'window_trim')
    slab(u0 - tw, u1 + tw, v1, v1 + tw + 0.02, 0.035, 0.065, 'window_trim', 'h')       # head
    slab(u0 - tw - 0.03, u1 + tw + 0.03, v0 - 0.06, v0, 0.0, 0.09, 'window_trim', 'h')  # sill
    # jamb liners (reveal)
    slab(u0, u0 + 0.02, v0, v1, -0.12, 0.035, 'window_frame')
    slab(u1 - 0.02, u1, v0, v1, -0.12, 0.035, 'window_frame')
    slab(u0, u1, v1 - 0.02, v1, -0.12, 0.035, 'window_frame', 'h')
    slab(u0, u1, v0, v0 + 0.02, -0.12, 0.035, 'window_frame', 'h')
    # sash frame
    sf = 0.055
    a0, a1, b0, b1 = u0 + 0.02, u1 - 0.02, v0 + 0.02, v1 - 0.02
    slab(a0, a0 + sf, b0, b1, -0.05, -0.005, 'window_frame')
    slab(a1 - sf, a1, b0, b1, -0.05, -0.005, 'window_frame')
    slab(a0, a1, b1 - sf, b1, -0.05, -0.005, 'window_frame', 'h')
    slab(a0, a1, b0, b0 + sf + 0.02, -0.05, -0.005, 'window_frame', 'h')
    mr = (a0 + a1) / 2
    slab(mr - 0.03, mr + 0.03, b0, b1, -0.05, -0.005, 'window_frame')  # meeting stile (2 cols)
    m = 0.022
    for r in range(1, rows):
        vv = b0 + sf + (b1 - sf - b0 - sf) * r / rows
        slab(a0, a1, vv - m / 2, vv + m / 2, -0.045, -0.012, 'window_frame', 'h')
    # glass
    slab(a0 + 0.01, a1 - 0.01, b0 + 0.01, b1 - 0.01, -0.034, -0.028, 'window_glass', 'h')


def plank_door(mb, P, u0, u1, v0, v1, boards=5, trim=True, leaf_mb=None):
    """Plank door: vertical boards with gaps, two ledges + Z brace, iron handle. Leaf into leaf_mb."""
    L = leaf_mb or mb
    o = P(0, 0, 0)
    U = (P(1, 0, 0) - o); N = (P(0, 0, 1) - o); Z = Vector((0, 0, 1))

    def slab(m, a, b, c, d, w0, w1, mat, grain='v'):
        pts = [P(a, c, w0), P(b, c, w0), P(b, c, w1), P(a, c, w1),
               P(a, d, w0), P(b, d, w0), P(b, d, w1), P(a, d, w1)]
        frame = (o, Z, U, N) if grain == 'v' else (o, U, Z, N)
        m.hexa(pts, mat, frame=frame)
    if trim:
        tw = 0.09
        slab(mb, u0 - tw, u0, v0, v1 + tw, 0.03, 0.058, 'wood_trim')
        slab(mb, u1, u1 + tw, v0, v1 + tw, 0.03, 0.058, 'wood_trim')
        slab(mb, u0 - tw - 0.02, u1 + tw + 0.02, v1, v1 + tw + 0.02, 0.03, 0.062, 'wood_trim', 'h')
        slab(mb, u0, u0 + 0.025, v0, v1, -0.12, 0.03, 'wood_trim')
        slab(mb, u1 - 0.025, u1, v0, v1, -0.12, 0.03, 'wood_trim')
        slab(mb, u0, u1, v1 - 0.025, v1, -0.12, 0.03, 'wood_trim', 'h')
    a0, a1 = u0 + 0.025, u1 - 0.025
    bw = (a1 - a0) / boards
    rng = L.rng
    for i in range(boards):
        s = 0.85 + rng.random() * 0.25
        L.tint = (s, s, s)
        slab(L, a0 + i * bw + 0.004, a0 + (i + 1) * bw - 0.004, v0 + 0.01, v1 - 0.005, -0.06, -0.025, 'door')
    L.tint = (0.9, 0.9, 0.9)
    slab(L, a0 + 0.06, a1 - 0.06, v0 + 0.25, v0 + 0.39, -0.025, 0.0, 'door', 'h')
    slab(L, a0 + 0.06, a1 - 0.06, v1 - 0.40, v1 - 0.26, -0.025, 0.0, 'door', 'h')
    p0, p1 = P(a0 + 0.12, v0 + 0.39, -0.0125), P(a1 - 0.12, v1 - 0.40, -0.0125)
    d = p1 - p0
    L.box((p0 + p1) / 2, (d.length, 0.11, 0.024), d, N.cross(d), 'door')
    L.tint = (1, 1, 1)
    # handle + strap hinges
    hu = a1 - 0.12
    slab(L, hu - 0.015, hu + 0.015, v0 + 0.95, v0 + 1.12, 0.0, 0.04, 'metal')
    for vv in (v0 + 0.32, v1 - 0.33):
        slab(L, a0 + 0.005, a0 + 0.40, vv - 0.025, vv + 0.025, 0.0, 0.008, 'metal', 'h')


# ---------------------------------------------------------------- roof
def roof_plane(mb, x0, x1, y_hi, z_hi, y_lo, slope_t, fascia=True, rake=(True, True), courses=True,
               rafters=None, rake_x=None):
    """Sloped roof slab from the high edge (y_hi, underside z_hi) down to y_lo.
    Shingle courses as real stepped geometry; fascia + rake boards in wood_trim."""
    rng = mb.rng
    sgn = 1 if y_lo > y_hi else -1
    run = abs(y_lo - y_hi)
    z_lo = z_hi - run * slope_t
    thv = ROOF_TH * math.sqrt(1 + slope_t * slope_t)
    X = Vector((1, 0, 0))
    D = Vector((0, sgn * run, z_lo - z_hi)).normalized()       # downslope
    Nn = X.cross(D) if X.cross(D).z > 0 else -X.cross(D)        # outward up normal
    Ls = math.hypot(run, z_hi - z_lo)
    top_hi = Vector((0, y_hi, z_hi + thv))
    top_lo = Vector((0, y_lo, z_lo + thv))
    # slab
    pts = [Vector((x0, y_hi, z_hi)), Vector((x1, y_hi, z_hi)), Vector((x1, y_lo, z_lo)), Vector((x0, y_lo, z_lo))]
    pts += [p + Vector((0, 0, thv)) for p in pts]
    mb.hexa(pts, 'roof_shingle', frame=(Vector((0, y_hi, z_hi)), X, D, Nn), tint=(0.85, 0.85, 0.85))
    # shingle courses (from eave upwards), staggered tabs with tiny gaps
    if courses:
        e = 0.145
        n = int(Ls / e) + 1
        for k in range(n):
            s_butt = Ls - k * e                  # distance from high edge along slope
            s_top = max(0.0, s_butt - e - 0.06)
            if s_butt <= 0.02:
                break
            xs = x0 - 0.01 + rng.random() * 0.25 - (0.0 if k % 2 else 0.18)
            xs = min(xs, x0)
            tabs = []
            x = x0 - 0.012
            first = True
            while x < x1 + 0.012:
                w = 0.25 + rng.random() * 0.40
                if first:
                    w *= (0.4 + 0.6 * rng.random()); first = False
                xb = min(x1 + 0.012, x + w)
                tabs.append((x, xb))
                x = xb + 0.008
            for (a, b) in tabs:
                sj = s_butt + (rng.random() - 0.5) * 0.01
                hb = 0.016 + rng.random() * 0.006
                ht = 0.004
                base = Vector((0, y_hi, z_hi + thv))
                def SP(x, s, h):
                    return Vector((x, 0, 0)) + base + D * s + Nn * h
                pp = [SP(a, s_top, 0), SP(b, s_top, 0), SP(b, sj, 0), SP(a, sj, 0),
                      SP(a, s_top, ht), SP(b, s_top, ht), SP(b, sj, hb), SP(a, sj, hb)]
                t = 0.80 + rng.random() * 0.32
                mb.hexa(pp, 'roof_shingle', frame=(base, X, D, Nn), tint=(t, t * 0.98, t * 0.95))
    # fascia (plumb board at the low edge)
    if fascia:
        yb = y_lo + sgn * 0.0
        zt = z_lo + thv + 0.03
        mb.aabb(x0 - 0.035, x1 + 0.035, min(yb, yb + sgn * 0.03), max(yb, yb + sgn * 0.03), z_lo - 0.08, zt, 'wood_trim', tint=(1, 1, 1))
    # rake boards at the gable ends
    for xe, on, side in ((x0, rake[0], -1), (x1, rake[1], 1)):
        if not on:
            continue
        xa, xb = (xe - 0.035, xe) if side < 0 else (xe, xe + 0.035)
        yl = y_lo + sgn * 0.03 if fascia else y_lo
        zl = z_hi - abs(yl - y_hi) * slope_t
        pts = [Vector((xa, y_hi, z_hi - 0.08)), Vector((xb, y_hi, z_hi - 0.08)), Vector((xb, yl, zl - 0.08)), Vector((xa, yl, zl - 0.08))]
        pts += [p + Vector((0, 0, thv + 0.11)) for p in pts]
        mb.hexa(pts, 'wood_trim', frame=(Vector((0, y_hi, z_hi)), D, X, Nn), tint=(1, 1, 1))
    # exposed rafters under a region (porch / stoop)
    if rafters:
        ya, yb2, spacing = rafters
        xx = x0 + 0.3
        while xx < x1 - 0.1:
            za = z_hi - abs(ya - y_hi) * slope_t
            zb2 = z_hi - abs(yb2 - y_hi) * slope_t
            pts = [Vector((xx - 0.025, ya, za - 0.14)), Vector((xx + 0.025, ya, za - 0.14)),
                   Vector((xx + 0.025, yb2, zb2 - 0.14)), Vector((xx - 0.025, yb2, zb2 - 0.14))]
            pts += [p + Vector((0, 0, 0.14)) for p in pts]
            mb.hexa(pts, 'wood_beam', frame=(Vector((0, ya, za)), D, X, Nn))
            xx += spacing
    return z_lo


def ridge_cap(mb, x0, x1, y, z_top):
    prof = [(-0.17, -0.12), (0.0, 0.0), (0.17, -0.12), (0.15, -0.135), (0.0, -0.03), (-0.15, -0.135)]
    # profile coords (a along +Y, b along Z): tube up must give ay=Y
    profiles = [[(a, b) for a, b in prof] for _ in range(2)]
    mb.tube((x0, y, z_top + 0.035), (x1, y, z_top + 0.035), [[(b, -a) for a, b in prof]] * 2, 'roof_ridge',
            up=(0, 0, 1), smooth=False)


# ---------------------------------------------------------------- chimney
def chimney(mb):
    rng = mb.rng
    bx0, bx1, by0, by1 = CH_BASE
    sx0, sx1, sy0, sy1 = CH_SHAFT
    # mortar cores
    mb.aabb(bx0, bx1 - 0.04, by0 + 0.04, by1 - 0.04, 0.0, CH_SHOULDER, 'mortar', grain='z')
    mx0, mx1, my0, my1 = (bx0, (bx1 + sx1) / 2, (by0 + sy0) / 2, (by1 + sy1) / 2)
    mb.aabb(mx0, mx1 - 0.04, my0 + 0.04, my1 - 0.04, CH_SHOULDER, CH_SHOULDER + 0.35, 'mortar', grain='z')
    mb.aabb(sx0, sx1 - 0.04, sy0 + 0.04, sy1 - 0.04, CH_SHOULDER + 0.35, CH_TOP, 'mortar', grain='z')

    def face_stones(origin, U, N, length, z0, z1):
        """Lay irregular rounded fieldstones in rough courses on a face."""
        z = z0
        while z < z1 - 0.05:
            h = min(z1 - z, 0.14 + rng.random() * 0.16)
            u = -0.03 + rng.random() * 0.08
            while u < length - 0.04:
                w = min(length + 0.03 - u, 0.15 + rng.random() * 0.22)
                if w < 0.08:
                    break
                cu = u + w / 2 + (rng.random() - 0.5) * 0.02
                cz = z + h / 2 + (rng.random() - 0.5) * 0.03
                rad = (w / 2 - 0.008, 0.06 + rng.random() * 0.04, h / 2 - 0.008)
                Rm = Matrix((U, N, (0, 0, 1))).transposed()
                ang = (rng.random() - 0.5) * 0.35
                Rm = Rm @ Matrix.Rotation(ang, 3, 'Y')
                c = Vector(origin) + Vector(U) * cu + Vector((0, 0, cz)) + Vector(N) * (0.01 + rng.random() * 0.03)
                t = 0.82 + rng.random() * 0.34
                mb.tint = (t, t * (0.97 + rng.random() * 0.05), t * (0.93 + rng.random() * 0.07))
                mb.rock(c, rad, 'stone_chimney', rot=Rm, jitter=0.12)
                u += w + 0.015
            z += h + 0.018
        mb.tint = (1, 1, 1)

    def faces(x0, x1, y0, y1, z0, z1):
        face_stones((x1 - 0.04, y0 + 0.0, 0), (0, 1, 0), (1, 0, 0), y1 - y0, z0, z1)       # +X face
        face_stones((x0 + 0.05, y0 + 0.04, 0), (1, 0, 0), (0, -1, 0), x1 - x0 - 0.06, z0, z1)  # -Y face
        face_stones((x0 + 0.05, y1 - 0.04, 0), (1, 0, 0), (0, 1, 0), x1 - x0 - 0.06, z0, z1)  # +Y face
    faces(bx0, bx1, by0, by1, 0.0, CH_SHOULDER)
    faces(mx0, mx1, my0, my1, CH_SHOULDER + 0.02, CH_SHOULDER + 0.35)
    faces(sx0, sx1, sy0, sy1, CH_SHOULDER + 0.37, CH_TOP - 0.02)
    # -X face of the shaft where it rises clear of the roof (visible above the ridge)
    face_stones((sx0 + 0.04, sy1 - 0.02, 0), (0, -1, 0), (-1, 0, 0), sy1 - sy0 - 0.04, ZR - 0.1, CH_TOP - 0.02)
    # stepped shoulder wash stones (flat ledges)
    def ledge(x0, x1, y0, y1, ox0, ox1, oy0, oy1, z):
        for (a0, a1, b0, b1) in ((ox1 - 0.02, x1 + 0.03, y0 - 0.03, y1 + 0.03),
                                 (x0, ox1, y0 - 0.03, oy0 + 0.02), (x0, ox1, oy1 - 0.02, y1 + 0.03)):
            if a1 - a0 > 0.02 and b1 - b0 > 0.02:
                mb.aabb(a0, a1, b0, b1, z, z + 0.06, 'stone_chimney', tint=(1.05, 1.05, 1.02))
    ledge(bx0, bx1, by0, by1, mx0, mx1 - 0.04, my0 + 0.04, my1 - 0.04, CH_SHOULDER - 0.04)
    ledge(mx0, mx1, my0, my1, sx0, sx1 - 0.04, sy0 + 0.04, sy1 - 0.04, CH_SHOULDER + 0.33)
    # thin flat cap stone + flue
    mb.aabb(sx0 - 0.06, sx1 + 0.06, sy0 - 0.07, sy1 + 0.07, CH_TOP, CH_TOP + 0.08, 'stone_chimney', tint=(1.08, 1.08, 1.05))
    mb.aabb(sx0 + 0.18, sx1 - 0.18, -0.16, 0.16, CH_TOP + 0.08, CH_TOP + 0.14, 'wall_backing')


# ---------------------------------------------------------------- assembly
def build_all():
    cab = MeshBuilder('SM_Cabin', 1001)
    door = MeshBuilder('SM_Cabin_Door', 1002)
    rail = MeshBuilder('SM_Cabin_PorchRail', 1003)
    rng = cab.rng

    # --- main walls
    front_top = lambda u: zb(-HY)
    rear_top = lambda u: zb(HY)
    # front wall (y=-3), u along +X from x=-4
    door_u = (2.70, 3.65)
    P = wall(cab, (-HX, -HY, 0), (1, 0, 0), (0, -1, 0), 2 * HX, front_top,
             [(door_u[0], door_u[1], FLOOR, FLOOR + 2.05), (5.35, 6.25, 1.25, 2.45), (0.9, 1.8, 1.25, 2.45)])
    plank_door(cab, P, door_u[0], door_u[1], FLOOR, FLOOR + 2.05, leaf_mb=door)
    window(cab, P, 5.35, 6.25, 1.25, 2.45)
    window(cab, P, 0.9, 1.8, 1.25, 2.45)
    # rear wall (y=+3), u along -X from x=+4
    P = wall(cab, (HX, HY, 0), (-1, 0, 0), (0, 1, 0), 2 * HX, rear_top, [(4.6, 5.5, 1.3, 2.4)])
    window(cab, P, 4.6, 5.5, 1.3, 2.4)
    # right gable (x=+4), u along +Y from y=-3
    gtop = lambda u: zb(u - HY)
    gtop.peak = HY
    P = wall(cab, (HX, -HY, 0), (0, 1, 0), (1, 0, 0), 2 * HY, gtop, [(0.70, 1.70, 1.20, 2.50)])
    window(cab, P, 0.70, 1.70, 1.20, 2.50)
    # left gable (x=-4), u along -Y from y=+3
    gtop2 = lambda u: zb(HY - u)
    gtop2.peak = HY
    P = wall(cab, (-HX, HY, 0), (0, -1, 0), (-1, 0, 0), 2 * HY, gtop2, [(2.6, 3.5, 1.25, 2.45)])
    window(cab, P, 2.6, 3.5, 1.25, 2.45)

    # --- rear wing walls
    wtop_f = lambda u: zwb(WY0)
    # wing front wall (y=WY0), u along +X from x = chimney edge
    wfx0 = CH_BASE[1]
    bd_u = (0.85, 1.75)
    P = wall(cab, (wfx0, WY0, 0), (1, 0, 0), (0, -1, 0), WX1 - wfx0, wtop_f, [(bd_u[0], bd_u[1], FLOOR, FLOOR + 2.0)], corner=(False, True))
    plank_door(cab, P, bd_u[0], bd_u[1], FLOOR, FLOOR + 2.0)
    # wing gable (x=WX1), u along +Y from WY0
    wg = lambda u: zwb(WY0 + u)
    wg.peak = WRY - WY0
    P = wall(cab, (WX1, WY0, 0), (0, 1, 0), (1, 0, 0), WY1 - WY0, wg, [(0.95, 1.75, 1.20, 2.30)])
    window(cab, P, 0.95, 1.75, 1.20, 2.30)
    # wing rear wall (y=WY1), u along -X
    wall(cab, (WX1, WY1, 0), (-1, 0, 0), (0, 1, 0), WX1 - WX0, lambda u: zwb(WY1), [], corner=(True, False))
    # wing short wall between chimney and main gable (x 4..4.9 at y=WY0) hidden by chimney: backing only
    cab.aabb(WX0, wfx0, WY0 - 0.12, WY0, 0, zwb(WY0), 'wall_backing')

    # --- main roof: ONE continuous front plane ridge -> porch eave, rear plane ridge -> rear eave
    x0r, x1r = -HX - RAKE, HX + RAKE
    roof_plane(cab, x0r, x1r, 0.0, ZR, Y_FE, T, rafters=(PORCH_Y + 0.05, -HY, 0.6))
    roof_plane(cab, x0r, x1r, 0.0, ZR, Y_RE, T)
    ridge_cap(cab, x0r - 0.03, x1r + 0.03, 0.0, ZR + TH_V)
    # --- wing roof (starts inside main gable wall, rake at the right end)
    wx0r, wx1r = WX0 - 0.02, WX1 + 0.30
    roof_plane(cab, wx0r, wx1r, WRY, WZR, WY0 - 0.35, T, rake=(False, True))
    roof_plane(cab, wx0r, wx1r, WRY, WZR, WY1 + 0.35, T, rake=(False, True))
    ridge_cap(cab, wx0r, wx1r + 0.03, WRY, WZR + TH_V)
    # --- stoop: low shed roof over the back door, one post + beam (other end rests on chimney)
    st_t = math.tan(math.radians(12))
    st_z = zwb(WY0) - 0.30 - 0.02
    st_x0, st_x1 = CH_BASE[1] + 0.01, WX1 + 0.30
    st_ylo = -0.75
    z_lo = roof_plane(cab, st_x0, st_x1, WY0, st_z, st_ylo, st_t, rake=(False, True))
    beam_z = z_lo + (abs(st_ylo + 0.12 - WY0)) * 0 - 0.0
    by = st_ylo + 0.15
    bz_top = st_z - abs(by + 0.075 - WY0) * st_t
    cab.aabb(st_x0 - 0.02, st_x1 - 0.12, by - 0.075, by + 0.075, bz_top - 0.18, bz_top, 'wood_beam')
    cab.aabb(st_x0, st_x1 - 0.1, WY0 - 0.06, WY0, st_z - 0.16, st_z, 'wood_beam')  # ledger
    px = WX1 + 0.05
    cab.rough_log((px, by, 0.0), (px, by, bz_top - 0.18), 0.075, 0.068, 'wood_post', segs=9, rings=4, noise=0.05)
    # knee braces stoop post
    for dx in (-1,):
        p0 = Vector((px, by, bz_top - 0.70)); p1 = Vector((px + dx * 0.5, by, bz_top - 0.18))
        cab.rough_log(p0, p1, 0.035, 0.035, 'wood_post', segs=6, rings=2, noise=0.04)

    # --- chimney
    chimney(cab)

    # --- foundation sill under walls (dark stone/timber skirt)
    # --- porch
    # floor boards along Y
    x = -HX
    while x < HX - 1e-3:
        w = min(0.14, HX - x)
        s = 0.85 + rng.random() * 0.25
        yl = PORCH_Y - 0.03 - rng.random() * 0.015
        cab.aabb(x + 0.004, x + w - 0.004, yl, -HY, FLOOR - 0.035, FLOOR, 'wood_deck', grain='y', tint=(s, s, s))
        x += w
    # rim / skirt and joists
    cab.aabb(-HX, HX, PORCH_Y, PORCH_Y + 0.045, 0.06, FLOOR - 0.035, 'wood_trim', tint=(0.9, 0.9, 0.9))
    for xe in (-HX, HX - 0.045):
        cab.aabb(xe, xe + 0.045, PORCH_Y, -HY, 0.06, FLOOR - 0.035, 'wood_trim', grain='y')
    # posts (6), 15 cm square, slight jitter
    post_x = [-HX + 0.08 + i * (2 * HX - 0.16) / 5 for i in range(6)]
    beam_bot = 2.60 - 0.20
    for i, pxp in enumerate(post_x):
        jx, jy = (rng.random() - 0.5) * 0.012, (rng.random() - 0.5) * 0.012
        s = 0.9 + rng.random() * 0.2
        p0 = Vector((pxp, BEAM_Y, FLOOR)); p1 = Vector((pxp + jx, BEAM_Y + jy, beam_bot))
        cab.box((p0 + p1) / 2, ((p1 - p0).length, 0.15, 0.15), (p1 - p0), (1, 0, 0), 'wood_post', tint=(s, s, s))
        # simple knee braces to the beam (not at the end posts' outer side)
        for dx in (-1, 1):
            if (i == 0 and dx < 0) or (i == 5 and dx > 0):
                continue
            b0 = Vector((pxp + dx * 0.07, BEAM_Y, beam_bot - 0.42)); b1 = Vector((pxp + dx * 0.45, BEAM_Y, beam_bot))
            cab.box((b0 + b1) / 2, ((b1 - b0).length, 0.08, 0.06), b1 - b0, (0, 1, 0), 'wood_post')
    cab.aabb(-HX - 0.12, HX + 0.12, BEAM_Y - 0.08, BEAM_Y + 0.08, beam_bot, 2.60, 'wood_beam')
    # steps at left-front: 3 treads between post 0 and post 1
    sx0, sx1 = post_x[0] + 0.09, post_x[1] - 0.09
    rise = FLOOR / 4
    for k in range(3):
        ztop = FLOOR - rise * (k + 1)
        y_front = PORCH_Y - 0.30 * (k + 1)
        for j in range(2):  # 2 boards per tread
            ya = y_front + j * 0.15
            s = 0.85 + rng.random() * 0.25
            cab.aabb(sx0 - 0.03, sx1 + 0.03, ya + 0.004, ya + 0.15 - 0.004, ztop - 0.035, ztop, 'wood_deck', tint=(s, s, s))
        cab.aabb(sx0, sx1, y_front + 0.02, y_front + 0.045, 0.0, ztop - 0.035, 'wood_deck', tint=(0.75, 0.75, 0.75))  # riser
    for xs in (sx0, sx1 - 0.05):  # stringers (sawtooth side boards under the treads)
        for k in range(3):
            ztop = FLOOR - rise * (k + 1) - 0.035
            y_front = PORCH_Y - 0.30 * (k + 1)
            cab.aabb(xs, xs + 0.05, y_front + 0.02, PORCH_Y, 0.0, ztop, 'wood_trim', grain='y')

    # --- porch rail (separate mesh): handrail 95 cm above the porch floor
    RH = 0.95
    def rail_run(p0, p1):
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0); L = d.length; u = d.normalized()
        side = Vector((-u.y, u.x, 0))
        c = (p0 + p1) / 2
        # blocks on the floor so the rail reads from floor level
        for t in (0.12, L - 0.12):
            q = p0 + u * t
            rail.box(Vector((q.x, q.y, FLOOR + 0.035)), (0.06, 0.06, 0.07), (1, 0, 0), (0, 1, 0), 'wood_post')
        rail.box(Vector((c.x, c.y, FLOOR + 0.07 + 0.03)), (L, 0.07, 0.06), u, side, 'wood_post')          # bottom rail
        rail.box(Vector((c.x, c.y, FLOOR + RH - 0.055 - 0.03)), (L, 0.06, 0.06), u, side, 'wood_post')    # sub rail
        rail.box(Vector((c.x, c.y, FLOOR + RH - 0.025)), (L + 0.02, 0.13, 0.05), u, side, 'wood_post')    # handrail cap
        n = int((L - 0.06) / 0.12)
        off = (L - n * 0.12) / 2
        for i in range(n + 1):
            t = off + i * 0.12
            q = p0 + u * t
            s = 0.85 + rail.rng.random() * 0.25
            rail.tint = (s, s, s)
            h0, h1 = FLOOR + 0.13, FLOOR + RH - 0.115
            rail.box(Vector((q.x, q.y, (h0 + h1) / 2)), (h1 - h0, 0.038, 0.038), (0, 0, 1), side, 'wood_post')
        rail.tint = (1, 1, 1)
    for i in range(1, 5):
        rail_run((post_x[i] + 0.075, BEAM_Y, 0), (post_x[i + 1] - 0.075, BEAM_Y, 0))
    rail_run((post_x[0], BEAM_Y + 0.075, 0), (post_x[0], -HY - 0.045, 0))
    rail_run((post_x[5], BEAM_Y + 0.075, 0), (post_x[5], -HY - 0.045, 0))

    return cab, door, rail


def run():
    out, preview, only = args()
    entries = {}
    clear_scene()
    cab, door, rail = build_all()
    shared_pivot = 'ground level (z=0) at the centre of the main enclosed footprint (walls x -400..400, y -300..300 cm); porch/front faces -Y. All SM_Cabin* parts share this pivot: place them with identical transforms.'
    infos = {
        'SM_Cabin': 'Hero cabin 8x6 m + 2 m porch: board-and-batten walls (real boards, gaps, battens, corner boards), ONE continuous 29deg gable roof ridge along X sweeping over the porch to the eave, gable faces +X, 40 cm eaves, fascia + rake boards, ridge cap, real shingle course geometry, rear wing (same pitch, lower) with stoop shed roof on one post over the back door, fieldstone chimney outside the +X gable (irregular rounded stones, stepped shoulder, thin cap), 5 six-pane windows with 10 cm pale trim, back plank door, porch floor boards, six 15 cm posts with knee braces, beam, 3-tread steps at left-front. Front door leaf and porch rail are separate meshes.',
        'SM_Cabin_Door': 'Front plank door leaf only (5 boards, ledges + Z-brace, strap hinges, handle), 205 cm tall, sits at porch-floor level (z 45..250 cm) in the front wall. Name the actor Cabin_Door.',
        'SM_Cabin_PorchRail': 'Porch rail runs (front, except the step opening, + both porch ends): bottom rail on floor blocks, 3.8 cm balusters at 12 cm o.c., sub-rail, 13 cm handrail cap; height 95 cm above the porch floor (z 45..140 cm). Name the actor Porch_Rail.',
    }
    for b in (cab, door, rail):
        ob = b.build(grime_height=1.2)
        fbx = os.path.join(out, b.name + '.fbx')
        export_fbx(ob, fbx)
        (x0, y0, z0), (x1, y1, z1) = bbox(ob)
        entries[b.name] = {
            'fbx': os.path.relpath(fbx, REPO).replace('\\', '/'),
            'generator': 'scripts/blender/arch/cabin.py',
            'pivot': shared_pivot,
            'bbox_cm': [round((x1 - x0) * 100, 1), round((y1 - y0) * 100, 1), round((z1 - z0) * 100, 1)],
            'bbox_min_cm': [round(x0 * 100, 1), round(y0 * 100, 1), round(z0 * 100, 1)],
            'bbox_max_cm': [round(x1 * 100, 1), round(y1 * 100, 1), round(z1 * 100, 1)],
            'material_slots': [m.name for m in ob.data.materials],
            'triangles': sum(len(p.vertices) - 2 for p in ob.data.polygons),
            'notes': infos[b.name],
            'preview': 'assets_src/yard/arch/previews/%s.png' % b.name,
        }
        print('[arch]', b.name, entries[b.name]['bbox_cm'], entries[b.name]['triangles'], entries[b.name]['material_slots'])
    if preview:
        add_preview_helpers((-3.2, -6.4))
        # reference-like camera: high 3/4 from the front-right of the cabin
        render_preview(os.path.join(out, 'previews', 'SM_Cabin.png'), (0.6, -0.6, 2.4), (16.5, -19.0, 13.0), lens=35)
        render_preview(os.path.join(out, 'previews', 'SM_Cabin_detail.png'), (2.0, -4.0, 1.6), (8.5, -11.5, 4.6), lens=35)
        render_preview(os.path.join(out, 'previews', 'SM_Cabin_back.png'), (2.0, 1.0, 2.4), (14.0, 16.0, 9.0), lens=35)
        # door / rail single previews
        for nm, tgt, pos in (('SM_Cabin_Door', (-0.8, -3.0, 1.4), (-0.2, -8.0, 2.6)),
                             ('SM_Cabin_PorchRail', (0.5, -4.6, 0.9), (5.0, -10.5, 4.5))):
            for o in bpy.context.scene.objects:
                o.hide_render = o.name not in (nm, '_preview_ground', '_ref_figure_180cm')
            render_preview(os.path.join(out, 'previews', nm + '.png'), tgt, pos, lens=35)
        for o in bpy.context.scene.objects:
            o.hide_render = False
    update_manifest(out, entries)


if __name__ == '__main__':
    run()
