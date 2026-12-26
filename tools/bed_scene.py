"""Everything that happens while the player lies in bed.

The scene is laid out around the sleeping player: she comes out on the player's right hand side and faces the pillow, so
in her own space the player's eyes are always at EYE. The game mirrors the clips for the other side.
"""

import math

import numpy as np
from scipy.spatial.transform import Rotation

import poses
from kit.anim import Clip, ease, loop_shake, shake
from kit.kit import euler, norm, rot
from poses import UP, V, add, bend, breathe, flat, foot, hand, hips, mix, mouth, nudge, play, stand

RIG = None

STAND_SIDE, STAND_FOOT = 1.05, 0.95  # blocks from the pillow, has to match BedScene.java
_L = math.hypot(STAND_SIDE, STAND_FOOT)
FWD = V([-STAND_SIDE, -STAND_FOOT]) / _L
RIGHT = V([-STAND_FOOT, STAND_SIDE]) / _L
EYE = V([0, 19.0, -_L * 16])
FACING = math.degrees(math.atan2(STAND_SIDE, STAND_FOOT))  # how far the player has to turn to look at her


def bed(side, foot, y):
    """A point given in blocks from the pillow (side, foot) and units of height."""
    d = V([side - STAND_SIDE, foot - STAND_FOOT]) * 16
    return V([d @ RIGHT, y, -(d @ FWD)])


FOOT = norm(bed(STAND_SIDE, STAND_FOOT + 1, 0))
SIDE = norm(bed(STAND_SIDE + 1, STAND_FOOT, 0))
IN, HEAD = -SIDE, -FOOT  # across the bed, and up towards the pillow
TURN = np.stack([SIDE, UP, FOOT], 1)


def box(lo, hi):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    return bed(*c), V([(hi[0] - lo[0]) * 8, (hi[2] - lo[2]) / 2, (hi[1] - lo[1]) * 8]), TURN


def sleeper():
    """The sleeping player: head, body with arms, legs."""
    k = 0.9375 / 16
    at = lambda h: 1.52 - h * k
    return [
        box((-4 * k, at(32), 7.25), (4 * k, at(24), 14.75)),
        box((-8 * k, at(24), 9.1), (8 * k, at(12), 12.9)),
        box((-4 * k, at(12), 9.1), (4 * k, at(0), 12.9)),
    ]


MATTRESS = box((-0.5, -0.5, 3), (0.5, 1.5, 9))
BLOCKS = [MATTRESS, *sleeper()]

RAISE = 2.0  # the game puts the eyes of a sleeper this much lower than EYE


def watch(c, keys, t, soft=0.06, up=1.0):
    """Where the player looks: pitch, yaw, roll, and how far the eyes move right, up and forward."""
    v = play([(a, {'c': k}) for a, k in keys], t, soft)['c']
    c['camera'] = (*v[:4], v[4] + RAISE * up, v[5])


# ---- the hand on the mouth
# It is always her left one: she lies on her belly under the bed, so that is the arm on the outside.

LOOK = 14.0  # how far the player's head is turned while its mouth is covered
VIEW = norm(math.cos(math.radians(LOOK)) * FOOT + math.sin(math.radians(LOOK)) * SIDE)
LEFT = norm(np.cross(UP, VIEW))
if LEFT @ SIDE > 0:
    LEFT = -LEFT
MOUTH = EYE + VIEW * 5.2 - UP * 3.2 + LEFT * 0.4


def on_mouth(squeeze=0.0):
    f = norm(LEFT * 0.86 - VIEW * 0.38 + UP * 0.26)
    palm = MOUTH - VIEW * 0.5 * squeeze
    h = hand(palm - f * 2.0, f, -VIEW * 0.9 - LEFT * 0.4 + UP * 0.1, SIDE + UP * 0.6, 0.3)
    h['size'] = 1.0
    return h, flat(-20 - 7 * squeeze, -32 - 8 * squeeze, 1.05, 10)


# ---- folded up small in the dark under the bed

SMALL = 0.34
SHOULDER = bed(0.54, 1.00, 1.6)


