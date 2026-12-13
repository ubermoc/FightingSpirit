"""Split-rail fence bays, end post, plank gate and stepping stones (brief s4, s5).

Run: blender.exe -b --factory-startup --python scripts/blender/arch/fences.py -- --out assets_src/yard/arch
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BAY = 2.5
POST_H = 1.15


def fence_post(mb, x, seed_h=0.0):
    rng = mb.rng
    h = POST_H + seed_h
    tilt = Vector(((rng.random() - 0.5) * 0.05, (rng.random() - 0.5) * 0.05, 0))
    r = 0.075 + rng.random() * 0.015
    # split post: round with one flat split face, slight taper, uneven top
    mb.tint = (0.92 + rng.random() * 0.12,) * 3
    mb.rough_log((x, 0, 0), Vector((x, 0, h)) + tilt, r, r * 0.9, 'wood_fence_post', segs=9, rings=5,
                 noise=0.10, bend=0.012, flat=(rng.random() * 6.28, 0.55))
    mb.tint = (1, 1, 1)
    return tilt


def split_rail(mb, x0, x1, z, rng):
    """Irregular split rail (quartered log section ~12x8 cm) with slight sag and twist."""
    rings = 7
    profiles, offs = [], []
    w, t = 0.11 + rng.random() * 0.03, 0.07 + rng.random() * 0.02
    sag = 0.012 + rng.random() * 0.015
    tw = (rng.random() - 0.5) * 0.4
    for i in range(rings):
        u = i / (rings - 1)
        a = tw * (u - 0.5)
        base = [(-w / 2, -t / 2), (w * 0.15, -t / 2), (w / 2, -t * 0.1), (w * 0.3, t / 2), (-w * 0.35, t * 0.35)]
        prof = []
        for (p, q) in base:
            p *= 1 + (rng.random() - 0.5) * 0.18
            q *= 1 + (rng.random() - 0.5) * 0.18
            prof.append((p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a)))
        profiles.append(prof)
        offs.append((0, (rng.random() - 0.5) * 0.01, -sag * math.sin(math.pi * u)))
    mb.tint = (0.9 + rng.random() * 0.15,) * 3
    # local frame: ax along X, ay = Z (up), az = -Y ... pass up so profile a=height, b=depth
    mb.tube((x0, 0, z), (x1, 0, z), profiles, 'wood_rail', up=(0, 0, 1), offsets=offs, smooth=False)
    mb.tint = (1, 1, 1)


def build_bay(nrails, seed):
    def fn():
        mb = MeshBuilder('bay', seed)
        rng = mb.rng
        fence_post(mb, 0.0, (rng.random() - 0.5) * 0.04)
        heights = [0.45, 0.88] if nrails == 2 else [0.30, 0.62, 0.95]
        for hz in heights:
            split_rail(mb, -0.02, BAY + 0.03, hz + (rng.random() - 0.5) * 0.03, rng)
        ob = mb.build(grime_height=0.5)
        return ob, {
            'pivot': 'ground level at the centre of the bay start post (x=0); rails run +X to x=250 cm where the next bay/SM_Fence_Post goes',
            'notes': 'One 2.5 m bay: rough split round post %.0f cm tall + %d irregular split rails (sag, twist). Tile along +X every 250 cm; close a run with SM_Fence_Post.' % (POST_H * 100, nrails),
            'figure_xy': (2.0, 0.7), 'cam_fill': 1.3,
        }
    return fn


def build_post():
    mb = MeshBuilder('post', 77)
    fence_post(mb, 0.0, 0.0)
    ob = mb.build(grime_height=0.5)
    return ob, {'pivot': 'ground level, centre of post', 'notes': 'Split round fence post 115 cm (use for Fence_Front_Post_1 / run ends).',
                'figure_xy': (-0.5, 0.5), 'cam_fill': 1.6}


def build_gate():
    mb = MeshBuilder('gate', 31)
    rng = mb.rng
    W, H = 1.0, 1.1
    n = 7
    gap = 0.012
    bw = (W - gap * (n - 1)) / n
    x = 0.0
    for i in range(n):
        w = bw + (rng.random() - 0.5) * 0.012
        top = H + (rng.random() - 0.5) * 0.025
        mb.tint = (0.88 + rng.random() * 0.18,) * 3
        mb.aabb(x, x + w, -0.012, 0.012, 0.04, top, 'wood_gate', grain='z')
        x += w + gap
    xe = x - gap
    # top cross board, bottom ledge and diagonal brace on the front (-Y) face
    mb.tint = (0.95, 0.95, 0.95)
    mb.aabb(-0.01, xe + 0.01, -0.036, -0.012, 0.94, 1.06, 'wood_gate')
    mb.aabb(0.0, xe, -0.036, -0.012, 0.14, 0.26, 'wood_gate')
    p0, p1 = Vector((0.08, -0.024, 0.24)), Vector((xe - 0.08, -0.024, 0.95))
    d = (p1 - p0)
    mb.box((p0 + p1) / 2, (d.length - 0.06, 0.024, 0.10), d, (0, 1, 0), 'wood_gate')
    mb.tint = (1, 1, 1)
    # strap hinges + latch
    for z in (0.20, 1.0):
        mb.aabb(-0.02, 0.28, -0.042, -0.036, z - 0.02, z + 0.02, 'metal')
    mb.aabb(xe - 0.12, xe - 0.04, -0.05, -0.036, 0.78, 0.82, 'metal')
    ob = mb.build(grime_height=0.4)
    return ob, {'pivot': 'ground level at the hinge-side bottom corner (x=0); gate leaf spans +X 100 cm, faces -Y',
                'notes': 'Plank gate: 7 vertical boards with gaps, top cross board, bottom ledge, diagonal brace, strap hinges.',
                'figure_xy': (-0.5, 0.5), 'cam_fill': 1.6}


def build_stone(i):
    def fn():
        mb = MeshBuilder('stone', 500 + i)
        rng = mb.rng
        n = 10
        rx, ry = 0.21 + rng.random() * 0.04, 0.19 + rng.random() * 0.04
        rot = rng.random() * 6.28
        outline = []
        for j in range(n):
            a = 6.283185 * (j + rng.random() * 0.35) / n
            # squarish superellipse
            ca, sa = math.cos(a), math.sin(a)
            k = 1.0 / ((abs(ca) ** 4 + abs(sa) ** 4) ** 0.25)
            r = 1 + (rng.random() - 0.5) * 0.14
            px, py = ca * k * rx * r, sa * k * ry * r
            outline.append((px * math.cos(rot) - py * math.sin(rot), px * math.sin(rot) + py * math.cos(rot)))
        zt = 0.03
        top_in = 0.025
        pts = []
        # ring0 bottom, ring1 edge (z=0.012), ring2 top inset
        for (px, py) in outline:
            pts.append((px * 0.94, py * 0.94, -0.06))
        for (px, py) in outline:
            pts.append((px, py, 0.012))
        for (px, py) in outline:
            L = math.hypot(px, py)
            s = (L - top_in) / L
            pts.append((px * s, py * s, zt + (rng.random() - 0.5) * 0.006))
        pts.append((0, 0, zt + 0.004))
        faces = []
        for j in range(n):
            j1 = (j + 1) % n
            faces.append((j, j1, n + j1, n + j))
            faces.append((n + j, n + j1, 2 * n + j1, 2 * n + j))
            faces.append((2 * n + j, 2 * n + j1, 3 * n))
        faces.append(tuple(range(n - 1, -1, -1)))
        mb.tint = (0.9 + rng.random() * 0.12,) * 3
        mb.raw(pts, faces, 'stone', smooth=False, uvoff=(rng.random(), rng.random()))
        ob = mb.build(grime=False)
        return ob, {'pivot': 'centre of slab at ground level; top sits ~3 cm above ground, 6 cm buried',
                    'notes': 'Flat irregular square-ish stepping slab ~45 cm (variant %d).' % i,
                    'figure_xy': (-0.45, 0.45), 'cam_fill': 1.8}
    return fn


if __name__ == '__main__':
    run_assets([
        ('SM_Fence_SplitRail_2', build_bay(2, 11)),
        ('SM_Fence_SplitRail_3', build_bay(3, 12)),
        ('SM_Fence_Post', build_post),
        ('SM_Gate_Plank', build_gate),
        ('SM_SteppingStone_1', build_stone(1)),
        ('SM_SteppingStone_2', build_stone(2)),
        ('SM_SteppingStone_3', build_stone(3)),
        ('SM_SteppingStone_4', build_stone(4)),
    ], 'fences.py')
