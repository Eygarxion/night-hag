"""Decides where the elbows go.

A wrist can be reached with the elbow anywhere on a circle. This tries the whole circle in every frame and takes the
path that keeps the wrist inside what a joint can do, stays out of the body and the furniture, and moves the least.
"""

import math

import numpy as np

from .kit import norm, rot

TRIES = 90
# from palm away from the shoulder (0) to palm towards it (180)
REST_TURN, TURN = 90, 90
FLEX, SIDEWAYS = 70, 34


def capsule(P, a, b, r):
    """How deep the points P (..., 3) are inside a capsule."""
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-6), 0, 1)
    return np.maximum(0, r - np.linalg.norm(P - a - t[..., None] * ab, axis=-1))


def block(P, c, half, turn, r):
    """The same for a box turned about y."""
    d = (P - c) @ turn
    return np.maximum(0, (half + r - np.abs(d)).min(-1))


def costs(rig, c, n, sd, blocks, ground):
    out, W = {}, {}
    rig.body(c, out, W)
    a = c['hand_' + n]
    bones = rig.m.bones
    S = (W['clav_' + n] @ np.append(bones['arm_' + n].pivot, 1))[:3]
    H, wrist = rot(*a['rot']), np.array(a['wrist'], float)
    k = a.get('size') or np.linalg.norm(W['clav_' + n][:3, 0])
    l1, l2 = rig.upper * k, rig.lower * k
    D = wrist - S
    d = np.linalg.norm(D)
    D = D / d
    d = min(max(d, abs(l1 - l2) + 0.05), (l1 + l2) * 0.9985)
    ca = np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    e1 = norm(np.cross(D, (0.31, 0.87, 0.38)))
    e2 = np.cross(D, e1)
    w = np.arange(TRIES) * 2 * math.pi / TRIES
    pole = np.cos(w)[:, None] * e1 + np.sin(w)[:, None] * e2
    U = D * ca + pole * math.sqrt(1 - ca * ca)
    E = S + U * l1
    L = S + D * d - E
    L /= np.linalg.norm(L, axis=1)[:, None]

    # the hand as seen from the forearm
    f = L @ H
    flex, side = np.degrees(np.arctan2(-f[:, 2], -f[:, 1])), np.degrees(np.arctan2(f[:, 0], -f[:, 1]))
    cost = 9 * np.maximum(0, (flex / FLEX) ** 2 + (side / SIDEWAYS) ** 2 - 1) + 0.4 * (flex / FLEX) ** 2
    x = np.cross(pole, D)
    z = np.cross(x, -L)
    # turn of the hand about the forearm, measured where the hand is swung back into line
    axis = np.cross(-H[:, 1], L)
    s, co = np.linalg.norm(axis, axis=1), L @ -H[:, 1]
    axis /= np.maximum(s, 1e-6)[:, None]
    hz = H[:, 2] * co[:, None] + np.cross(axis, H[:, 2]) * s[:, None]
    hz += axis * (axis @ H[:, 2])[:, None] * (1 - co)[:, None]
    turn = -np.degrees(np.arctan2(np.einsum('ij,ij->i', np.cross(z, hz), L), np.einsum('ij,ij->i', z, hz)))
    off = (turn * sd + REST_TURN + 180) % 360 - 180
    cost += 6 * np.maximum(0, np.abs(off) / TURN - 1) ** 2 * 4 + 0.5 * (off / TURN) ** 2

    # the arm itself
    t = np.array([0.45, 0.7, 0.92])[None, :, None]
    P = np.concatenate([S + U[:, None] * l1 * t, E[:, None] + L[:, None] * l2 * (t - 0.1)], 1)
    r = np.array([1.5, 1.2, 1.1, 1.05, 1.0, 1.0]) * k
    deep = np.zeros(P.shape[:2])
    for bone, p, q, rad in rig.m.bodies:
        if bone.startswith(('arm_', 'forearm_', 'hand_', 'thigh', 'shin')):
            continue
        m = W[bone]
        g = np.linalg.norm(m[:3, 0])
        p, q = (m[:3, :3] @ (bones[bone].pivot + v) + m[:3, 3] for v in (p, q))
        deep += capsule(P, p, q, rad * g * (0.72 if bone == 'chest' else 1.05) + r)
    for b in blocks:
        deep += block(P, *b, r[None, :, None])
    deep += np.maximum(0, ground + r - P[..., 1])
    cost += 4 * (deep**2).sum(1)
    # shoulders do not reach far behind the back or through the chest
    if k > 0.99 and np.linalg.norm(W['chest'][:3, 0]) > 0.99:
        u = U @ W['chest'][:3, :3]
        cost += 8 * np.maximum(0, u[:, 2] - 0.55) ** 2 + 8 * np.maximum(0, -0.15 - u[:, 0] * sd) ** 2
    if 'pole' in a:
        cost += a.get('want', 0.6) * (1 - pole @ norm(a['pole']))
    return cost, E, pole


def solve(rig, frames, n, blocks=(), ground=0.0, loop=False, start=None, end=None, move=0.10, soft=2.0):
    """Returns the pole for every frame and the elbow at both ends, so the next clip can go on from there."""
    sd = 1 if n == 'R' else -1
    N = len(frames)
    data = [costs(rig, c, n, sd, blocks, ground) for c in frames]
    if loop:
        data = data[:-1] * 3
    cost = np.array([d[0] for d in data])
    E = np.array([d[1] for d in data])
    if start is not None:
        cost[0] += 50 * ((E[0] - start) ** 2).sum(1)
    if end is not None:
        cost[-1] += 50 * ((E[-1] - end) ** 2).sum(1)
    best, back = cost[0], []
    for i in range(1, len(cost)):
        d = ((E[i][:, None] - E[i - 1][None]) ** 2).sum(-1)
        way = best[None] + move * d + 0.02 * d * d
        k = way.argmin(1)
        back.append(k)
        best = way[np.arange(TRIES), k] + cost[i]
    k = int(best.argmin())
    path = [k]
    for b in back[::-1]:
        k = int(b[k])
        path.append(k)
    path = path[::-1]
    poles = np.array([data[i][2][k] for i, k in enumerate(path)])
    # take out the steps between the tries
    x = np.arange(-6, 7)
    g = np.exp(-(x**2) / (2 * soft * soft))
    pad = np.concatenate([poles[:1].repeat(6, 0), poles, poles[-1:].repeat(6, 0)])
    poles = np.stack([(pad[i : i + 13] * g[:, None]).sum(0) for i in range(len(poles))])
    if loop:
        poles = poles[N - 1 : 2 * N - 1]
        path = path[N - 1 : 2 * N - 1]
        data = data[N - 1 : 2 * N - 1]
        poles[-1] = poles[0]
    ends = [data[i][1][path[i]] for i in (0, -1)]
    return poles, ends, np.array([data[i][0][path[i]] for i in range(len(path))])