def curled():
    c = stand()
    c['hips'] = hips((0, 4, 3), -80, 0, 0)
    bend(c, -10, -6)
    c['neck1'] = c['neck2'] = (10, 0, 0)
    c['head'] = (30, 0, 0)
    c['foot_L'] = {'at': (-3, 1.5, 4), 'rot': (0, 0, 0), 'pole': (-0.6, 0.1, -1)}
    c['foot_R'] = {'at': (3, 1.5, 4), 'rot': (0, 0, 0), 'pole': (0.6, 0.1, -1)}
    c['hand_R'] = {**hand(bed(-0.32, 1.50, 1.8), SIDE + FOOT * 0.3, -UP, FOOT), 'size': 1.0}
    c['look'] = {'at': (0, 4, -40), 'roll': 0, 'turn': (0, 0), 'w': 0}
    return c


def joint(c, bone, point=(0, 0, 0)):
    """Where a point of a bone ends up. The arms are not looked at."""
    out, W = {}, {}
    RIG.body(c, out, W)
    return (W[bone] @ np.append(RIG.m.bones[bone].pivot + V(point, float), 1))[:3]


def under_bed(c, shoulder=SHOULDER):
    """Shrinks her and puts the left shoulder where the arm comes out."""
    c['root'] = {'p': (0, 0, 0), 's': SMALL, 'inside': 1}
    bones = RIG.m.bones
    now = joint({**c, 'root': {'p': (0, 0, 0)}}, 'clav_L', bones['arm_L'].pivot - bones['clav_L'].pivot)
    c['root']['p'] = tuple(shoulder - now * SMALL)
    return c


