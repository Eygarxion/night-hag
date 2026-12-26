"""Animation authoring: spline channels, a control rig with IK, baking to sparse keyframes, exporters."""

import math, numpy as np
from scipy.spatial.transform import Rotation
from . import elbows, kit
from .kit import rot, euler, norm


# channels
class K:
    """Keyframed channel, K([(t, value), ...]), with cubic easing. With a period the keys repeat."""

    def __init__(s, keys, period=None, tension=0.0):
        s.t = np.array([k[0] for k in keys], float)
        s.v = np.array([np.atleast_1d(np.array(k[1], float)) for k in keys])
        s.p = period
        s.c = 1 - tension
        if period:
            s.t = np.concatenate([s.t - period, s.t, s.t + period])
            s.v = np.concatenate([s.v] * 3)
        n = len(s.t)
        d = np.zeros_like(s.v)
        for i in range(n):
            a, b = max(i - 1, 0), min(i + 1, n - 1)
            if b == a or (not period and i in (0, n - 1)):
                continue
            sl = (s.v[b] - s.v[a]) / (s.t[b] - s.t[a])
            l = (s.v[i] - s.v[a]) / max(s.t[i] - s.t[a], 1e-9)
            r = (s.v[b] - s.v[i]) / max(s.t[b] - s.t[i], 1e-9)
            lim = 3 * np.minimum(np.abs(l), np.abs(r))
            d[i] = np.where(l * r <= 0, 0, np.clip(sl, -lim, lim)) * s.c  # monotone: no overshoot
        s.d = d

    def __call__(s, t):
        if s.p:
            t = t % s.p
        t = min(max(t, s.t[0]), s.t[-1])
        i = int(np.searchsorted(s.t, t, 'right')) - 1
        i = min(max(i, 0), len(s.t) - 2)
        h = s.t[i + 1] - s.t[i]
        u = (t - s.t[i]) / h
        u2, u3 = u * u, u * u * u
        r = (
            (2 * u3 - 3 * u2 + 1) * s.v[i]
            + (u3 - 2 * u2 + u) * h * s.d[i]
            + (-2 * u3 + 3 * u2) * s.v[i + 1]
            + (u3 - u2) * h * s.d[i + 1]
        )
        return float(r[0]) if len(r) == 1 else r


def S(u, a=1.0, ph=0.0, n=1):
    return a * math.sin(2 * math.pi * (n * u + ph))


def ease(a, b, x):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def shake(t, f, seed=0):
    x = t * f
    i = math.floor(x)
    g = x - i
    g = g * g * (3 - 2 * g)
    h = lambda n: (math.sin((n + seed * 57.31) * 127.1 + seed * 311.7) * 43758.5453) % 1 * 2 - 1
    return h(i) * (1 - g) + h(i + 1) * g


def loop_shake(u, n, seed=0):
    x = (u % 1) * n
    i = math.floor(x)
    g = x - i
    g = g * g * (3 - 2 * g)
    h = lambda k: (math.sin(((k % n) + seed * 57.31) * 127.1 + seed * 311.7) * 43758.5453) % 1 * 2 - 1
    return h(i) * (1 - g) + h(i + 1) * g


