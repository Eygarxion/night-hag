"""What the animations are written with: hands, feet, faces, and mixing whole poses over time."""

import math

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

from kit.anim import S, ease, loop_shake, shake
from kit.kit import align_y, euler, norm, rot

V = np.array
UP = V([0, 1.0, 0])


def towards(fingers, palm):
    return tuple(euler(align_y(norm(fingers), 0, palm)))


def hand(wrist, fingers, palm, pole=None, want=0.6):
    """pole is where the elbow would like to be, want how much that counts."""
    h = {'wrist': tuple(wrist), 'rot': towards(fingers, palm), 'want': want}
    if pole is not None:
        h['pole'] = tuple(norm(pole))
    return h


def flat(a, b, spread=1.0, thumb=0.0):
    return {'flat': (a, b), 'spread': spread, 'thumb': thumb}


def foot(s, x, z, y=0.0, pitch=0.0, turn=6.0, out=0.3):
    return {'at': (s * x, 0.55 + y, z), 'rot': (pitch, turn, 0), 'pole': (s * out, 0, -1)}


def lerp(a, b, k):
    return tuple(V(a, float) * (1 - k) + V(b, float) * k)


def slerp(a, b, k):
    r = Rotation.from_matrix([rot(*a), rot(*b)])
    return tuple(euler(Slerp([0, 1], r)([k]).as_matrix()[0]))


def mix(a, b, k):
    """Between two poses. Poses are dicts of vectors, numbers and more dicts."""
    if k <= 0 or k >= 1 or a is b:
        return {n: dict(v) if isinstance(v, dict) else v for n, v in (b if k >= 1 else a).items()}
    out = {}
    for n in set(a) | set(b):
        x, y = a.get(n), b.get(n)
        if x is None or y is None:
            out[n] = y if x is None else x
            continue
        if isinstance(x, dict):
            out[n] = mix(x, y, k)
        elif n == 'rot':
            out[n] = slerp(x, y, k)
        elif np.isscalar(x):
            out[n] = x * (1 - k) + y * k
        else:
            out[n] = lerp(x, y, k)
    return out


def play(keys, t, soft=0.05):
    """Straight from key to key, then blurred over time by about `soft` seconds: nothing starts or stops with a jerk."""

    def raw(t):
        if t <= keys[0][0]:
            return keys[0][1]
        for (a, x), (b, y) in zip(keys, keys[1:]):
            if t <= b:
                return mix(x, y, (t - a) / (b - a))
        return keys[-1][1]

    if not soft:
        return mix(raw(t), {}, 0)
    # leave out samples beyond the ends, but keep it symmetrical so the first and last key are hit exactly
    reach = min(2.0 * soft, max(t - keys[0][0], 0), max(keys[-1][0] - t, 0))
    if reach < 1e-4:
        return mix(raw(t), {}, 0)
    out, total = None, 0.0
    for i in range(-4, 5):
        w = math.exp(-((i / 2.0) ** 2) / 2)
        total += w
        p = raw(t + reach * i / 4)
        out = p if out is None else mix(out, p, w / total)
    return mix(out, {}, 0)


def add(c, bone, r):
    c[bone] = tuple(V(c.get(bone, (0, 0, 0)), float) + V(r, float))


def nudge(c, n, d):
    h = dict(c['hand_' + n])
    h['wrist'] = tuple(V(h['wrist'], float) + V(d, float))
    c['hand_' + n] = h


def mouth(c, angle):
    c['jaw'] = (-angle, 0, 0)
    c['cheek'] = (-angle * 0.5, 0, 0)


def hips(p, pitch=0.0, yaw=0.0, roll=0.0):
    """p: where the hips are, not how far they moved."""
    return {'p': tuple(V(p, float) - (0, 15.5, 0)), 'r': (pitch, yaw, roll)}


def bend(c, spine, chest, twist=0.0):
    """Curls the back: the same angle in both lower joints, another one in the chest. Negative is forward."""
    c['spine1'] = c['spine2'] = (spine, twist, 0)
    c['chest'] = (chest, twist, 0)


def breathe(c, t, rate=0.4, a=1.0):
    b = math.sin(2 * math.pi * rate * t) * a
    add(c, 'chest', (1.5 * b, 0, 0))
    add(c, 'neck1', (-1.2 * b, 0, 0))
    add(c, 'clav_L', (0, 0, -2 * b))
    add(c, 'clav_R', (0, 0, 2 * b))
    return c


def stand():
    c = {'hips': {'p': (0, 0, 0), 'r': (0, 0, 0)}}
    c['hand_L'] = hand((-8.6, 8.6, -5.0), (-0.05, -1, -0.12), (0.55, 0, 0.8), (-0.7, 0, 0.8))
    c['hand_R'] = hand((8.0, 9.4, -7.0), (0.05, -1, -0.12), (-0.55, 0, 0.8), (0.7, 0, 0.8))
    for n in 'LR':
        c['fingers_' + n] = flat(-8, -26)
        c['clav_' + n] = (0, 0, 0)
    c['foot_L'] = foot(-1, 3.0, -3.6)
    c['foot_R'] = foot(1, 3.2, -0.2)
    for b in ('spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'cheek', 'tongue1'):
        c[b] = (0, 0, 0)
    return c