def reach(t):
    # she slides to the edge first, all the rest is the arm
    way = [(0, -0.45), (0.15, -0.45), (0.80, 0.10), (1.20, 0.10), (2.30, 0.42), (2.85, 0.54), (5.0, 0.54)]
    side = play([(a, {'x': x}) for a, x in way], t, 0.10)['x']
    c = under_bed(curled(), bed(side, 1.00, 1.6))
    out_ = SIDE + UP * 0.4
    low = hand(bed(0.34, 0.96, 1.7), SIDE + HEAD * 0.2, -UP, SIDE)
    out = hand(bed(0.82, 0.97, 4.2), SIDE * 0.4 + UP * 0.8, HEAD + IN * 0.4, SIDE)
    up = hand(
        bed(0.74, 0.96, 12.0), UP * 0.96 + IN * 0.18 + HEAD * 0.2, IN * 0.6 + HEAD * 0.8, SIDE + FOOT * 0.3
    )
    down = hand(bed(0.62, 0.94, 13.8), IN * 0.66 + HEAD * 0.72 + UP * 0.10, -UP + IN * 0.1 + HEAD * 0.1, out_)
    pull = hand(
        bed(0.645, 0.96, 13.2), IN * 0.66 + HEAD * 0.72 + UP * 0.16, -UP + IN * 0.1 + HEAD * 0.1, out_
    )
    over = hand(bed(0.50, 0.86, 15.4), IN * 0.60 + HEAD * 0.74 - UP * 0.26, -UP - IN * 0.1, out_)
    walk = hand(bed(0.41, 0.72, 16.0), IN * 0.44 + HEAD * 0.83 - UP * 0.34, -UP - HEAD * 0.3, out_)
    near = hand(bed(0.37, 0.60, 16.4), IN * 0.32 + HEAD * 0.88 - UP * 0.34, -UP - HEAD * 0.3, out_)
    rise = hand(
        bed(0.40, 0.66, 16.4), UP * 0.74 + IN * 0.42 + HEAD * 0.34, HEAD * 0.95 - UP * 0.3, SIDE + FOOT * 0.3
    )
    open_ = hand(
        bed(0.36, 0.56, 15.6), UP * 0.80 + IN * 0.52 + HEAD * 0.12, HEAD * 0.98 - UP * 0.1, SIDE + FOOT * 0.3
    )
    end, grip = on_mouth()
    press, tight = on_mouth(1)
    way = [
        (0, low),
        (0.20, low),
        (0.55, out),
        (0.95, up),
        (1.15, up),
        (1.50, down),
        (1.80, down),
        (1.92, pull),
        (2.05, down),
        (2.35, over),
        (2.50, over),
        (2.85, walk),
        (3.05, walk),
        (3.40, near),
        (3.52, near),
        (3.98, rise),
        (4.40, open_),
        (4.58, press),
        (4.75, press),
        (5.0, end),
    ]
    curl = [
        (0, flat(4, -10, 1.1)),
        (0.55, flat(14, -6, 1.5)),
        (0.95, flat(4, -14, 1.55, -8)),
        (1.15, flat(6, -14, 1.6, -10)),
        (1.45, flat(4, -24, 1.5)),
        (1.80, flat(-6, -34, 1.4)),
        (1.92, flat(-18, -46, 1.3)),
        (2.05, flat(-6, -34, 1.4)),
        (3.52, flat(-12, -38, 1.45)),
        (3.98, flat(10, -16, 1.7, -12)),
        (4.40, flat(16, -12, 1.85, -16)),
        (4.58, tight),
        (4.75, tight),
        (5.0, grip),
    ]
    c['hand_L'] = {**play([(a, {'h': h}) for a, h in way], t, 0.05)['h'], 'size': 1.0}
    f = play([(a, {'f': f}) for a, f in curl], t, 0.04)['f']
    # the fingers come down on the sleeper one after the other, and later walk
    walking = ease(1.3, 1.4, t) * (1 - ease(3.55, 3.75, t))
    f['floor'], f['rest'] = 12.9, walking
    step = lambda i: 1.7 * max(0, math.sin(2 * math.pi * (t * 1.9 - i * 0.27))) ** 1.5 * ease(2.05, 2.2, t)
    down_ = lambda i: 3.4 * (1 - ease(1.42 + 0.1 * i, 1.50 + 0.1 * i, t))
    f['lift'] = [step(i) + down_(3 - i) for i in range(4)]
    c['fingers_L'] = f
    nudge(c, 'L', (0, 0.35 * ease(2.05, 2.2, t) * walking * math.sin(2 * math.pi * t * 1.9), 0))
    still = 1 - ease(4.40, 4.55, t)
    q = (0.16 * ease(0.8, 1.2, t) + 0.14 * ease(3.8, 4.1, t)) * still
    nudge(c, 'L', (shake(t, 9, 1) * q, shake(t, 8, 2) * q, shake(t, 10, 3) * q))
    look = [
        (0, (0, 0, 0, 0, 0, 0)),
        (0.30, (0, 0, 0, 0, 0, 0)),
        (1.00, (17, 26, 0, 0, 0, 0)),
        (1.7, (22, 27, 1, 0, 0, 0)),
        (2.5, (21, 20, 1, 0, 0, 0)),
        (3.5, (17, 13, 0, 0, 0, 0)),
        (4.0, (6, 12, 0, 0, 0, 0)),
        (4.42, (3, 12, -1, 0, 0.2, 0)),
        (4.60, (-5, 15, -4, 0, -0.7, -0.9)),
        (5.0, (1, LOOK, -1, 0, -0.4, -0.5)),
    ]
    watch(c, look, t, 0.06, ease(0.25, 1.0, t))
    return c


def hold(t):
    u = t / 3.0
    c = under_bed(curled())
    a = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    squeeze = 0.55 * a + 0.25 * a * loop_shake(u, 21, 2)
    c['hand_L'], c['fingers_L'] = on_mouth(squeeze)
    k = min(1, 4 * a)
    nudge(c, 'L', [k * 0.10 * loop_shake(u, n, i) for n, i in ((40, 1), (36, 4), (38, 6))])
    view = (
        1 - 1.6 * squeeze,
        LOOK + 0.8 * a * loop_shake(u, 5, 9),
        -1 - 1.2 * a * loop_shake(u, 6, 3),
        0,
        -0.4 - 0.3 * squeeze,
        -0.5 - 0.4 * squeeze,
    )
    watch(c, [(0, view), (1, view)], 0)
    return c