# rig
class Rig:
    FK = ('spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'cheek', 'tongue1')

    def __init__(s, m):
        s.m = m
        s.rest = m.matrices()
        s.R0 = {n: rot(*m.bones[n].rot) for n in m.order}
        s.rest_foot = {n: s.rest['foot_' + n][:3, :3].copy() for n in 'LR'}
        s.ball = {n: m.bones['toes_' + n].pivot - m.bones['foot_' + n].pivot for n in 'LR'}
        s.rest_ball = {n: (s.rest['foot_' + n] @ np.append(m.bones['toes_' + n].pivot, 1))[:3] for n in 'LR'}
        s.rest_hand = {n: s.rest['hand_' + n][:3, :3].copy() for n in 'LR'}
        s.upper = np.linalg.norm(m.bones['forearm_R'].pivot - m.bones['arm_R'].pivot)
        s.lower = np.linalg.norm(m.bones['hand_R'].pivot - m.bones['forearm_R'].pivot)

    def place(s, out, W, n):
        b = s.m.bones[n]
        o = out.get(n, {})
        L = kit.mat4(o.get('R', s.R0[n]), b.pivot + np.asarray(o.get('p', (0, 0, 0)), float))
        if 's' in o:
            L = L @ np.diag([*np.broadcast_to(np.asarray(o['s'], float), 3), 1.0])
        L = L @ kit.mat4(t=-b.pivot)
        W[n] = W[b.parent] @ L if b.parent else L
        return W[n]

    def matrices(s, out):
        W = {}
        for n in s.m.order:
            s.place(out, W, n)
        return W

    def solve(s, c, poles=None):
        """c: control values. Returns bone -> dict(R=local rotation matrix, p=offset, s=scale)."""
        out, W = {}, {}
        s.body(c, out, W)
        for sd, n in ((1, 'R'), (-1, 'L')):
            s.arm(c, out, W, sd, n, poles and poles[n])
            s.leg(c, out, W, sd, n)
        for b, v in c.get('extra', {}).items():
            out[b] = {'R': rot(*v) @ s.R0[b]}
        if 'camera' in c:
            out['camera'] = {'R': rot(*c['camera'][:3]), 'p': np.asarray(c['camera'][3:], float)}
        for b in ('victim', 'victim_outside'):
            if b in c:
                out[b] = {'R': rot(*c[b]['r']), 'p': np.asarray(c[b]['p'], float)}
        return out

    def turned(s, c):
        """Only single joints, for clips that are added on top of others."""
        return {b: {'R': rot(*v) @ s.R0[b]} for b, v in c.items()}

    def body(s, c, out, W):
        for n in ('root', 'hips'):
            o = {}
            if n in c:
                v = c[n]
                o['R'] = rot(*v.get('r', (0, 0, 0))) @ s.R0[n]
                o['p'] = np.asarray(v.get('p', (0, 0, 0)), float)
                if 's' in v:
                    o['s'] = v['s']
            out[n] = o
            s.place(out, W, n)
        for n in s.FK:
            v = c.get(n)
            if isinstance(v, dict):
                out[n] = {
                    'R': rot(*v.get('r', (0, 0, 0))) @ s.R0[n],
                    **{k: v[k] for k in ('p', 's') if k in v},
                }
            elif v is not None:
                out[n] = {'R': rot(*v) @ s.R0[n]}
            s.place(out, W, n)
        if c.get('look', {}).get('w', 1) > 0 and 'look' in c:
            s.look(out, W, **c['look'])
        for n in 'RL':
            v = c.get('clav_' + n)
            out['clav_' + n] = {'R': rot(*v) @ s.R0['clav_' + n]} if v is not None else {}
            s.place(out, W, 'clav_' + n)

    def look(s, out, W, at, roll=0.0, turn=(0, 0), w=1.0):
        """Turns neck and head until the face points at a place. turn: pitch and yaw to look past it."""
        turned = lambda n: W[n][:3, :3] / np.linalg.norm(W[n][:3, 0])
        chest = turned('chest')
        free = {n: turned(n) for n in ('neck1', 'neck2', 'head')}
        eyes = s.m.bones['head'].pivot + (0, 4.5, -5)
        for _ in range(4):
            z = norm((W['head'] @ np.append(eyes, 1))[:3] - at)
            x = norm(np.cross((0, 1, 0), z))
            face = (
                np.stack([x, np.cross(z, x), z], 1)
                @ rot(0, turn[1], 0)
                @ rot(turn[0], 0, 0)
                @ rot(0, 0, roll)
            )
            parent = chest
            for n, k in (('neck1', 0.35), ('neck2', 0.7), ('head', 1.0)):
                want = turn_to(free[n], turn_to(chest, face, k), w)
                out[n] = {**out.get(n, {}), 'R': parent.T @ want}
                s.place(out, W, n)
                parent = want
        for n in ('jaw', 'cheek', 'tongue1'):
            s.place(out, W, n)

    def arm(s, c, out, W, sd, n, pole):
        a = c['hand_' + n]
        H = rot(*a['rot'])
        parent = W['clav_' + n]
        size = a.get('size')
        u, l, lw = kit.two_bone(
            s.m,
            parent,
            'arm_' + n,
            'forearm_' + n,
            'hand_' + n,
            a['wrist'],
            a.get('pole', (sd * 0.75, 0, 0.8)) if pole is None else pole,
            size=size,
        )
        out['arm_' + n] = {'R': u}
        if size:
            out['arm_' + n]['s'] = size / np.linalg.norm(parent[:3, 0])
        # half of the turn of the hand happens in the forearm
        tw = 0.5 * twist(lw, H)
        out['forearm_' + n] = {'R': l @ rot(0, tw, 0)}
        out['hand_' + n] = {'R': rot(0, tw, 0).T @ lw.T @ H}
        for b in ('arm_', 'forearm_', 'hand_'):
            s.place(out, W, b + n)
        s.fingers(c.get('fingers_' + n, {}), out, W, sd, n)

    def fingers(s, f, out, W, sd, n):
        bones = s.m.bones
        a, b = f.get('flat', (0, -20))
        sp = f.get('spread', 1.0)
        tap = f.get('tap', (0, 0, 0, 0))
        floor = f.get('floor')
        for i in range(4):
            k = f'f{i+1}_{n}'
            r0, r1 = bones[k].rot, bones[k + 'b'].rot
            x, y = a + (-4, 3, 0, -5)[i] + 24 * tap[i], b + (-3, 2, 0, -4)[i]

            def bend(e):
                out[k] = {'R': rot(x + e, 0, r0[2] * sp)}
                out[k + 'b'] = {'R': rot(y + e * 0.4, 0, r1[2] * sp)}
                s.place(out, W, k)
                return (s.place(out, W, k + 'b') @ np.append(bones[k + 'b'].pivot - (0, 4.3, 0), 1))[1]

            bend(0)
            if floor is not None and f.get('rest', 1) > 0:
                # curl or stretch until the tip rests on the surface
                h = floor + f.get('lift', (0, 0, 0, 0))[i]
                best = min(np.linspace(-60, 60, 41), key=lambda e: abs(bend(e) - h) + abs(e) * 0.004)
                bend(best * f.get('rest', 1))
        t = f.get('thumb', 0)
        r0, r1 = bones['th_' + n].rot, bones['th_' + n + 'b'].rot
        out['th_' + n] = {'R': rot(r0[0] - t * 0.4, 0, r0[2] + sd * t * 0.8)}
        out['th_' + n + 'b'] = {'R': rot(r1[0] - t * 0.5, 0, r1[2] + sd * t * 0.3)}

    def leg(s, c, out, W, sd, n):
        """The target is the ball of the foot, pitch lifts the heel around it."""
        g = c.get('foot_' + n, {})
        r = g.get('rot', (0, 0, 0))
        F = rot(0, s_yaw(s.rest_foot[n]) + r[1] * sd, 0) @ rot(r[0], 0, r[2] * sd)
        bp = np.asarray(g.get('at', s.rest_ball[n]), float)
        ank = bp - F @ s.ball[n]
        pole = np.asarray(g.get('pole', (sd * 0.38, 0, -1)), float)
        if 'inside' in c.get('root', {}):
            # folded up small: the feet belong to the body, not to the floor
            q = W['root'][:3, :3]
            ank, pole = q @ ank + W['root'][:3, 3], q @ pole
            F = q / np.linalg.norm(q[:, 0]) @ F
        u, l, lw = kit.two_bone(s.m, W['hips'], 'thigh_' + n, 'shin_' + n, 'foot_' + n, ank, pole, True)
        out['thigh_' + n] = {'R': u}
        out['shin_' + n] = {'R': l}
        out['foot_' + n] = {'R': lw.T @ F}
        out['toes_' + n] = {'R': rot(g.get('toe', max(-r[0], 0) if r[0] < 0 else 0), 0, 0)}


def s_yaw(R):
    return math.degrees(math.atan2(R[0, 2], R[2, 2]))


def turn_to(a, b, k):
    """Part of the way from one orientation to another."""
    v = Rotation.from_matrix(a.T @ b).as_rotvec()
    return a @ Rotation.from_rotvec(v * k).as_matrix()


def twist(arm, H):
    """Degrees the hand is turned about the forearm (orientations in the world, both along -Y)."""
    q = Rotation.from_matrix(arm.T @ H).as_quat()
    return math.degrees(2 * math.atan2(q[1], q[3]) + math.pi) % 360 - 180


# clips
def unwrap(e, prev):
    if prev is None:
        return e
    best = None
    for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180])):
        c = prev + ((c - prev + 180) % 360 - 180)
        d = np.abs(c - prev).sum()
        if best is None or d < best[0]:
            best = (d, c)
    return best[1]


