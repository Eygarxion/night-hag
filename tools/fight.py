"""Moves for when she is out of the bed: standing, running, clawing, being hurt, stepping through the dark, dying."""

import math

from kit.anim import K, S, ease, loop_shake, shake
from poses import V, add, bend, breathe, flat, foot, hand, hips, mouth, play, stand

RUN_T, RUN_S = 0.60, 34.0
AHEAD = {'at': (0, 24, -60), 'roll': 0.0, 'turn': (0, 0), 'w': 1.0}


def idle(t):
    u = t / 4.0
    c = stand()
    c['hips'] = {'p': (S(u, 0.8), -1.6 + S(u, 0.3, 0.1, 2), S(u, 0.4, 0.2)), 'r': (-8, S(u, 3), S(u, 2, 0.1))}
    c['chest'] = (-4, S(u, 3, 0.2), 0)
    c['neck1'] = (8, 0, 0)
    # the head hangs to one side and jerks to the other
    tilt = 11 * (ease(0.30, 0.33, u) - ease(0.80, 0.83, u)) - 5
    c['look'] = {**AHEAD, 'roll': tilt, 'turn': (2 * loop_shake(u, 9, 3), 0)}
    mouth(c, 8 + 4 * S(u, 1, 0, 2) + 3 * loop_shake(u, 30, 2))
    for n, s, k in (('L', -1, 0), ('R', 1, 0.4)):
        c['hand_' + n] = hand(
            (s * 8.6 + S(u, 0.6, k), 11.4 + S(u, 0.7, k, 2), -9.5),
            (s * 0.10, -0.85, -0.52),
            (-s * 0.6, -0.4, 0.65),
            (s * 0.8, 0, 0.7),
        )
        c['fingers_' + n] = flat(
            4 + 8 * loop_shake(u, 18, 5 + k * 9), -28 + 9 * loop_shake(u, 16, 7 + k * 9), 1.45, -6
        )
    return breathe(c, t, 0.5)


def run_leg(u):
    d, h = 0.36, RUN_S * 0.36 / 2
    u %= 1
    if u < d:
        k = u / d
        return -1.5 - h + 2 * h * k, 0.0, 4 * (1 - ease(0, 0.2, k)) - 44 * ease(0.45, 1, k)
    k = (u - d) / (1 - d)
    v = K(
        [
            (0, (-1.5 + h, 0, -44)),
            (0.15, (7.2, 2.6, -70)),
            (0.38, (7.4, 6.4, -78)),
            (0.6, (-1.0, 6.6, -40)),
            (0.8, (-9.4, 4.0, -4)),
            (0.92, (-9.6, 1.4, 8)),
            (1, (-1.5 - h, 0, 4)),
        ]
    )(k)
    return v[0], max(0, v[1]), v[2]


def run(t):
    u = t / RUN_T
    c = stand()
    for n, s, k in (('L', -1, 0), ('R', 1, 0.5)):
        z, y, pitch = run_leg(u - k)
        c['foot_' + n] = foot(s, 2.6, z, y, pitch, -4, 0.25)
    b = math.cos(4 * math.pi * (u - 0.18))
    yaw, roll = S(u, 13, 0.32), S(u, 7, 0.08)
    c['hips'] = {'p': (S(u, -0.6, 0.08), -3.4 - 0.9 * b, 0.6), 'r': (-26 - 2 * b, yaw, -roll * 0.6)}
    c['spine1'] = (-4, -yaw * 0.4, roll * 0.4)
    c['spine2'] = (-4 - 2 * b, -yaw * 0.6, roll * 0.3)
    c['chest'] = (-2 - 3 * b, -yaw * 0.9, 0)
    c['look'] = {
        **AHEAD,
        'roll': S(u, 6, 0.4) + 5 * loop_shake(u, 6, 5),
        'turn': (3 * b, 3 * loop_shake(u, 7, 2)),
    }
    mouth(c, 26 + 8 * b)
    # both arms stretched out, grabbing in turn
    for n, s, k in (('L', -1, 0.5), ('R', 1, 0.0)):
        a = math.cos(2 * math.pi * (u - 0.06 - k))
        lift = math.cos(2 * math.pi * (u - 0.22 - k))
        c['hand_' + n] = hand(
            (s * (8.0 - 1.5 * a), 22.5 + 4 * lift, -21 - 4.5 * a),
            (-s * 0.1, 0.15 + 0.35 * lift, -1),
            (0, -1, 0.3),
            (s, -0.35, 0.5),
        )
        c['fingers_' + n] = flat(10 - 12 * a, -20 - 16 * a, 1.6, -10)
    return c