# ---- out from under the bed


def squat(y=0.0):
    """Crouching next to the bed, one hand still on the mouth, the other one on the edge of the mattress."""
    c = stand()
    c['root'] = {'p': (0, 0, 0), 's': 1.0, 'inside': 1}
    c['hips'] = hips(bed(1.26, 1.06, 7.6 + y), -16, 0, 0)
    bend(c, 0, 4)
    c['foot_L'] = foot(-1, 2.4, -0.2, turn=24, out=0.55)
    c['foot_R'] = foot(1, 4.4, -0.6, turn=24, out=0.55)
    c['hand_L'], c['fingers_L'] = on_mouth()
    c['hand_R'] = hand(
        bed(0.78, 1.42, 10.9),
        IN * 0.88 + HEAD * 0.34 - UP * 0.24,
        -UP - IN * 0.2,
        FOOT + SIDE * 0.4 + UP * 0.6,
    )
    c['fingers_R'] = {**flat(0, -26, 1.5, -8), 'floor': 9.2, 'rest': 1.0, 'lift': (0, 0, 0, 0)}
    c['look'] = {'at': tuple(EYE), 'roll': 0.0, 'turn': (0, 0), 'w': 1.0}
    return c


def plant_far(c, side=-0.33, foot_=1.16):
    """The right hand on the far side of the bed, across the player's legs."""
    c['hand_R'] = hand(
        bed(side, foot_, 11.0),
        IN * 0.30 + HEAD * 0.85 - UP * 0.42,
        -UP - HEAD * 0.4,
        FOOT + UP * 0.8 + SIDE * 0.2,
    )
    c['fingers_R'] = {**flat(0, -26, 1.6, -8), 'floor': 9.2, 'rest': 1.0, 'lift': (0, 0, 0, 0)}


def plant_near(c, side=0.44, foot_=0.0):
    """The left hand next to the player's head."""
    c['hand_L'] = hand(
        bed(side, foot_, 11.0),
        HEAD * 0.88 + IN * 0.08 - UP * 0.42,
        -UP - HEAD * 0.4,
        SIDE + UP * 0.8 - FOOT * 0.3,
    )
    c['fingers_L'] = {**flat(0, -26, 1.6, -8), 'floor': 9.2, 'rest': 1.0, 'lift': (0, 0, 0, 0)}


def over_you(distance, height=0.0, pitch=-44, y=None):
    """Bent over the bed, face to face with the player."""
    c = stand()
    c['root'] = {'p': (0, 0, 0), 's': 1.0, 'inside': 1}
    c['hips'] = hips((0.6, 13.0, 4), pitch, -4, 0)
    bend(c, -5, -5)
    c['look'] = {'at': tuple(EYE), 'roll': 0.0, 'turn': (0, 0), 'w': 1.0}
    c['foot_L'] = foot(-1, 3.4, 2.6, turn=14)
    c['foot_R'] = foot(1, 3.2, 0.6, turn=10)
    plant_near(c)
    plant_far(c)
    want = EYE + V([0, height, distance])
    for _ in range(4):
        d = want - joint(c, 'head', (0, 4.0, -5.2))
        c['hips']['p'] = tuple(V(c['hips']['p']) + d)
    return c


def unfold(c, t, t0, t1, path):
    """Moves the hips along path while she grows from SMALL to her full size."""
    size = SMALL + (1 - SMALL) * ease(t0, t1, t)
    small = under_bed(curled())
    first = V(small['root']['p']) + SMALL * (V(small['hips']['p']) + (0, 15.5, 0))
    x = play([(a, {'x': tuple(first if x is None else x)}) for a, x in path], t, 0.04)['x']
    at = V(c['hips']['p']) + (0, 15.5, 0)
    c['root'] = {'p': tuple(V(x) - size * at), 's': size, 'inside': 1}


