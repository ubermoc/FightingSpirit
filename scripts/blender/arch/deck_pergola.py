"""Side deck (brief s2) and training pergola (brief s3).

Run: blender.exe -b --factory-startup --python scripts/blender/arch/deck_pergola.py -- --out assets_src/yard/arch
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DECK_X, DECK_Y, DECK_H = 5.0, 3.5, 0.40


def step_box(mb, origin, outward, along, width, rng):
    """Freestanding 2-tread step box against a deck edge. origin = point on deck edge at ground
    (centre of the box width); outward = unit horizontal vector away from the deck."""
    o = Vector(origin); Ow = Vector(outward); A = Vector(along); Z = Vector((0, 0, 1))
    rise = DECK_H / 3
    run = 0.28
    def B(a0, a1, d0, d1, z0, z1, mat, grain_along=True, tint=None):
        c = o + A * ((a0 + a1) / 2) + Ow * ((d0 + d1) / 2) + Z * ((z0 + z1) / 2)
        if grain_along:
            mb.box(c, (a1 - a0, d1 - d0, z1 - z0), A, Ow, mat, tint=tint)
        else:
            mb.box(c, (d1 - d0, a1 - a0, z1 - z0), Ow, A, mat, tint=tint)
    hw = width / 2
    for k, (d0, d1, zt) in enumerate(((run, 2 * run, rise), (0.0, run, 2 * rise))):
        # tread: two planks with a gap
        for j in range(2):
            pa = d0 + j * (run / 2) + 0.004
            s = 0.85 + rng.random() * 0.25
            B(-hw - 0.02, hw + 0.02, pa, pa + run / 2 - 0.008, zt - 0.03, zt, 'wood_deck', tint=(s, s, s))
        # riser board on the front of this tread
        B(-hw, hw, d1 - 0.03, d1, 0.0 if k == 0 else rise - 0.03, zt - 0.03, 'wood_deck', tint=(0.8, 0.8, 0.8))
        # sides
        for sgn in (-1, 1):
            B(sgn * hw - (0.035 if sgn > 0 else 0), sgn * hw + (0.0 if sgn > 0 else 0.035), d0, d1, 0.0, zt - 0.03,
              'wood_deck', grain_along=False, tint=(0.78, 0.78, 0.78))


def build_deck():
    mb = MeshBuilder('SM_SideDeck', 2001)
    rng = mb.rng
    hx, hy = DECK_X / 2, DECK_Y / 2
    pw, gap, pt = 0.14, 0.008, 0.035
    # planks along X (long axis)
    y = -hy
    while y < hy - 1e-3:
        w = min(pw + (rng.random() - 0.5) * 0.008, hy - y)
        x0 = -hx - 0.02 - rng.random() * 0.02
        x1 = hx + 0.02 + rng.random() * 0.02
        # some planks are butt-joined: split into 2 lengths
        segs = [(x0, x1)]
        if rng.random() < 0.45:
            xm = -1.5 + rng.random() * 3.0
            segs = [(x0, xm - 0.003), (xm + 0.003, x1)]
        for a, b in segs:
            s = 0.84 + rng.random() * 0.26
            dz = (rng.random() - 0.5) * 0.004
            mb.aabb(a, b, y + gap / 2, y + w - gap / 2, DECK_H - pt + dz, DECK_H + dz, 'wood_deck', tint=(s, s * 0.99, s * 0.97))
        y += w
    # rim board 25 cm deep
    rz0, rz1 = DECK_H - pt - 0.25, DECK_H - pt
    mb.aabb(-hx, hx, -hy, -hy + 0.04, rz0, rz1, 'wood_deck', tint=(0.78, 0.78, 0.78))
    mb.aabb(-hx, hx, hy - 0.04, hy, rz0, rz1, 'wood_deck', tint=(0.78, 0.78, 0.78))
    mb.aabb(-hx, -hx + 0.04, -hy, hy, rz0, rz1, 'wood_deck', grain='y', tint=(0.78, 0.78, 0.78))
    mb.aabb(hx - 0.04, hx, -hy, hy, rz0, rz1, 'wood_deck', grain='y', tint=(0.78, 0.78, 0.78))
    # joists + posts (mostly hidden, give depth through the gaps)
    x = -hx + 0.4
    while x < hx - 0.2:
        mb.aabb(x - 0.025, x + 0.025, -hy + 0.04, hy - 0.04, rz1 - 0.19, rz1, 'wood_beam', grain='y')
        x += 0.4
    for px in (-hx + 0.1, 0.0, hx - 0.1):
        for py in (-hy + 0.1, hy - 0.1):
            mb.aabb(px - 0.06, px + 0.06, py - 0.06, py + 0.06, 0.0, rz0 + 0.05, 'wood_post', grain='z')
    # two separate step boxes
    step_box(mb, (-1.3, -hy, 0), (0, -1, 0), (1, 0, 0), 1.0, rng)    # front-left edge
    step_box(mb, (hx, -hy + 0.75, 0), (1, 0, 0), (0, 1, 0), 0.95, rng)  # right corner (on the +X edge)
    ob = mb.build(grime_height=0.45)
    return ob, {
        'pivot': 'ground level at the centre of the 5 x 3.5 m platform (steps excluded); deck top at z=40 cm. Long axis = X, front = -Y. Assembled placement: deck centre at cabin-local (745, -90, 0) cm, back edge against the rear-wing wall under the stoop.',
        'notes': 'Low freestanding deck 40 cm high, 5 x 3.5 m: 14 cm planks along the long axis with 8 mm gaps, butt joints, overhanging plank ends, 25 cm rim board, joists/posts, two separate 2-tread step boxes (front-left edge, right corner).',
        'figure_xy': (-2.0, 2.4), 'cam_fill': 1.05, 'cam_el': 32,
    }


def build_pergola():
    mb = MeshBuilder('SM_Pergola', 3001)
    rng = mb.rng
    PX, PY, H = 1.8, 1.4, 2.4
    posts = [(-PX, -PY), (PX, -PY), (-PX, PY), (PX, PY)]
    tops = {}
    for (x, y) in posts:
        tx, ty = (rng.random() - 0.5) * 0.06, (rng.random() - 0.5) * 0.06
        mb.tint = (0.9 + rng.random() * 0.15,) * 3
        mb.rough_log((x, y, 0), (x + tx, y + ty, H), 0.105, 0.09, 'wood_post', segs=10, rings=6, noise=0.07, bend=0.02)
        tops[(x, y)] = Vector((x + tx, y + ty, H))
    mb.tint = (1, 1, 1)
    # beams along X resting on the posts (rough logs)
    br = 0.085
    for y in (-PY, PY):
        a, b = tops[(-PX, y)], tops[(PX, y)]
        mb.rough_log((-PX - 0.35, (a.y + b.y) / 2, H + br - 0.02), (PX + 0.35, (a.y + b.y) / 2, H + br - 0.02), br, br * 0.9,
                     'wood_beam', segs=9, rings=6, noise=0.06, bend=0.015)
    zb = H + 2 * br - 0.04
    # purlins along Y on the beams (incl. over posts)
    pr = 0.06
    for x in (-PX, -1.08, -0.36, 0.36, 1.08, PX):
        xx = x + (rng.random() - 0.5) * 0.06
        mb.rough_log((xx, -PY - 0.38, zb + pr - 0.015), (xx, PY + 0.38, zb + pr - 0.015), pr, pr * 0.85, 'wood_beam',
                     segs=8, rings=5, noise=0.06, bend=0.02)
    zp = zb + 2 * pr - 0.03
    # knee braces (post -> beam along X, post -> outer purlin along Y)
    for (x, y) in posts:
        t = tops[(x, y)]
        sx = -1 if x > 0 else 1
        sy = -1 if y > 0 else 1
        mb.rough_log(t + Vector((0.06 * sx, 0, -0.55)), t + Vector((0.5 * sx, 0, br * 0.2)), 0.04, 0.035, 'wood_post', segs=6, rings=3, noise=0.05)
        mb.rough_log(t + Vector((0, 0.06 * sy, -0.55)), (t.x, t.y + 0.5 * sy, zb + 0.02), 0.04, 0.035, 'wood_post', segs=6, rings=3, noise=0.05)
    # roof: closely laid round poles along X with a slight sag
    y = -PY - 0.42
    poles = []
    while y < PY + 0.42:
        r = 0.032 + rng.random() * 0.012
        x0 = -PX - 0.38 - rng.random() * 0.12
        x1 = PX + 0.38 + rng.random() * 0.12
        sag = 0.03 + 0.04 * (1 - abs(y) / (PY + 0.5))
        rings = 6
        profiles = [circle(r * (1 - 0.1 * i / (rings - 1)), 7, rng, 0.08) for i in range(rings)]
        offs = [(0, (rng.random() - 0.5) * 0.015, -sag * math.sin(math.pi * i / (rings - 1))) for i in range(rings)]
        mb.tint = (0.85 + rng.random() * 0.25,) * 3
        mb.tube((x0, y, zp + r), (x1, y, zp + r), profiles, 'wood_pole', up=(0, 0, 1), offsets=offs)
        poles.append(y)
        y += 2 * r + 0.004 + rng.random() * 0.01
    mb.tint = (1, 1, 1)
    # brushwood / thatch mat: ragged, lumpy, slightly sagging, overhanging ~40 cm past the posts
    nx, ny = 26, 20
    ex, ey = PX + 0.42, PY + 0.40
    ztop = zp + 0.09
    grid_t, grid_b = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x = -ex + 2 * ex * u
            y = -ey + 2 * ey * v
            edge = min(u, 1 - u, v, 1 - v)
            if edge < 1e-6:  # ragged border
                x += (rng.random() - 0.5) * 0.22 * (1 if u in (0, 1) else 0.4)
                y += (rng.random() - 0.5) * 0.22 * (1 if v in (0, 1) else 0.4)
                if u in (0.0, 1.0):
                    x += (0.10 if u == 1 else -0.10) * rng.random()
                if v in (0.0, 1.0):
                    y += (0.10 if v == 1 else -0.10) * rng.random()
            sag = 0.06 * math.sin(math.pi * u) * math.sin(math.pi * v)
            th = 0.05 + 0.05 * min(1.0, edge * 6) + rng.random() * 0.04
            zt = ztop - sag + (rng.random() - 0.5) * 0.035 - (0.05 if edge < 1e-6 else 0)
            grid_t.append((x, y, zt + th * 0.5))
            grid_b.append((x, y, zt - th * 0.5 - (0.0 if edge > 1e-6 else -0.02)))
    pts = grid_t + grid_b
    off = len(grid_t)
    faces = []
    idx = lambda i, j: j * (nx + 1) + i
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            faces.append((a, b, c, d))
            faces.append((off + d, off + c, off + b, off + a))
    border = [idx(i, 0) for i in range(nx)] + [idx(nx, j) for j in range(ny)] + \
             [idx(i, ny) for i in range(nx, 0, -1)] + [idx(0, j) for j in range(ny, 0, -1)]
    for k in range(len(border)):
        a, b = border[k], border[(k + 1) % len(border)]
        faces.append((b, a, off + a, off + b))
    mb.raw(pts, faces, 'thatch', smooth=True, uvoff=(0.3, 0.7))
    # brushwood twigs on top and hanging off the ragged edges
    for k in range(170):
        edge_t = rng.random() < 0.45
        if edge_t:
            side = rng.randrange(4)
            if side < 2:
                x = (-1 if side == 0 else 1) * (ex - 0.05 + rng.random() * 0.15); y = (rng.random() * 2 - 1) * ey
            else:
                y = (-1 if side == 2 else 1) * (ey - 0.05 + rng.random() * 0.15); x = (rng.random() * 2 - 1) * ex
        else:
            x, y = (rng.random() * 2 - 1) * ex * 0.95, (rng.random() * 2 - 1) * ey * 0.95
        L = 0.4 + rng.random() * 0.8
        yaw = (rng.random() - 0.5) * 0.9 + (0 if rng.random() < 0.7 else math.pi / 2)
        pitch = (rng.random() - 0.5) * 0.25 - (0.25 if edge_t else 0)
        d = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
        c = Vector((x, y, ztop + 0.06 + rng.random() * 0.04))
        r = 0.007 + rng.random() * 0.01
        profiles = [circle(r, 5), circle(r * 0.5, 5)]
        mb.tint = (0.8 + rng.random() * 0.3,) * 3
        mb.tube(c - d * L / 2, c + d * L / 2, profiles, 'brushwood', caps=True, smooth=False)
    mb.tint = (1, 1, 1)
    # low back wall of horizontal boards (+Y side), nailed to the outside of the back posts
    yb = PY + 0.11
    z = 0.10
    for k in range(5):
        h = 0.17 + (rng.random() - 0.5) * 0.02
        s = 0.82 + rng.random() * 0.25
        mb.aabb(-PX - 0.12 - rng.random() * 0.05, PX + 0.12 + rng.random() * 0.05, yb, yb + 0.03, z, z + h, 'wood_rail', tint=(s, s, s))
        z += h + 0.018
    # a middle stud behind the boards
    mb.aabb(-0.04, 0.04, yb - 0.06, yb, 0.0, z, 'wood_post', grain='z')
    ob = mb.build(grime_height=0.6)
    return ob, {
        'pivot': 'ground level at the centre between the 4 posts (posts at +-180 x +-140 cm); open front = -Y, back board wall on +Y',
        'notes': 'Rustic pergola: 4 rough round 2.4 m posts with knee braces, log beams along X, log purlins along Y, ~40 closely laid sagging round poles, ragged lumpy thatch/brushwood mat (+170 twigs) overhanging ~40 cm past the posts, low 5-board horizontal back wall. Props (benches, barrel, tools) not included.',
        'figure_xy': (2.6, 0.0), 'cam_fill': 1.1, 'cam_el': 30,
    }


if __name__ == '__main__':
    run_assets([('SM_SideDeck', build_deck), ('SM_Pergola', build_pergola)], 'deck_pergola.py')