def claw(t, side):
    s, other = (1, 'L') if side == 'R' else (-1, 'R')
    a, wind, reach, hit, after = (idle(0) for _ in range(5))
    a['look']['roll'] = 0.0

    def twist(c, yaw, lean):
        bend(c, lean * 0.6, lean, yaw * s)

    twist(wind, -13, 3)
    wind['clav_' + side] = (0, 0, 16 * s)
    wind['hand_' + side] = hand((s * 12.5, 38, 1), (s * 0.25, 0.9, -0.1), (-s * 0.3, 0.1, -1), (s, -0.4, 0.5))
    wind['look']['roll'] = 14.0 * s
    twist(reach, 4, -8)
    reach['hand_' + side] = hand((s * 8, 34, -18), (0, 0.5, -0.9), (-s * 0.3, -0.9, -0.5), (s, -0.1, 0.4))
    twist(hit, 14, -13)
    hit['hand_' + side] = hand(
        (s * 1.5, 22, -21), (-s * 0.45, -0.35, -0.9), (-s * 0.55, -0.6, 0.5), (s, 0.2, 0.3)
    )
    twist(after, 18, -14)
    after['hand_' + side] = hand((-s * 7, 12.5, -15), (-s * 0.8, -0.6, -0.4), (-s * 0.4, 0, 1), (s, 0.2, 0.1))
    for p, m, roll in ((wind, 14, 14.0), (reach, 40, 4.0), (hit, 50, -9.0), (after, 40, -10.0)):
        mouth(p, m)
        p['look']['roll'] = roll * s
        # the other arm goes the opposite way
        back = 1.0 if p in (hit, after) else 0.4 if p is reach else 0.0
        p['hand_' + other] = hand(
            (-s * (9.5 + 2.5 * back), 12.5 + 3 * back, -9.5 + 11 * back),
            (-s * 0.25, -0.9, -0.4 + 0.5 * back),
            (s * 0.6, -0.3, 0.6),
            (-s, 0, 0.6),
        )
    wind['fingers_' + side] = flat(16, -10, 1.8, -14)
    reach['fingers_' + side] = flat(18, -10, 1.9, -14)
    hit['fingers_' + side] = flat(0, -28, 1.7, -8)
    after['fingers_' + side] = flat(-24, -50, 1.2, 14)
    keys = [
        (0, a),
        (0.21, wind),
        (0.28, wind),
        (0.35, reach),
        (0.41, hit),
        (0.50, after),
        (0.60, after),
        (0.85, a),
    ]
    c = play(keys, t, 0.03)
    c['hips'] = a['hips']
    return c


def hurt(t):
    a = math.exp(-t / 0.12) * (1 - math.exp(-t / 0.02)) * 1.3 * (1 - ease(0.32, 0.42, t))
    return {
        'spine2': (6 * a, -4 * a, 3 * a),
        'chest': (9 * a, -8 * a, 5 * a),
        'neck1': (-6 * a, 8 * a, 0),
        'neck2': (-5 * a, 9 * a, 4 * a),
        'head': (16 * a, 14 * a, -20 * a),
        'jaw': (-28 * a, 0, 0),
        'cheek': (-14 * a, 0, 0),
    }


def crouched(open_=0.0):
    """Folded over with the arms around herself."""
    c = stand()
    c['hips'] = hips((0, 9.5, 2.5), -34, 0, 0)
    bend(c, -10, -12)
    c['look'] = {**AHEAD, 'at': (0, 2, -30), 'roll': 10.0, 'w': 1.0}
    c['foot_L'] = foot(-1, 3.6, -1.5, turn=16, out=0.5)
    c['foot_R'] = foot(1, 3.6, 0.8, turn=16, out=0.5)
    for n, s in (('L', -1), ('R', 1)):
        c['hand_' + n] = hand(
            (s * (6 + 5 * open_), 9 + 3 * open_, -15),
            (s * 0.2, -0.75, -0.6),
            (-s * 0.4, -0.5, 0.7),
            (s, 0.3, 0.3),
        )
        c['fingers_' + n] = flat(8, -30, 1.6, -6)
    mouth(c, 6)
    return c


def vanish(t):
    """She folds up and the dark takes her, see HagRenderer."""
    a, up, low = idle(0), idle(0), crouched()
    a['look']['roll'] = 0.0
    bend(up, 6, 8)
    up['look'] = {**AHEAD, 'at': (0, 60, -30), 'roll': -12.0}
    mouth(up, 42)
    for n, s in (('L', -1), ('R', 1)):
        up['hand_' + n] = hand((s * 14, 27, -8), (s * 0.6, 0.6, -0.4), (0, 0.4, -1), (s, -0.7, 0.4))
        up['fingers_' + n] = flat(16, -14, 1.9, -14)
    return play([(0, a), (0.24, up), (0.36, up), (0.75, low), (1.0, low)], t, 0.05)