def track(c, bone, keys, t, soft=0.05):
    c[bone] = play([(a, {'x': x}) for a, x in keys], t, soft)['x']
    if bone.startswith('hand'):
        c[bone]['size'] = 1.0


def emerge(t):
    small, low, up = curled(), squat(), squat(1.2)
    near, close = over_you(15, 2.5, -36), over_you(9.5, 0.4)
    peek = {**low, 'look': {**low['look'], 'roll': 20.0}}
    other = {**up, 'look': {**up['look'], 'roll': -17.0}}
    near['look'] = {**near['look'], 'roll': -8.0}
    keys = [
        (0, small),
        (0.25, small),
        (1.05, low),
        (1.20, peek),
        (1.75, peek),
        (1.92, other),
        (2.40, other),
        (3.15, near),
        (3.75, close),
        (4.4, close),
    ]
    c = play(keys, t, 0.09)
    if t < 1.4:
        # sideways out of the gap first, then she unfolds
        out = [bed(1.16, 1.02, 2.0), bed(1.26, 1.05, 4.6), bed(1.26, 1.06, 7.6)]
        unfold(
            c,
            t,
            0.42,
            1.05,
            [(0, None), (0.20, None), (0.50, out[0]), (0.72, out[1]), (1.05, out[2]), (1.4, out[2])],
        )
    # one hand stays on the mouth until her face is up
    press, grip = on_mouth()
    off = hand(bed(0.46, 0.40, 17.6), UP * 0.80 + IN * 0.45, HEAD * 0.95 - IN * 0.2, SIDE + UP * 0.6)
    onto = hand(bed(0.50, 0.12, 14.0), HEAD * 0.80 + UP * 0.45, -UP + HEAD * 0.4, SIDE + UP * 0.8)
    there = close['hand_L']
    wide = flat(12, -12, 1.75, -12)
    track(
        c,
        'hand_L',
        [(0, press), (2.12, press), (2.42, off), (2.56, off), (2.76, onto), (2.92, there), (4.4, there)],
        t,
        0.05,
    )
    track(
        c,
        'fingers_L',
        [
            (0, grip),
            (2.12, grip),
            (2.38, wide),
            (2.80, wide),
            (2.95, close['fingers_L']),
            (4.4, close['fingers_L']),
        ],
        t,
        0.04,
    )
    # the other one slaps onto the edge of the bed and later climbs across the legs
    below = hand(bed(0.95, 1.46, 5.0), UP * 0.9 + SIDE * 0.2, IN + HEAD * 0.3, SIDE + FOOT)
    above = hand(bed(0.86, 1.44, 14.5), UP * 0.6 + IN * 0.75, IN * 0.6 - UP * 0.7, SIDE + FOOT * 0.6)
    edge = low['hand_R']
    lifted = hand(bed(0.52, 1.55, 18.5), IN * 0.75 + UP * 0.25 + HEAD * 0.3, -UP + IN * 0.3, FOOT + SIDE + UP)
    across = hand(bed(-0.10, 1.30, 18.0), IN * 0.60 + HEAD * 0.55 - UP * 0.35, -UP - HEAD * 0.2, FOOT + UP)
    far = close['hand_R']
    way = [
        (0, small['hand_R']),
        (0.12, small['hand_R']),
        (0.34, below),
        (0.52, above),
        (0.64, edge),
        (2.52, edge),
        (2.72, lifted),
        (2.94, across),
        (3.14, far),
        (4.4, far),
    ]
    track(c, 'hand_R', way, t, 0.04)
    way = [
        (0, flat(4, -10, 1.2)),
        (0.34, flat(10, -10, 1.5)),
        (0.55, wide),
        (0.68, low['fingers_R']),
        (2.52, low['fingers_R']),
        (2.75, wide),
        (3.0, wide),
        (3.16, close['fingers_R']),
        (4.4, close['fingers_R']),
    ]
    track(c, 'fingers_R', way, t, 0.03)
    mouth(c, 3 + 11 * ease(3.4, 4.3, t))
    q = ease(1.0, 1.4, t)
    add(c, 'chest', (1.2 * shake(t, 6, 1) * q, 1.2 * shake(t, 5, 2) * q, 0))
    c['look']['roll'] += 1.5 * shake(t, 8, 3) * q
    look = [
        (0, (1, LOOK, -1, 0, -0.4, -0.5)),
        (0.30, (2, 18, -1, 0, -0.5, -0.6)),
        (1.10, (0, 42, 0, 0, -0.3, -0.4)),
        (1.75, (-6, 45, 1, 0, -0.3, -0.4)),
        (2.4, (-8, 47, 1, 0, -0.2, -0.3)),
        (3.1, (-6, FACING, 0, 0, 0, 0)),
        (3.75, (-3, FACING, 0, 0, 0, -0.5)),
        (4.4, (-3, FACING, 0, 0, -0.3, -1.0)),
    ]
    watch(c, look, t, 0.10)
    return c


