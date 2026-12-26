"""Hair and cloth: chains of bones. This swings them for previews and finds out how they lie at rest."""

import ctypes

import numpy as np

from .kit import _f, _i, _lib, euler, norm

UP = np.array([0, 1.0, 0])


class Strand:
    """count pieces of the given length hanging down from root. out is the side that faces away from the body."""

    def __init__(
        s, name, parent, root, out, length, count, radius=0.45, bend=0.03, start=(0, -1, 0), turn=230
    ):
        s.name, s.parent = name, parent
        s.root, s.out, s.start = np.array(root, float), norm(out), norm(start)
        s.length, s.count, s.radius, s.bend = length, count, radius, bend
        s.fold = min(80, turn / count)  # how far two pieces may bend against each other
        s.bones = [f'{name}_{i}' for i in range(count)]


def add(m, strand):
    parent = strand.parent
    for i, b in enumerate(strand.bones):
        m.bone(b, parent, strand.root - UP * strand.length * i)
        parent = b
    m.strands.append(strand)
    return strand


def frame(y, z):
    z = norm(z - y * (z @ y))
    return np.stack([np.cross(y, z), y, z], 1)


class Sim:
    """Runs the chains of a model through a sequence of poses."""

    GRAVITY, DRAG, ALONG, FAST, STEP = 300.0, 0.16, 0.7, 70.0, 1 / 120

    def __init__(s, m, boxes=(), ground=0.0):
        s.m, s.ground = m, ground
        s.first, s.num, k = [], [], 0
        for h in m.strands:
            s.first.append(k)
            s.num.append(h.count)
            k += h.count + 1
        s.first, s.num = np.array(s.first, np.int32), np.array(s.num, np.int32)
        s.len = np.zeros(k, np.float32)
        for h, a in zip(m.strands, s.first):
            s.len[a : a + h.count] = h.length
        s.rad = np.array([h.radius for h in m.strands], np.float32)
        s.bend = np.array([h.bend for h in m.strands], np.float32)
        s.fold = np.array([np.cos(np.radians(h.fold)) for h in m.strands], np.float32)
        s.box = np.array(boxes, np.float32).reshape(-1, 8)
        s.P = s.Q = s.last = None
        s.local = [frame(UP, h.out) for h in m.strands]

    def inputs(s, M):
        root = np.array([M[h.parent][:3, :3] @ h.root + M[h.parent][:3, 3] for h in s.m.strands], np.float32)
        way = np.array([norm(M[h.parent][:3, :3] @ h.start) for h in s.m.strands], np.float32)
        caps = []
        for bone, a, b, r in s.m.bodies:
            q = M[bone]
            k = np.linalg.norm(q[:3, 0])
            p = s.m.bones[bone].pivot
            arm = -1 if bone.startswith(('arm_', 'forearm_', 'hand_')) else 1
            caps.append([*(q[:3, :3] @ (p + a) + q[:3, 3]), *(q[:3, :3] @ (p + b) + q[:3, 3]), r * k * arm])
        return root, way, np.array(caps, np.float32).reshape(-1, 7)

    def step(s, M, dt):
        """Moves on to the pose M (bone -> matrix) and fills in the matrices of the strands."""
        now = s.inputs(M)
        if s.P is None:
            s.P = np.zeros((len(s.len), 3), np.float32)
            for h, a, p in zip(s.m.strands, s.first, now[0]):
                for i in range(h.count + 1):
                    s.P[a + i] = p - UP * h.length * i
            s.Q, s.last = s.P.copy(), now
            for _ in range(5):
                s.step(M, 0.5)
        n = max(1, round(dt / s.STEP))
        old = s.last
        k = np.array([np.linalg.norm(M[h.parent][:3, 0]) for h in s.m.strands], np.float32)
        length = s.len * np.repeat(k, s.num + 1)
        _lib.strands(
            n,
            ctypes.c_float(dt / n),
            ctypes.c_float(s.GRAVITY),
            ctypes.c_float(s.DRAG),
            ctypes.c_float(s.ALONG),
            ctypes.c_float(s.FAST),
            len(s.first),
            _i(s.first),
            _i(s.num),
            _f(s.P),
            _f(s.Q),
            _f(length),
            _f(s.rad),
            _f(s.bend),
            _f(s.fold),
            _f(old[0]),
            _f(now[0]),
            _f(old[1]),
            _f(now[1]),
            len(now[2]),
            _f(old[2]),
            _f(now[2]),
            len(s.box),
            _f(s.box),
            ctypes.c_float(s.ground),
        )
        s.last = now
        return s.fill(M)

    def fill(s, M):
        for h, a, local in zip(s.m.strands, s.first, s.local):
            p = s.P[a : a + h.count + 1].astype(float)
            q = M[h.parent][:3, :3]
            k = np.linalg.norm(q[:, 0])
            z = q @ h.out / k
            for i, b in enumerate(h.bones):
                y = norm(p[i] - p[i + 1])
                r = frame(y, z)
                z = r[:, 2]
                w = np.eye(4)
                w[:3, :3] = r @ local.T * k
                w[:3, 3] = p[i] - w[:3, :3] @ s.m.bones[b].pivot
                M[b] = w
        return M


def settle(m):
    """Lets everything come to rest around the standing model and stores that as the pose the model is built in."""
    M = Sim(m, ground=-99).step(m.matrices(), 0.5)
    for h in m.strands:
        parent = h.parent
        for b in h.bones:
            m.bones[b].rot = euler(M[parent][:3, :3].T @ M[b][:3, :3])
            parent = b


def record(m, clip, boxes=(), sim=None, tol=9.0):
    """Blockbench has no physics, so the project gets the swinging as keyframes. The game does not use them."""
    from .anim import reduce_keys, unwrap

    sim = sim or Sim(m, boxes)
    dt = clip.length / (len(clip.poses) - 1)
    seen = {b: [] for h in m.strands for b in h.bones}
    prev = {}
    for i, pose in enumerate(clip.poses):
        M = sim.step(m.matrices(pose), dt if i else 1e-4)
        for h in m.strands:
            parent = h.parent
            for b in h.bones:
                r = M[parent][:3, :3].T @ M[b][:3, :3]
                e = unwrap(euler(r / np.cbrt(np.linalg.det(r))), prev.get(b, m.bones[b].rot))
                prev[b] = e
                seen[b].append(e - m.bones[b].rot)
                parent = b
    ts = np.array(clip.ts)
    clip.swinging = {}
    for b, v in seen.items():
        v = np.array(v)
        if np.abs(v).max() < tol:
            continue
        clip.swinging[b] = {'r': [(ts[k], v[k]) for k in reduce_keys(ts, v, tol)]}
    return sim
