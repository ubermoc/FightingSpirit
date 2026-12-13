#!/usr/bin/env python
"""preview_area.py <area.json> [--cam refcam] [--out preview.png] [--w 1344 --h 756] [--ss 2]

Software preview of an Area JSON (docs/PLAN.md 3a) without Unreal: numpy z-buffer rasteriser.

  shapes   cube 12 tris, cylinder/cone 16 sides, sphere 12x8 UV, plane 2 tris (at pos.z),
           prism = triangle in local X-Z (apex up) extruded along Y, 8 tris. pos = bbox centre,
           size = world size, rot = UE FRotator [pitch, yaw, roll] (yaw about Z, pitch about Y,
           roll about X; UE left-handed X fwd, Y right, Z up).
  camera   UE convention: rot pitch/yaw/roll, fov = horizontal.
  shading  flat per triangle: albedo * (sky ambient + sun Lambert), sun from env sun_pitch/yaw
           (the light's forward vector, as a UE directional light). Sun term uses the contract
           units: sun_intensity = lux, exposure_ev = manual EV100, so
           sun = albedo/pi * lux * cos * 1/(1.2 * 2^EV100). Ambient = 1.36 * sky_intensity * albedo / (1.2 * 2^EV100)
           (= 0.4 * albedo at EV 1.5), so both terms follow exposure.
  fog      UE-like exponential height fog: density/1000 per cm, height falloff/1000 per cm,
           in-scatter colour = fog_color; sky = gradient from fog_color (horizon) to a bluer zenith.
  shadows  orthographic sun shadow map (4096^2) over ~80 m around where the view axis meets the
           ground; huge objects (ground, hills) receive but don't cast. --no-shadows to skip.
  output   linear -> sRGB PNG. --probe X,Y prints the object visible at an output pixel.
Speed: ~360 objects render in a few seconds.
"""
import argparse
import json
import math
import sys
import time

import numpy as np
from PIL import Image


# ------------------------------------------------------------------------------------------------
# Unit meshes (centred on the origin, bbox [-0.5, 0.5]^3)
# ------------------------------------------------------------------------------------------------
def _cube():
    v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], float)
    i = lambda x, y, z: x * 4 + y * 2 + z
    quads = [(i(0, 0, 0), i(0, 1, 0), i(0, 1, 1), i(0, 0, 1)), (i(1, 0, 0), i(1, 0, 1), i(1, 1, 1), i(1, 1, 0)),
             (i(0, 0, 0), i(0, 0, 1), i(1, 0, 1), i(1, 0, 0)), (i(0, 1, 0), i(1, 1, 0), i(1, 1, 1), i(0, 1, 1)),
             (i(0, 0, 0), i(1, 0, 0), i(1, 1, 0), i(0, 1, 0)), (i(0, 0, 1), i(0, 1, 1), i(1, 1, 1), i(1, 0, 1))]
    return v, _quads(quads)


def _quads(quads):
    t = []
    for a, b, c, d in quads:
        t += [(a, b, c), (a, c, d)]
    return np.array(t, int)


def _cylinder(n=16, cone=False):
    ang = np.arange(n) * 2 * math.pi / n
    ring = np.stack([0.5 * np.cos(ang), 0.5 * np.sin(ang)], 1)
    bot = np.c_[ring, np.full(n, -0.5)]
    if cone:
        v = np.vstack([bot, [[0, 0, 0.5]], [[0, 0, -0.5]]])
        apex, cb = n, n + 1
        t = [(k, (k + 1) % n, apex) for k in range(n)] + [(cb, (k + 1) % n, k) for k in range(n)]
    else:
        top = np.c_[ring, np.full(n, 0.5)]
        v = np.vstack([bot, top, [[0, 0, -0.5]], [[0, 0, 0.5]]])
        cb, ct = 2 * n, 2 * n + 1
        t = []
        for k in range(n):
            k2 = (k + 1) % n
            t += [(k, k2, n + k2), (k, n + k2, n + k), (cb, k2, k), (ct, n + k, n + k2)]
    return v, np.array(t, int)


def _sphere(nu=12, nv=8):
    v = [[0, 0, -0.5]]
    for j in range(1, nv):
        th = math.pi * j / nv - math.pi / 2
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            v.append([0.5 * math.cos(th) * math.cos(ph), 0.5 * math.cos(th) * math.sin(ph), 0.5 * math.sin(th)])
    v.append([0, 0, 0.5])
    top = len(v) - 1
    t = []
    idx = lambda j, i: 1 + (j - 1) * nu + (i % nu)
    for i in range(nu):
        t.append((0, idx(1, i + 1), idx(1, i)))
        t.append((top, idx(nv - 1, i), idx(nv - 1, i + 1)))
    for j in range(1, nv - 1):
        for i in range(nu):
            a, b, c, d = idx(j, i), idx(j, i + 1), idx(j + 1, i + 1), idx(j + 1, i)
            t += [(a, b, c), (a, c, d)]
    return np.array(v, float), np.array(t, int)