def scream(t):
    a, back, front, end = (
        over_you(9.5, 0.4),
        over_you(14, 3.0, -34),
        over_you(8.6, 3.6, -44),
        over_you(7.8, 3.6, -44),
    )
    # the head goes back, so all you see is the mouth
    for p in (front, end):
        p['look'] = {**p['look'], 'turn': (24.0, 0.0)}
    c = play(
        [(0, a), (0.06, a), (0.20, back), (0.25, back), (0.37, front), (1.0, front), (2.2, end)], t, 0.035
    )
    mouth(
        c,
        play(
            [
                (0, {'x': 14.0}),
                (0.20, {'x': 3.0}),
                (0.25, {'x': 3.0}),
                (0.36, {'x': 62.0}),
                (2.2, {'x': 60.0}),
            ],
            t,
            0.02,
        )['x'],
    )
    k = ease(0.32, 0.40, t) * (1 - 0.3 * ease(1.6, 2.2, t))
    look = c['look']
    look['roll'] += 9 * shake(t, 13, 3) * k + 6 * shake(t, 2.3, 11) * k
    look['turn'] = (look['turn'][0] + 4 * shake(t, 19, 1) * k, 6 * shake(t, 15, 2) * k)
    add(c, 'chest', (1.5 * shake(t, 17, 4) * k, 2.5 * shake(t, 14, 5) * k, 0))
    add(c, 'jaw', (5 * shake(t, 23, 6) * k, 4 * shake(t, 17, 7) * k, 0))
    c['tongue1'] = (14 * shake(t, 16, 8) * k, 14 * shake(t, 12, 9) * k, 0)
    look = [
        (0, (-3, FACING, 0, 0, -0.3, -1.0)),
        (0.22, (-1, FACING, 0, 0, 0, -0.6)),
        (0.38, (-9, FACING, 0, 0, -0.8, -2.2)),
        (2.2, (-10, FACING, 0, 0, -1.0, -2.4)),
    ]
    watch(c, look, t, 0.03)
    return c


# ---- the player would not lie still

LIFT = 9.5  # how high the player is held up


def grab(c, eye, squeeze=0.0):
    """Both hands dig into the chest of the player, whose eyes are at `eye`."""
    for n, s in (('L', -1), ('R', 1)):
        f = norm(V([-s * 0.16, -0.84, -0.50]))
        wrist = eye + V([s * (4.6 - 0.3 * squeeze), -0.6, 8.4])
        c['hand_' + n] = hand(wrist, f, (-s * 0.35, -0.45, -0.82), (s, -0.25, 0.3), 1.0)
        c['fingers_' + n] = flat(4 - 10 * squeeze, -30 - 10 * squeeze, 1.5, 0)


def upright(eye, distance, height, pitch, spine=0.0):
    """Standing in front of the player, face to face."""
    c = stand()
    c['root'] = {'p': (0, 0, 0), 's': 1.0, 'inside': 1}
    c['hips'] = hips((0.3, 14, 1), pitch, 0, 0)
    bend(c, spine, spine)
    c['look'] = {'at': tuple(eye), 'roll': 0.0, 'turn': (0, 0), 'w': 1.0}
    c['foot_L'] = foot(-1, 3.2, -1.0, turn=12)
    c['foot_R'] = foot(1, 3.2, 1.6, turn=12)
    want = eye + V([0, height, distance])
    for _ in range(4):
        d = want - joint(c, 'head', (0, 4.0, -5.2))
        p = V(c['hips']['p']) + d
        p[1] = min(p[1], -1.2)
        c['hips']['p'] = tuple(p)
    return c


