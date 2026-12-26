"""Shapes made of boxes: chains, tapering spikes, limbs with fibres."""

import math
import random

import numpy as np

from .kit import align_y, norm

R = random.Random(613)


def j(a):
    return R.uniform(-a, a)


def chain(
    m,
    bone,
    pts,
    radii,
    mat='bark',
    aspect=1.0,
    hint=(0, 0, 1),
    roll=0.0,
    over=0.35,
    t=(0, 1),
    seed=None,
    jit=0.0,
    **kw,
):
    pts = [np.array(p, float) for p in pts]
    L = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
    tot = sum(L)
    s = 0
    seed = R.randrange(1, 9999) if seed is None else seed
    for i, l in enumerate(L):
        d = (pts[i + 1] - pts[i]) / l
        r0, r1 = radii[i], radii[i + 1]
        r = (r0 + r1) / 2
        e = over * r
        c = (pts[i] + pts[i + 1]) / 2
        m.box(
            bone,
            c,
            (2 * r, l + 2 * e, 2 * r * aspect),
            align_y(d, roll + (j(jit) if jit else 0), hint),
            mat,
            seed=seed,
            s0=s,
            t=(t[0] + (t[1] - t[0]) * s / tot, t[0] + (t[1] - t[0]) * (s + l) / tot),
            **kw,
        )
        s += l


def curve(p, d, length, bend=(0, 0, 0), n=3):
    p = np.array(p, float)
    d = norm(d)
    out = [p]
    for i in range(n):
        d = norm(d + np.array(bend, float) / n)
        out.append(out[-1] + d * length / n)
    return out


def taper(r0, r1, n, pw=1.0):
    return [r0 + (r1 - r0) * (i / n) ** pw for i in range(n + 1)]


def spike(m, bone, pts, radii, mat, t, **kw):
    chain(m, bone, pts, radii, mat, t=t, **kw)
    a, b = np.array(pts[-2], float), np.array(pts[-1], float)
    d = b - a
    l = np.linalg.norm(d)
    chain(
        m,
        bone,
        [b - d * 0.12, b + d / l * min(1.5, l * 0.55)],
        [radii[-1] * 0.62, 0.13],
        mat,
        t=(t[1], t[1]),
        over=0,
        jit=20,
    )


def thorn(m, bone, p, d, length, r0=0.7, bend=(0, 0, 0), n=3, mat='branch', r1=0.24):
    spike(m, bone, curve(p, d, length * 0.9, bend, n), taper(r0, r1, n), mat, (0.1, 1), jit=20, over=0.2)


def limb(m, bone, length, prof, mat='bark', ox=0, oz=0, top=0.0):
    """Stacked, slightly twisted core segments. prof: (t, half width, half depth, dx, dz)."""
    sd = R.randrange(1, 9999)
    for (t0, w0, d0, x0, z0), (t1, w1, d1, x1, z1) in zip(prof, prof[1:]):
        a, b = np.array([ox + x0, top - t0 * length, oz + z0]), np.array(
            [ox + x1, top - t1 * length, oz + z1]
        )
        l = np.linalg.norm(b - a)
        m.box(
            bone,
            (a + b) / 2,
            (w0 + w1, l + 0.7, d0 + d1),
            align_y(b - a, j(9)),
            mat,
            seed=sd,
            s0=t0 * length,
            name='core',
            lv=-0.20,
        )


def fibres(
    m,
    bone,
    length,
    prof,
    n,
    r=0.55,
    mat='bark',
    twist=50,
    segs=3,
    t0=0.04,
    t1=0.96,
    ox=0,
    oz=0,
    top=0.0,
    phase=0,
    sink=0.35,
):
    T = [p[0] for p in prof]
    f = lambda t, k: float(np.interp(t, T, [p[k] for p in prof]))
    for i in range(n):
        a0 = phase + 360 * i / n + j(16)
        tw = twist * (0.6 + R.random() * 0.8) * (1 if R.random() < 0.72 else -1)
        u0 = t0 + R.random() * 0.10
        u1 = t1 - R.random() * 0.12
        pts = []
        for k in range(segs + 1):
            t = u0 + (u1 - u0) * k / segs
            a = math.radians(a0 + tw * k / segs)
            w, d = f(t, 1) - sink * r, f(t, 2) - sink * r
            pts.append((ox + f(t, 3) + math.sin(a) * w, top - t * length, oz + f(t, 4) + math.cos(a) * d))
        rr = r * (0.8 + R.random() * 0.5)
        mid = np.array(pts[len(pts) // 2])
        hint = (mid[0] - ox, 0, mid[2] - oz)
        chain(
            m,
            bone,
            pts,
            taper(rr, rr * 0.72, segs),
            mat if isinstance(mat, str) else R.choice(mat),
            hint=hint,
            aspect=0.9,
            t=(0, 0.30),
            lv=0.07 + j(0.05),
        )