def appear(t):
    """Out of the dark right behind the player, already reaching for him."""
    low, up, a = crouched(1.0), idle(0), idle(0)
    a['look']['roll'] = 0.0
    low['look'] = {**AHEAD, 'roll': 24.0}
    up['look'] = {**AHEAD, 'roll': -14.0}
    bend(up, -4, -6)
    mouth(up, 44)
    for n, s in (('L', -1), ('R', 1)):
        up['hand_' + n] = hand(
            (s * 10.5, 26, -17), (s * 0.15, 0.45, -0.9), (-s * 0.2, -0.8, -0.5), (s, -0.4, 0.3)
        )
        up['fingers_' + n] = flat(14, -14, 1.8, -12)
    return play([(0, low), (0.10, low), (0.42, up), (0.55, up), (0.8, a)], t, 0.05)


def death(t):
    a, back, knees, reachy, down = idle(0), stand(), stand(), stand(), stand()
    a['look']['roll'] = 0.0
    back['hips'] = {'p': (0, -1, 3), 'r': (12, 8, 4)}
    bend(back, 8, 12)
    back['look'] = {**AHEAD, 'at': (4, 90, -30), 'roll': -16.0}
    mouth(back, 60)
    for n, s in (('L', -1), ('R', 1)):
        back['hand_' + n] = hand((s * 14, 31, -5), (s * 0.7, 0.6, -0.3), (0, 0.4, -1), (s, -0.7, 0.5))
        back['fingers_' + n] = flat(14, -16, 1.8, -12)
    for p, z in ((knees, 9.5), (reachy, 9.5), (down, 13.5)):
        for n, s in (('L', -1), ('R', 1)):
            p['foot_' + n] = {
                'at': (s * 3, 0.8, z),
                'rot': (-84, -4, 0),
                'toe': 50,
                'pole': (s * 0.25, -0.25, -1),
            }
    knees['hips'] = {'p': (0, -8.6, 1), 'r': (-12, 0, -4)}
    bend(knees, -4, -10)
    knees['look'] = {**AHEAD, 'at': (0, 4, -30), 'roll': 14.0}
    mouth(knees, 16)
    knees['hand_L'] = hand((-4.5, 15, -12), (0.7, 0.2, -0.2), (0, 0, 1), (-1, -0.2, 0.2))
    knees['hand_R'] = hand((10, 9.5, -9), (0.1, -0.85, -0.5), (-0.3, 0, 1), (1, 0, 0.6))
    reachy['hips'] = {'p': (0, -9, 0), 'r': (-30, 6, 0)}
    bend(reachy, -4, -4)
    reachy['look'] = {**AHEAD, 'at': (0, 26, -60), 'roll': -10.0}
    mouth(reachy, 44)
    reachy['hand_R'] = hand((6, 23, -24), (0, 0.2, -1), (0, -1, 0), (1, -0.4, 0.3))
    reachy['fingers_R'] = flat(12, -12, 1.8, -12)
    reachy['hand_L'] = hand((-9, 2.4, -13), (-0.1, -0.2, -1), (0, -1, 0.2), (-1, 0.5, 0.5))
    down['hips'] = hips((0, 4.2, 1), -79, 3, 3)
    bend(down, -1, 3)
    down['look'] = {**AHEAD, 'at': (-40, 5.0, -40), 'roll': 58.0, 'w': 0.9}
    mouth(down, 22)
    down['hand_R'] = hand((8, 1.5, -29), (0, -0.05, -1), (0, -1, 0.05), (1, 0.4, 0.1))
    down['hand_L'] = hand((-14, 1.5, -15), (-0.7, -0.05, -0.7), (0, -1, 0.05), (-0.5, 0.9, 0.5))
    for n in 'LR':
        down['fingers_' + n] = {**flat(4, -16, 1.4, 0), 'floor': 0.3, 'rest': 1.0, 'lift': (0, 0, 0, 0)}
        reachy['fingers_L'] = dict(down['fingers_L'])
    keys = [
        (0, a),
        (0.20, back),
        (0.5, back),
        (0.9, knees),
        (1.15, knees),
        (1.5, reachy),
        (1.7, reachy),
        (2.05, down),
        (3.2, down),
    ]
    c = play(keys, t, 0.05)
    k = ease(0.15, 0.25, t) * (1 - ease(0.45, 0.6, t))
    c['look']['turn'] = (7 * shake(t, 15, 1) * k, 9 * shake(t, 12, 2) * k)
    return c


CLIPS = {
    'idle': (4.0, idle),
    'run': (RUN_T, run),
    'claw_right': (0.85, lambda t: claw(t, 'R')),
    'claw_left': (0.85, lambda t: claw(t, 'L')),
    'hurt': (0.42, hurt),
    'vanish': (1.0, vanish),
    'appear': (0.8, appear),
    'death': (3.2, death),
}