def grabbed():
    c = over_you(14, 4.0, -26)
    c['foot_L'] = foot(-1, 3.2, -1.0, turn=12)
    c['foot_R'] = foot(1, 3.2, 1.6, turn=12)
    grab(c, EYE)
    mouth(c, 30)
    return c


def burst(t):
    """Out from under the bed in one go, both hands on the player."""
    small, up = curled(), grabbed()
    c = play([(0, small), (0.04, small), (0.42, up), (0.5, up)], t, 0.04)
    last = V(up['hips']['p']) + (0, 15.5, 0)
    path = [
        (0, None),
        (0.02, None),
        (0.12, bed(1.20, 1.04, 2.4)),
        (0.20, bed(1.36, 1.10, 5.5)),
        (0.30, bed(1.36, 1.10, 9.5)),
        (0.42, last),
        (0.5, last),
    ]
    unfold(c, t, 0.08, 0.30, path)
    press, grip = on_mouth()
    wide = flat(8, -16, 1.6, -10)
    off = hand(bed(0.52, 0.46, 20.0), UP * 0.4 + HEAD * 0.7, -UP + HEAD * 0.4, SIDE + UP * 0.6)
    track(
        c,
        'hand_L',
        [(0, press), (0.14, press), (0.27, off), (0.41, up['hand_L']), (0.5, up['hand_L'])],
        t,
        0.025,
    )
    track(
        c,
        'fingers_L',
        [(0, grip), (0.18, grip), (0.28, wide), (0.40, up['fingers_L']), (0.5, up['fingers_L'])],
        t,
        0.02,
    )
    out = hand(bed(1.10, 1.50, 6.0), UP * 0.8 + SIDE * 0.4, IN + HEAD * 0.3, SIDE + FOOT)
    swing = hand(V([10, 26, -9]), (0.1, 0.5, -0.9), (-0.4, -0.8, -0.3), (1, -0.3, 0.4))
    way = [
        (0, small['hand_R']),
        (0.03, small['hand_R']),
        (0.13, out),
        (0.28, swing),
        (0.42, up['hand_R']),
        (0.5, up['hand_R']),
    ]
    track(c, 'hand_R', way, t, 0.025)
    track(
        c,
        'fingers_R',
        [(0, flat(4, -10, 1.2)), (0.13, wide), (0.34, wide), (0.44, up['fingers_R']), (0.5, up['fingers_R'])],
        t,
        0.02,
    )
    mouth(c, 30 * ease(0.1, 0.4, t))
    look = [
        (0, (1, LOOK, -1, 0, -0.4, -0.5)),
        (0.10, (2, 20, -3, 0, -0.5, -0.6)),
        (0.34, (-6, FACING, 4, 0, -0.3, -0.8)),
        (0.44, (-4, FACING, -3, 0, -0.8, -1.2)),
        (0.5, (-4, FACING, 0, 0, -0.6, -1.0)),
    ]
    watch(c, look, t, 0.03)
    return c


def snatch(t):
    """The same grip, but she is already out of the bed. Where the hands come from is up to the clip before."""
    up = grabbed()
    ready = {**up, 'look': {**up['look'], 'roll': 12.0}}
    wide = flat(10, -14, 1.7, -12)
    for n, s in (('L', -1), ('R', 1)):
        ready['hand_' + n] = hand(
            (s * 10, 27, -9), (-s * 0.05, 0.3, -0.95), (-s * 0.3, -0.9, -0.2), (s, 0.1, 0.4)
        )
        ready['fingers_' + n] = wide
    c = play([(0, ready), (0.14, ready), (0.32, up), (0.4, up)], t, 0.03)
    look = [
        (0, (-4, FACING, 0, 0, 0, -0.3)),
        (0.20, (-6, FACING, 3, 0, -0.2, -0.4)),
        (0.34, (-4, FACING, -3, 0, -0.8, -1.2)),
        (0.4, (-4, FACING, 0, 0, -0.6, -1.0)),
    ]
    watch(c, look, t, 0.03)
    return c