def _plane():
    v = np.array([[-.5, -.5, 0], [.5, -.5, 0], [.5, .5, 0], [-.5, .5, 0]], float)
    return v, np.array([(0, 1, 2), (0, 2, 3)], int)


def _prism():
    v = np.array([[-.5, -.5, -.5], [.5, -.5, -.5], [0, -.5, .5], [-.5, .5, -.5], [.5, .5, -.5], [0, .5, .5]], float)
    t = [(0, 1, 2), (3, 5, 4)] + list(_quads([(0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]))
    return v, np.array(t, int)


MESHES = {"cube": _cube(), "cylinder": _cylinder(), "cone": _cylinder(cone=True), "sphere": _sphere(),
          "plane": _plane(), "prism": _prism()}


def rot_matrix(pitch, yaw, roll):
    """UE FRotationMatrix: columns = world X, Y, Z axes of the rotated frame."""
    p, y, r = (math.radians(a) for a in (pitch, yaw, roll))
    SP, CP, SY, CY, SR, CR = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    X = [CP * CY, CP * SY, SP]
    Y = [SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP]
    Z = [-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP]
    return np.array([X, Y, Z], float).T


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def raster_tris(SX, SY, D, persp, zbuf, payloads):
    """Z-buffered triangle rasteriser. SX, SY: (N,3) pixel coords; D: (N,3) depth (camera z when
    persp, interpolated as 1/z; linear depth for orthographic). payloads: [(buffer, (N,...) values)]
    written where the triangle wins the depth test. Pixel centres at +0.5."""
    h, w = zbuf.shape
    x0 = np.clip(np.floor(SX.min(1) - 0.5), 0, w).astype(int)
    x1 = np.clip(np.ceil(SX.max(1) - 0.5), -1, w - 1).astype(int)
    y0 = np.clip(np.floor(SY.min(1) - 0.5), 0, h).astype(int)
    y1 = np.clip(np.ceil(SY.max(1) - 0.5), -1, h - 1).astype(int)
    A2 = (SX[:, 1] - SX[:, 0]) * (SY[:, 2] - SY[:, 0]) - (SX[:, 2] - SX[:, 0]) * (SY[:, 1] - SY[:, 0])
    keep = (x0 <= x1) & (y0 <= y1) & (np.abs(A2) > 1e-9)
    order = np.nonzero(keep)[0]
    order = order[np.argsort(D[order].min(1))]     # near first: fewer overwrites
    Q = 1.0 / D if persp else D
    for k in order:
        sx, sy, q = SX[k], SY[k], Q[k]
        a2 = A2[k]
        xs = (np.arange(x0[k], x1[k] + 1) + 0.5)[None, :]
        ys = (np.arange(y0[k], y1[k] + 1) + 0.5)[:, None]
        # barycentric weights as separable linear functions of x and y
        w0 = ((sy[2] - sy[1]) * xs + (sx[1] - sx[2]) * ys + (sx[2] * sy[1] - sx[1] * sy[2])) / -a2
        w1 = ((sy[0] - sy[2]) * xs + (sx[2] - sx[0]) * ys + (sx[0] * sy[2] - sx[2] * sy[0])) / -a2
        w2 = 1.0 - w0 - w1
        m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not m.any():
            continue
        z = w0 * q[0] + w1 * q[1] + w2 * q[2]
        if persp:
            z = 1.0 / z
        sl = (slice(y0[k], y1[k] + 1), slice(x0[k], x1[k] + 1))
        zb = zbuf[sl]
        m &= z < zb
        zb[m] = z[m]
        for buf, vals in payloads:
            buf[sl][m] = vals[k]


# ------------------------------------------------------------------------------------------------
# Renderer
# ------------------------------------------------------------------------------------------------
def shadow_map(T, sun_fwd, focus, radius, res=4096):
    """Orthographic depth map along the sun direction for triangles near `focus`.
    Returns a lookup(P) -> lit mask function."""
    Lf = sun_fwd / np.linalg.norm(sun_fwd)
    Lr = np.cross([0.0, 0.0, 1.0], Lf)
    Lr /= np.linalg.norm(Lr)
    Lu = np.cross(Lf, Lr)
    cen = T.mean(1)
    sel = np.linalg.norm(cen[:, :2] - focus[None, :2], axis=1) < radius
    ext = np.linalg.norm(T - cen[:, None, :], axis=2).max(1)
    sel &= ext < radius            # huge planes / hills don't cast
    S = T[sel]
    u, v, d = S @ Lr, S @ Lu, S @ Lf
    u0, u1, v0, v1 = u.min(), u.max(), v.min(), v.max()
    texel = max((u1 - u0) / res, (v1 - v0) / res, 2.0)
    nu, nv = int((u1 - u0) / texel) + 2, int((v1 - v0) / texel) + 2
    zb = np.full((nv, nu), np.inf, np.float32)
    raster_tris((u - u0) / texel, (v1 - v) / texel, d, False, zb, [])
    bias = 3 * texel + 4.0

    def lit(P):
        pu = ((P @ Lr - u0) / texel).astype(int)
        pv = ((v1 - P @ Lu) / texel).astype(int)
        inside = (pu >= 0) & (pu < nu) & (pv >= 0) & (pv < nv)
        occ = np.full(P.shape[:-1], np.inf, np.float32)
        occ[inside] = zb[pv[inside], pu[inside]]
        return (P @ Lf) <= occ + bias
    return lit


def render(area, cam, W, H, ss=2, shadows=True):
    t0 = time.time()
    env = area["env"]
    w, h = W * ss, H * ss
    R = rot_matrix(*cam["rot"])
    F, Rt, U = R[:, 0], R[:, 1], R[:, 2]
    C = np.array(cam["pos"], float)
    f = (w / 2) / math.tan(math.radians(cam["fov"]) / 2)
    cx, cy = w / 2, h / 2
    near = 10.0

    # lighting
    sp, sy = math.radians(env["sun_pitch"]), math.radians(env["sun_yaw"])
    sun_fwd = np.array([math.cos(sp) * math.cos(sy), math.cos(sp) * math.sin(sy), math.sin(sp)])
    Ldir = -sun_fwd
    sun_col = np.array(env["sun_color"], float)
    expo = 1.0 / (1.2 * 2.0 ** env["exposure_ev"])          # UE manual exposure, EV100
    sun_scale = env["sun_intensity"] / math.pi * expo
    amb = 1.36 * env.get("sky_intensity", 1.0) * expo        # skylight ~4.3 lux-equivalent (0.4 @ EV 1.5)
    mats = {k: np.array(m["color"], float) for k, m in area["materials"].items()}

    # gather all triangles in world space
    tris, cols, ids = [], [], []
    for oi, o in enumerate(area["objects"]):
        mv, mt = MESHES[o["shape"]]
        M = rot_matrix(*o.get("rot", [0, 0, 0])) * np.array(o["size"], float)[None, :]
        wv = mv @ M.T + np.array(o["pos"], float)
        tris.append(wv[mt])
        cols.append(np.repeat(mats[o["mat"]][None, :], len(mt), 0))
        ids.append(np.full(len(mt), oi, np.int32))
    T = np.concatenate(tris)            # (N,3,3)
    tri_obj = np.concatenate(ids)
    A = np.concatenate(cols)            # (N,3)

    # flat Lambert, two-sided (normal flipped toward the camera)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nl = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.maximum(nl, 1e-9)
    tocam = C - T.mean(1)
    n *= np.sign(np.sum(n * tocam, 1, keepdims=True) + 1e-9)
    lam = np.clip(n @ Ldir, 0, None)
    shade = np.concatenate([A, sun_scale * lam[:, None] * sun_col[None, :]], 1)   # albedo | sun term

    # view space
    d = T - C
    vx = d @ Rt
    vy = d @ U
    vz = d @ F
    V = np.stack([vx, vy, vz], -1)      # (N,3,3) camera space: right, up, forward

    zbuf = np.full((h, w), np.inf, np.float32)
    cbuf = np.zeros((h, w, 6), np.float32)
    ibuf = np.full((h, w), -1, np.int32)

    # near-plane clipping: triangles fully in front pass through; straddling ones are clipped
    # (Sutherland-Hodgman) and fanned into new triangles carrying the same colour / object id
    zc = V[:, :, 2]
    front = (zc >= near).all(1)
    part = ~front & (zc >= near).any(1)
    tv, tcol, tid = [V[front]], [shade[front]], [tri_obj[front]]
    for k in np.nonzero(part)[0]:
        P = V[k]
        poly = []
        for i in range(3):
            a, b = P[i], P[(i + 1) % 3]
            ina, inb = a[2] >= near, b[2] >= near
            if ina:
                poly.append(a)
            if ina != inb:
                poly.append(a + (near - a[2]) / (b[2] - a[2]) * (b - a))
        for i in range(1, len(poly) - 1):
            tv.append(np.array([[poly[0], poly[i], poly[i + 1]]]))
            tcol.append(shade[k][None])
            tid.append(np.array([tri_obj[k]]))
    V, shade, tri_obj = np.concatenate(tv), np.concatenate(tcol), np.concatenate(tid)

    SX = cx + f * V[:, :, 0] / V[:, :, 2]
    SY = cy - f * V[:, :, 1] / V[:, :, 2]
    raster_tris(SX, SY, V[:, :, 2], True, zbuf, [(cbuf, shade), (ibuf, tri_obj)])

    # sky + fog
    ys, xs = np.mgrid[0:h, 0:w]
    rx = (xs + 0.5 - cx) / f
    ry = -(ys + 0.5 - cy) / f
    dirs = F[None, None, :] + rx[..., None] * Rt[None, None, :] + ry[..., None] * U[None, None, :]
    rl = np.linalg.norm(dirs, axis=-1)
    dz = dirs[..., 2] / rl
    fog_col = np.array(env["fog_color"], float)
    zen = fog_col * np.array([0.70, 0.80, 0.95])
    tt = np.clip(dz / 0.5, 0, 1)[..., None]
    sky = (fog_col * (1 - tt) + zen * tt) * env.get("sky_intensity", 1.0)
    hit = np.isfinite(zbuf)
    dist = np.where(hit, zbuf * rl, 0.0)
    dens = env["fog_density"] / 1000.0
    fall = env["fog_height_falloff"] / 1000.0
    base = dens * math.exp(-fall * C[2])
    kd = fall * dz * dist
    integ = np.where(np.abs(kd) > 1e-4, (1 - np.exp(-np.clip(kd, -50, 50))) / np.where(np.abs(kd) > 1e-4, kd, 1), 1.0)
    od = base * dist * integ
    fogf = (1 - np.exp(-od))[..., None]
    vis = np.ones((h, w), bool)
    if shadows and hit.any():
        # shadow-map focus = where the view axis meets the ground (the yard), 80 m radius
        t_g = -C[2] / F[2] if F[2] < -1e-3 else 3000.0
        focus = C + F * min(t_g, 20000.0)
        lit = shadow_map(T, sun_fwd, focus, 8000.0)
        P = C[None, :] + dirs[hit] * zbuf[hit][:, None]
        vis[hit] = lit(P)
    surf = cbuf[..., :3] * (amb + cbuf[..., 3:] * vis[..., None])
    img = np.where(hit[..., None], surf * (1 - fogf) + fog_col * fogf, sky)
    out = (to_srgb(img) * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(out, "RGB")
    if ss > 1:
        im = im.resize((W, H), Image.Resampling.BOX)
    if ss > 1:
        ibuf = ibuf[ss // 2::ss, ss // 2::ss]
    return im, len(T), time.time() - t0, ibuf


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("area")
    ap.add_argument("--cam", default="refcam")
    ap.add_argument("--out", default="preview.png")
    ap.add_argument("--w", type=int, default=1344)
    ap.add_argument("--h", type=int, default=756)
    ap.add_argument("--ss", type=int, default=2, help="supersampling factor (anti-aliasing)")
    ap.add_argument("--no-shadows", action="store_true")
    ap.add_argument("--probe", nargs="*", default=[], metavar="X,Y", help="print the object visible at these output pixels")
    a = ap.parse_args(argv)
    with open(a.area, encoding="utf-8") as fh:
        area = json.load(fh)
    if a.cam not in area.get("cameras", {}):
        sys.exit(f"camera '{a.cam}' not in {list(area.get('cameras', {}))}")
    im, ntri, dt, ids = render(area, area["cameras"][a.cam], a.w, a.h, a.ss, not a.no_shadows)
    im.save(a.out)
    for pr in a.probe:
        x, y = (int(v) for v in pr.split(","))
        oi = ids[y, x]
        o = area["objects"][oi] if oi >= 0 else None
        print(f"probe ({x},{y}): " + (f"{o.get('name', '<unnamed>')} {o['shape']} mat={o['mat']} pos={o['pos']} size={o['size']}" if o else "sky"))
    print(f"preview_area: {len(area['objects'])} objects, {ntri} tris -> {a.out} ({a.w}x{a.h}, ss{a.ss}) in {dt:.1f}s")


if __name__ == "__main__":
    main()