class Clip:
    def __init__(
        s, name, length, fn, loop=False, fps=30, events=(), bones=None, stride=None, additive=False, blocks=()
    ):
        s.name, s.length, s.fn, s.loop, s.fps = name, length, fn, loop, fps
        s.events, s.bones, s.stride, s.additive, s.blocks = list(events), bones, stride, additive, blocks
        s.swinging = {}

    def bake(s, rig, start=None, end=None, tol=0.12, ptol=0.02):
        """start, end: where the elbows have to be, as in the clips before and after this one."""
        m = rig.m
        n = max(2, int(round(s.length * s.fps)))
        s.ts = ts = [s.length * i / n for i in range(n + 1)]
        controls = [s.fn(0 if s.loop and i == n else t) for i, t in enumerate(ts)]
        poles, s.first, s.last = {}, {}, {}
        if 'hand_R' in controls[0]:
            for sd in 'RL':
                poles[sd], (s.first[sd], s.last[sd]), _ = elbows.solve(
                    rig, controls, sd, s.blocks, loop=s.loop, start=start and start[sd], end=end and end[sd]
                )
        s.poses = []
        prev = {}
        for i, c in enumerate(controls):
            o = rig.solve(c, {sd: p[i] for sd, p in poles.items()}) if poles else rig.turned(c)
            P = {}
            for b in m.order:
                v = o.get(b, {})
                if s.bones and b not in s.bones:
                    continue
                e = unwrap(euler(v['R']) if 'R' in v else m.bones[b].rot.copy(), prev.get(b, m.bones[b].rot))
                prev[b] = e
                P[b] = {
                    'r': e - m.bones[b].rot,
                    'p': np.asarray(v.get('p', (0, 0, 0)), float),
                    's': np.broadcast_to(np.asarray(v.get('s', 1), float), 3),
                }
            s.poses.append(P)
        s.tracks = {}
        for b in m.order:
            if b not in s.poses[0]:
                continue
            tr = {}
            for ch, tl, d0 in (('r', tol, 0), ('p', ptol, 0), ('s', 0.002, 1)):
                v = np.array([p[b][ch] for p in s.poses])
                if np.abs(v - d0).max() < tl:
                    continue
                at = np.array(ts)
                if ch == 'r':
                    at, v = straight(at, v + m.bones[b].rot)
                    v = v - m.bones[b].rot
                tr[ch] = [(at[k], v[k]) for k in reduce_keys(at, v, tl)]
            if tr:
                s.tracks[b] = tr
        return s

    def pose_at(s, t):
        """Linear interpolation of the baked frames, like the game does."""
        x = (t % s.length if s.loop else min(max(t, 0), s.length)) / s.length * (len(s.poses) - 1)
        i = min(int(x), len(s.poses) - 2)
        f = x - i
        A, B = s.poses[i], s.poses[i + 1]
        return {b: {c: A[b][c] * (1 - f) + B[b][c] * f for c in 'rps'} for b in A}

    # Bedrock animation json; x and y signs are flipped on export
    def bedrock(s):
        R = lambda v: [round(float(x), 3) + 0.0 for x in v]
        o = {'animation_length': round(s.length, 4)}
        if s.loop:
            o = {'loop': True, **o}
        elif s.name in ('death',):
            o = {'loop': 'hold_on_last_frame', **o}
        B = {}
        for b, tr in s.tracks.items():
            q = {}
            for ch, nm in (('r', 'rotation'), ('p', 'position'), ('s', 'scale')):
                if ch not in tr:
                    continue
                f = (
                    (lambda v: (-v[0], -v[1], v[2]))
                    if ch == 'r'
                    else (lambda v: (-v[0], v[1], v[2])) if ch == 'p' else (lambda v: v)
                )
                q[nm] = {('%.4f' % t).rstrip('0').rstrip('.') if t else '0.0': R(f(v)) for t, v in tr[ch]}
            B[b] = q
        o['bones'] = B
        if s.events:
            o['timeline'] = {('%.4f' % t).rstrip('0').rstrip('.') if t else '0.0': [e] for t, e in s.events}
        return o

    def bbmodel(s, m, uid):
        an = {}
        for b, tr in {**s.tracks, **s.swinging}.items():
            kf = []
            for ch, nm in (('r', 'rotation'), ('p', 'position'), ('s', 'scale')):
                for t, v in tr.get(ch, ()):
                    v = (-v[0], -v[1], v[2]) if ch == 'r' else (-v[0], v[1], v[2]) if ch == 'p' else v
                    kf.append(
                        {
                            'channel': nm,
                            'data_points': [
                                {
                                    'x': str(round(float(v[0]), 3)),
                                    'y': str(round(float(v[1]), 3)),
                                    'z': str(round(float(v[2]), 3)),
                                }
                            ],
                            'uuid': uid('k', s.name, b, ch, t),
                            'time': round(t, 4),
                            'color': -1,
                            'interpolation': 'linear',
                        }
                    )
            an[uid('b', b)] = {'name': b, 'type': 'bone', 'keyframes': kf}
        return {
            'uuid': uid('a', s.name),
            'name': 'animation.%s.%s' % (m.name, s.name),
            'loop': 'loop' if s.loop else 'hold' if s.name == 'death' else 'once',
            'override': False,
            'length': round(s.length, 4),
            'snapping': 30,
            'selected': False,
            'anim_time_update': '',
            'blend_weight': '',
            'start_delay': '',
            'loop_delay': '',
            'animators': an,
        }


def straight(t, v, most=2.0):
    """The game goes straight from one set of angles to the next. Where that is a detour, put more keys in between."""
    ts, vs = [t[0]], [v[0]]
    for i in range(len(t) - 1):
        a, b = v[i], v[i + 1]
        half = turn_to(rot(*a), rot(*b), 0.5)
        off = np.degrees(np.arccos(np.clip((np.trace(half.T @ rot(*((a + b) / 2))) - 1) / 2, -1, 1)))
        if off > most:
            for k in range(1, 6):
                e = unwrap(euler(turn_to(rot(*a), rot(*b), k / 6)), vs[-1])
                ts.append(t[i] + (t[i + 1] - t[i]) * k / 6)
                vs.append(e)
        ts.append(t[i + 1])
        vs.append(b)
    return np.array(ts), np.array(vs)


def reduce_keys(t, v, tol):
    keep = {0, len(t) - 1}
    st = [(0, len(t) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2:
            continue
        u = ((t[a + 1 : b] - t[a]) / (t[b] - t[a]))[:, None]
        e = np.abs(v[a + 1 : b] - (v[a] * (1 - u) + v[b] * u)).max(1)
        k = int(e.argmax())
        if e[k] > tol:
            keep.add(a + 1 + k)
            st += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)