def throw(t):
    held = EYE + V([0, LIFT, 1.0])
    a = grabbed()
    b = upright(held, 11.5, 1.6, 4, 2)
    mouth(b, 62)
    pull = upright(held + V([0, 0.5, 3.0]), 8.5, 1.4, 10, 4)
    mouth(pull, 70)
    push = upright(held + V([0, 1.5, -6]), 17, 2.0, -16, -6)
    mouth(push, 40)
    for c, eye, q in ((b, held, 1), (pull, held + V([0, 0.5, 3.0]), 1), (push, held + V([0, 1.5, -6]), 0)):
        grab(c, eye, squeeze=q)
    after = upright(held + V([0, 0, -9]), 20, 0, -20, -6)
    mouth(after, 48)
    for n, s in (('L', -1), ('R', 1)):
        after['hand_' + n] = hand((s * 7.5, 26, -21), (s * 0.15, 0.25, -1), (0, -1, -0.2), (s, -0.4, 0.4))
        after['fingers_' + n] = flat(14, -12, 1.8, -14)
        push['fingers_' + n] = flat(10, -16, 1.6, -10)
    end = end_of_scene()
    keys = [
        (0, a),
        (0.12, a),
        (0.58, b),
        (0.82, b),
        (0.95, pull),
        (1.10, push),
        (1.20, after),
        (1.32, after),
        (1.75, end),
    ]
    c = play(keys, t, 0.04)
    k = ease(0.45, 0.6, t) * (1 - ease(0.95, 1.05, t))
    c['look']['roll'] += 6 * shake(t, 12, 3) * k
    c['look']['turn'] = (3 * shake(t, 17, 1) * k, 5 * shake(t, 14, 2) * k)
    add(c, 'jaw', (5 * shake(t, 23, 6) * k, 4 * shake(t, 17, 7) * k, 0))
    look = [
        (0, (-4, FACING, 0, 0, -0.6, -1.0)),
        (0.12, (-3, FACING, -4, 0, -0.9, -0.6)),
        (0.35, (4, FACING, 5, 0, 5.5, 0.6)),
        (0.58, (-1, FACING, -2, 0, LIFT, 1.0)),
        (0.82, (-1, FACING, 1, 0, LIFT, 1.0)),
        (0.95, (-1, FACING, 3, 0, LIFT + 0.5, 4.0)),
        (1.10, (2, FACING, -4, 0, LIFT + 1.5, -6.0)),
        (1.75, (2, FACING, -4, 0, LIFT + 1.5, -6.0)),
    ]
    watch(c, look, t, 0.03)
    # the player is pulled up by the shoulders and turned to her, the legs hang down
    q = ease(0.10, 0.55, t)
    turn = rot(0, -FACING * q, 0) @ Rotation.from_rotvec(SIDE * math.radians(-65 * q)).as_matrix()
    way = V([0, (c['camera'][4] - RAISE) * q, c['camera'][5] * q])
    c['victim'] = {'r': tuple(euler(turn)), 'p': tuple(way)}
    c['victim_outside'] = {'r': tuple(euler(turn)), 'p': tuple(way + V([0, 1.0, 11.2]) * q)}
    return c


def end_of_scene():
    """What the fight begins with."""
    import fight

    c = fight.run(0)
    c['root'] = {'p': (0, 0, 0), 's': 1.0, 'inside': 1}
    return c


CLIPS = {
    'reach': (5.0, reach),
    'hold': (3.0, hold),
    'emerge': (4.4, emerge),
    'scream': (2.2, scream),
    'burst': (0.5, burst),
    'snatch': (0.4, snatch),
    'throw': (1.75, throw),
}
