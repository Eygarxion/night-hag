"""The Night Hag: skeleton, geometry and texture details. Units are 1/16 block, facing -Z, +X is its right."""

import math

import numpy as np

from kit import kit, paint, strands
from kit.kit import Model, align_y, norm, rot
from kit.shapes import R, chain, curve, fibres, j, limb, spike
from kit.strands import Strand

SIDES = ((1, 'R'), (-1, 'L'))
FINGER_X = (-1.35, -0.45, 0.45, 1.3)
FINGER_LEN = (2.7, 3.1, 3.0, 2.5)


def skeleton(m):
    b = m.bone
    b('root', None, (0, 0, 0))
    b('camera', None, (0, 19, -22.7))  # what the player in the bed sees
    b('victim', None, (0, 19, -22.7))  # his body as he sees it himself when she lifts him
    b('victim_outside', None, (0, 19, -22.7))  # and as others see it, so that it hangs in her hands
    b('hips', 'root', (0, 15.5, 0), (-3, 0, 0))
    b('spine1', 'hips', (0, 17, 0.4), (-6, 0, 0))
    b('spine2', 'spine1', (0, 19.6, 0.4), (-11, 0, 0))
    b('chest', 'spine2', (0, 22.2, 0.4), (-15, 0, 0))
    b('neck1', 'chest', (0, 29.6, -0.2), (-16, 0, 0))
    b('neck2', 'neck1', (0, 31.2, -0.2), (-6, 0, 0))
    b('head', 'neck2', (0, 32.8, -0.4), (42, 0, 0))
    b('jaw', 'head', (0, 34.0, -1.4), (-6, 0, 0))
    b('cheek', 'head', (0, 34.0, -1.4), (-3, 0, 0))
    b('tongue1', 'jaw', (0, 32.4, -2.4))
    for s, n in SIDES:
        b('eye_' + n, 'head', (s * 1.55, 37.3, -5.55))
        b('clav_' + n, 'chest', (s * 0.8, 28.6, -1.2))
        b('arm_' + n, 'clav_' + n, (s * 5.2, 28.2, 0))
        b('forearm_' + n, 'arm_' + n, (s * 5.2, 17.0, 0))
        b('hand_' + n, 'forearm_' + n, (s * 5.2, 5.6, 0))
        x = s * 5.2
        for i in range(4):
            k = f'f{i + 1}_{n}'
            b(k, 'hand_' + n, (x + s * FINGER_X[i], 2.4, 0), ((-4, 4, -2, -7)[i], 0, s * (-12, -4, 5, 14)[i]))
            b(k + 'b', k, (x + s * FINGER_X[i], 2.4 - FINGER_LEN[i], 0), (-20, 0, 0))
        b('th_' + n, 'hand_' + n, (x - s * 1.2, 4.4, -0.1), (6, 0, -s * 44))
        b('th_' + n + 'b', 'th_' + n, (x - s * 1.2, 2.2, -0.1), (-14, 0, s * 30))
        b('thigh_' + n, 'hips', (s * 1.9, 15, 0))
        b('shin_' + n, 'thigh_' + n, (s * 1.9, 8.2, 0))
        b('foot_' + n, 'shin_' + n, (s * 1.9, 1.3, 0))
        b('toes_' + n, 'foot_' + n, (s * 1.9, 0.5, -2.2))


def ribbon(m, s, width, turn=0.0, mat='hair_flat'):
    """A flat strip along a whole strand, cut at its joints so it can bend."""
    yaw = math.degrees(math.atan2(s.out[0], s.out[2])) + turn
    seed = R.randrange(1, 9999)
    for i, b in enumerate(s.bones):
        m.box(
            b,
            (0, -s.length / 2, 0),
            (width, s.length + 0.5, 0),
            rot(0, yaw, 0),
            mat,
            flat=True,
            name=mat,
            seed=seed,
            t=(i / s.count, (i + 1) / s.count),
        )


def core(m, s, r0, r1):
    """Something solid inside the strand, so it does not vanish when seen from the side."""
    seed = R.randrange(1, 9999)
    for i, b in enumerate(s.bones):
        r = r0 + (r1 - r0) * i / max(1, s.count - 1)
        c = (j(0.12), -s.length / 2, j(0.12))
        m.box(b, c, (2 * r, s.length + 0.4, 1.4 * r), rot(0, j(40), 0), 'hair', seed=seed, s0=i * s.length)


def torso(m):
    m.box('hips', (0, 0.2, 0.1), (6.4, 3.6, 4.6), rot(0, 3, 0), 'cloth')
    m.box('hips', (0, -1.6, 0), (5.6, 2.6, 4.2), rot(4, -4, 0), 'cloth')
    for b, w in (('spine1', 5.0), ('spine2', 5.2)):
        m.box(b, (0, 1.4, 0), (w, 3.4, 3.7), rot(0, j(4), j(3)), 'cloth')
        m.box(b, (0, 1.3, 1.9), (1.3, 2.0, 1.1), rot(4, 0, j(4)), 'skin')
    m.box('chest', (0, 2.0, 0), (6.4, 4.6, 4.6), rot(-3, 0, 0), 'cloth')
    m.box('chest', (0, 5.4, 0.1), (7.4, 3.6, 4.4), rot(-6, 0, 0), 'cloth')
    # collar bones and ribs show through the torn neckline
    m.box('chest', (0, 6.2, -1.2), (6.2, 2.6, 2.6), rot(-8, 0, 0), 'skin')
    for s, _ in SIDES:
        for i in range(3):
            y = 5.6 - i * 1.15
            chain(
                m,
                'chest',
                [(s * 0.35, y - 0.5, -2.75), (s * 1.8, y - 0.1, -2.75), (s * 3.0, y + 0.5, -2.2)],
                [0.24, 0.27, 0.2],
                'skin',
                lv=0.10,
            )
        m.box('chest', (s * 2.4, 4.4, 2.1), (3.0, 4.6, 1.0), rot(8, s * 14, s * 8), 'cloth', lv=0.05)
    m.box('chest', (0, 7.0, 0.9), (5.0, 2.0, 3.4), rot(-14, 0, 0), 'skin')
    for i in range(5):
        m.box('chest', (0, -0.4 + i * 1.7, 2.7), (1.2, 1.3, 1.1), rot(4, 0, j(5)), 'skin', lv=0.06)


def neck(m):
    for b in ('neck1', 'neck2'):
        m.box(b, (0, 0.8, 0), (2.2, 2.2, 2.2), rot(0, j(8), 0), 'skin', lv=-0.05)
        m.box(b, (0, 0.8, 1.2), (0.9, 1.1, 0.8), rot(6, 0, 0), 'skin')
        for s, _ in SIDES:
            chain(
                m,
                b,
                [(s * 1.2, -0.6, -0.7), (s * 0.8, 1.0, -1.1), (s * 0.7, 2.0, -1.0)],
                [0.26, 0.3, 0.24],
                'skin',
            )


def tooth(m, b, p, length, w, tilt=0.0, lean=0.0, up=1):
    r = rot(tilt, 0, lean)
    y = r @ np.array([0, -up, 0])
    p = np.array(p, float)
    m.box(b, p + y * length * 0.32, (w, length * 0.7, w), r, 'tooth', t=(0, 0.7) if up > 0 else (0.7, 0))
    m.box(
        b,
        p + y * length * 0.80,
        (w * 0.6, length * 0.4, w * 0.6),
        r,
        'tooth',
        t=(0.7, 1) if up > 0 else (1, 0.7),
    )


def head(m):
    b = 'head'
    m.box(b, (0, 4.6, -1.0), (6.2, 5.4, 6.4), None, 'skin', name='cranium')
    m.box(b, (0, 7.3, -1.1), (5.0, 1.0, 5.4), None, 'skin', name='cranium')
    m.box(b, (0, 6.0, -4.3), (5.4, 2.6, 1.2), rot(-8, 0, 0), 'skin', name='forehead')
    m.box(b, (0, 2.6, -2.2), (4.6, 2.6, 4.0), None, 'dark', name='mouth_roof')
    m.box(b, (0, 4.5, -4.3), (4.8, 2.2, 1.0), None, 'dark', name='socket')
    m.box(b, (0, 0.6, -1.3), (4.0, 2.4, 0.6), None, 'dark', name='throat')
    for s, n in SIDES:
        m.box(
            b, (s * 1.6, 5.75, -5.0), (2.7, 0.8, 1.1), rot(-10, s * 8, -s * 16), 'skin', name='brow', lv=0.05
        )
        m.box(
            b,
            (s * 2.35, 3.0, -4.3),
            (1.6, 1.0, 1.8),
            rot(0, s * 22, s * 10),
            'skin',
            name='cheekbone',
            lv=0.08,
        )
        m.box(b, (s * 2.95, 4.6, -3.7), (0.7, 2.6, 1.8), rot(0, s * 6, 0), 'skin', name='temple')
        m.box(b, (s * 2.7, 3.1, -1.6), (0.9, 2.4, 3.6), rot(0, 0, s * 4), 'skin', name='hinge')
        m.box('eye_' + n, (0, 0, 0), (0.36, 0.40, 0.5), None, 'eye', glow=True, name='eye')
    m.box(b, (0, 4.4, -5.2), (0.9, 2.4, 1.2), rot(12, 0, 3), 'skin', name='nose')
    m.box(b, (0.1, 3.3, -5.95), (1.2, 1.5, 1.7), rot(26, 0, -4), 'skin', name='nose')
    m.box(b, (0.15, 2.7, -6.55), (0.8, 0.9, 0.9), rot(38, 0, -4), 'skin', name='nose')
    m.box(b, (0, 2.0, -4.5), (3.9, 1.1, 1.5), None, 'skin', name='upper_lip')
    m.box(b, (0, 1.55, -4.6), (3.5, 0.6, 1.3), None, 'flesh', name='gum')
    for i in range(7):
        x = -1.5 + i * 0.5
        tooth(m, b, (x, 1.45, -5.05 + abs(x) * 0.22), 0.95 + R.random() * 0.55, 0.42, j(7), x * 5 + j(5))
    for s, _ in SIDES:
        for i in range(3):
            tooth(m, b, (s * 1.75, 1.45, -4.2 + i * 0.75), 0.8 + R.random() * 0.5, 0.42, j(7), s * 5)
    b = 'jaw'
    for s, _ in SIDES:
        m.box(b, (s * 2.35, -1.0, -0.4), (0.8, 3.0, 1.7), rot(10, 0, -s * 5), 'skin', name='ramus')
        chain(
            m,
            b,
            [(s * 2.3, -2.2, -0.9), (s * 1.95, -2.7, -2.6), (s * 1.15, -2.85, -4.0)],
            [0.5, 0.5, 0.5],
            'skin',
            aspect=1.5,
            hint=(0, 1, 0),
        )
        for i in range(3):
            tooth(m, b, (s * 1.7, -2.0, -1.6 - i * 0.75), 0.8 + R.random() * 0.4, 0.4, j(7), -s * 5, -1)
    m.box(b, (0, -2.75, -4.0), (2.5, 1.5, 1.2), rot(-10, 0, 0), 'skin', name='chin')
    m.box(b, (0, -3.4, -4.3), (1.4, 0.9, 1.1), rot(-16, 0, 0), 'skin', name='chin')
    m.box(b, (0, -2.5, -2.2), (3.3, 0.5, 3.8), None, 'flesh', name='mouth_floor')
    for i in range(6):
        x = -1.15 + i * 0.46
        tooth(m, b, (x, -2.05, -4.15 + abs(x) * 0.2), 0.8 + R.random() * 0.55, 0.38, -8 + j(6), -x * 5, -1)
    m.box('tongue1', (0, 0.0, -1.0), (1.4, 0.5, 3.0), None, 'flesh', name='tongue')
    m.box('cheek', (0, -1.4, -0.5), (3.6, 2.4, 0.6), rot(14, 0, 0), 'dark', name='throat')
    m.box('jaw', (0, -2.2, -0.7), (3.4, 0.6, 1.6), rot(20, 0, 0), 'dark', name='throat')
    # strings of skin that stretch when the mouth tears open
    for s, _ in SIDES:
        for z, h in ((-1.6, 2.6), (-2.5, 2.4), (-3.3, 2.0)):
            m.box('cheek', (s * 2.05, -0.4, z), (0.3, h, 0.55), rot(j(8), 0, j(6)), 'flesh', name='cheek')


def hair(m):
    top = m.bones['head'].pivot

    def lock(name, root, out, length, width, r=0.3, bend=0.02):
        n = 6 if length > 12 else 5
        s = strands.add(
            m,
            Strand(
                name, 'head', top + root, out, length / n, n, 0.4, bend, (out[0] * 0.3, -1, out[2] * 0.3), 150
            ),
        )
        ribbon(m, s, width)
        ribbon(m, s, width * 0.7, 64 + j(12))
        core(m, s, r, 0.1)

    for s, n in SIDES:
        for i, (z, length, width) in enumerate(
            ((-3.3, 11.5, 1.5), (-1.9, 14, 2.0), (-0.5, 15.5, 2.4), (1.0, 15.5, 2.4), (2.3, 15, 2.2))
        ):
            lock(
                f'hair_{n}{i}',
                (s * (3.75 - 0.3 * abs(z + 0.5) / 2.8), 6.3 + j(0.3), z),
                (s, 0, z * 0.12),
                length,
                width,
            )
    for i in range(5):
        x = -2.6 + i * 1.3
        lock(f'hair_B{i}', (x, 6.2 + j(0.3), 3.35), (x * 0.12, 0, 0.5), 16 + j(1), 2.3)
    # thin ones in front of the face
    for name, x, length in (('L5', -2.35, 11), ('L6', -1.5, 7.5), ('R5', 2.2, 9.5)):
        lock('hair_' + name, (x, 7.75, -4.55), (x * 0.2, 0, -1), length, 0.9, 0.16, 0.015)


def arms(m):
    for s, n in SIDES:
        chain(
            m,
            'clav_' + n,
            [(0, -0.1, -0.4), (s * 2.2, 0.4, -0.5), (s * 4.3, 0, 0.6)],
            [0.42, 0.38, 0.5],
            'skin',
            lv=0.08,
        )
        b = 'arm_' + n
        prof = [(0, 1.0, 1.05, 0, 0), (0.3, 0.95, 1.0, 0, 0), (0.6, 0.72, 0.78, 0, 0), (1, 0.8, 0.85, 0, 0)]
        limb(m, b, 11.2, prof, 'skin')
        fibres(m, b, 11.2, prof, 4, 0.3, 'skin', 30, 3, phase=20)
        m.box(b, (s * 0.1, 0.1, 0), (2.7, 2.6, 2.9), rot(8, 16, s * 10), 'cloth')
        m.box(b, (s * 0.2, -2.2, 0), (2.6, 3.4, 2.7), rot(-4, -10, s * 4), 'cloth')
        for i in range(5):
            a = math.radians(i * 72 + 20)
            out = np.array([math.sin(a), 0, math.cos(a)])
            strip = Strand(
                f'sleeve_{n}{i}', b, m.bones[b].pivot + out * 1.4 - (0, 4.2, 0), out, 3.3 + j(0.4), 2, 0.3
            )
            ribbon(m, strands.add(m, strip), 2.1, mat='cloth_flat')
        b = 'forearm_' + n
        m.box(b, (0, 0.1, 0.2), (1.8, 1.9, 1.9), rot(0, 24, s * 6), 'skin')
        prof = [(0, 0.75, 0.85, 0, 0), (0.3, 0.9, 0.95, 0, 0), (0.7, 0.66, 0.7, 0, 0), (1, 0.62, 0.62, 0, 0)]
        limb(m, b, 11.4, prof, 'skin')
        fibres(m, b, 11.4, prof, 5, 0.26, 'skin', 60, 4, sink=0.15)
        hand(m, s, n)


def hand(m, s, n):
    b = 'hand_' + n
    m.box(b, (0, -0.1, 0), (1.5, 1.6, 1.25), rot(0, 14, 0), 'skin')
    m.box(b, (0, -1.7, 0.1), (3.0, 2.8, 0.8), None, 'skin', lv=-0.04)
    for i, dx in enumerate(FINGER_X):
        r = (0.40, 0.43, 0.41, 0.36)[i]
        chain(
            m,
            b,
            [(s * dx * 0.4, -0.3, -0.25), (s * dx * 0.8, -1.8, -0.42), (s * dx, -3.2, -0.05)],
            [0.24, 0.26, 0.34],
            'skin',
            lv=0.08,
        )
        k = f'f{i + 1}_{n}'
        length = FINGER_LEN[i]
        m.box(k, (0, 0, 0), (r * 2.4, 1.0, r * 2.4), rot(j(8), j(20), 0), 'skin', lv=0.08)
        chain(m, k, [(0, -0.1, 0), (0, -length, 0)], [r, r * 0.86], 'skin')
        q = k + 'b'
        tip = length * 1.05
        m.box(q, (0, 0, 0), (r * 2.25, 0.95, r * 2.25), rot(j(8), j(20), 0), 'skin', lv=0.08)
        chain(
            m,
            q,
            [(0, -0.1, 0), (0, -tip * 0.6, -0.04), (0, -tip, 0)],
            [r * 0.84, r * 0.76, r * 0.66],
            'skin',
            t=(0, 0.6),
        )
        nail = curve((0, -tip + 0.35, -0.12), (0, -1, -0.1), 2.0, (0, -0.1, 0.7), 3)
        spike(m, q, nail, [r * 0.72, r * 0.6, r * 0.4, 0.12], 'claw', (0, 1), aspect=0.55)
    k = 'th_' + n
    m.box(k, (0, 0, 0), (1.05, 1.1, 1.05), rot(0, 15, 0), 'skin')
    chain(m, k, [(0, 0, 0), (0, -2.2, 0)], [0.46, 0.4], 'skin')
    chain(m, k + 'b', [(0, 0, 0), (0, -2.0, 0)], [0.4, 0.32], 'skin')
    spike(
        m,
        k + 'b',
        curve((0, -1.7, -0.05), (0, -1, 0), 1.6, (0, -0.1, 0.6), 3),
        [0.32, 0.27, 0.18, 0.1],
        'claw',
        (0, 1),
        aspect=0.6,
    )


def legs(m):
    for s, n in SIDES:
        b = 'thigh_' + n
        prof = [(0, 1.3, 1.45, 0, 0), (0.5, 1.0, 1.1, 0, 0), (1, 0.85, 0.95, 0, 0)]
        limb(m, b, 6.8, prof, 'skin')
        fibres(m, b, 6.8, prof, 4, 0.34, 'skin', 26, 2)
        b = 'shin_' + n
        m.box(b, (0, 0.1, -0.5), (1.7, 1.9, 1.5), rot(4, 0, 0), 'skin', lv=0.06)
        prof = [(0, 0.8, 0.9, 0, 0), (0.35, 0.8, 1.05, 0, 0.2), (1, 0.6, 0.65, 0, 0)]
        limb(m, b, 6.9, prof, 'skin')
        fibres(m, b, 6.9, prof, 4, 0.26, 'skin', 40, 3)
        b = 'foot_' + n
        m.box(b, (0, -0.2, 0.3), (1.5, 1.7, 2.2), None, 'skin')
        m.box(b, (0, -0.55, -1.3), (1.9, 1.2, 2.4), rot(-8, 0, 0), 'skin')
        for i in range(4):
            x = s * (-0.85 + i * 0.56)
            r = (0.36, 0.3, 0.28, 0.24)[i]
            chain(
                m, 'toes_' + n, [(x * 0.9, -0.05, 0), (x * 1.15, -0.1, -1.5 + i * 0.15)], [r, r * 0.9], 'skin'
            )
            spike(
                m,
                'toes_' + n,
                [(x * 1.15, -0.05, -1.4 + i * 0.15), (x * 1.2, -0.2, -2.3 + i * 0.15)],
                [r * 0.7, 0.12],
                'claw',
                (0, 1),
            )


def gown(m):
    for i in range(12):
        a = math.radians(i * 30)
        out = np.array([math.sin(a), 0, math.cos(a)])
        strip = Strand(
            f'skirt_{i}', 'hips', out * (3.35, 0, 2.8) + (0, 16.5, 0.1), out, 4.1 + j(0.3), 3, 0.35, 0.05
        )
        ribbon(m, strands.add(m, strip), 2.6, j(6), 'cloth_flat')


# what loose hair and cloth slides over: bone, from, to, radius
BODIES = [
    ('head', (0, 4.8, -2.1), (0, 4.8, -0.3), 3.8),
    ('head', (-1.0, 2.2, -2.9), (1.0, 2.2, -2.9), 2.3),
    ('head', (0.1, 3.3, -5.4), (0.1, 3.6, -5.2), 1.3),
    ('jaw', (-0.9, -1.9, -3.1), (0.9, -1.9, -3.1), 1.9),
    ('neck1', (0, 0, 0), (0, 1.6, 0), 1.5),
    ('neck2', (0, 0, 0), (0, 1.6, 0), 1.5),
    ('chest', (-1.7, 5.3, 0.2), (1.7, 5.3, 0.2), 3.0),
    ('chest', (-1.3, 1.4, 0.1), (1.3, 1.4, 0.1), 2.9),
    ('spine2', (-0.9, 1.0, 0), (0.9, 1.0, 0), 2.2),
    ('hips', (-1.1, 0.2, 0.1), (1.1, 0.2, 0.1), 2.3),
]
for _, n in SIDES:
    BODIES += [
        ('arm_' + n, (0, 0.2, 0), (0, -3.6, 0), 1.75),
        ('arm_' + n, (0, -4.0, 0), (0, -11.0, 0), 1.1),
        ('forearm_' + n, (0, 0, 0), (0, -11.0, 0), 1.0),
        ('hand_' + n, (0, -0.6, 0), (0, -2.6, 0), 1.4),
        ('thigh_' + n, (0, 0, 0), (0, -6.8, 0), 1.5),
        ('shin_' + n, (0, 0, 0), (0, -6.6, 0), 1.05),
    ]


REST = dict(
    ankle_L=(-2.9, 1.9, -1.6),
    ankle_R=(3.1, 1.9, 1.8),
    wrist_L=(-8.6, 8.6, -5.0),
    wrist_R=(8.0, 9.4, -7.0),
)


def rest_pose(m):
    def put(name, r):
        m.bones[name].rot = kit.euler(r)

    for s, n in SIDES:
        world = m.matrices()
        u, low, w = kit.two_bone(
            m,
            world['hips'],
            'thigh_' + n,
            'shin_' + n,
            'foot_' + n,
            REST['ankle_' + n],
            (s * 0.3, 0, -1),
            True,
        )
        put('thigh_' + n, u)
        put('shin_' + n, low)
        put('foot_' + n, w.T @ rot(0, -s * 12, 0))
        u, low, w = kit.two_bone(
            m,
            world['clav_' + n],
            'arm_' + n,
            'forearm_' + n,
            'hand_' + n,
            REST['wrist_' + n],
            (s * 0.7, 0, 0.8),
        )
        put('arm_' + n, u)
        put('forearm_' + n, low)
        put('hand_' + n, w.T @ align_y((s * 0.05, -1, -0.12), 0, (-s * 0.55, 0, 0.8)))
    strands.settle(m)


def build():
    m = Model('nighthag', 4)
    skeleton(m)
    torso(m)
    neck(m)
    head(m)
    hair(m)
    arms(m)
    legs(m)
    gown(m)
    m.bodies = [(b, np.array(p, float), np.array(q, float), r) for b, p, q, r in BODIES]
    rest_pose(m)
    return m


def details(c):
    m, tx, rgb, dith = c['m'], c['T'], c['rgb'], c['dith']
    cube = tx['cube']
    names = np.array([q.name for q in m.cubes])[cube]
    bones = np.array([q.bone for q in m.cubes])[cube]
    mats, noise, smooth = c['mats'], c['noise'], paint.smooth
    pb = tx['pb']

    def blend(mask, pal, v, k=1.0):
        k = np.broadcast_to(k, len(rgb))[mask][:, None]
        vv = np.broadcast_to(v, len(rgb))[mask]
        rgb[mask] = rgb[mask] * (1 - k) + paint.ramp(paint.PAL[pal], vv, 12, dith[mask]) * k

    skin = mats == 'skin'
    h = pb - m.bones['head'].pivot
    on_head = np.isin(bones, ('head', 'jaw')) & skin
    # bruised rings around the eyes, dried blood around the mouth
    for s, _ in SIDES:
        d = np.sqrt((h[:, 0] - s * 1.55) ** 2 + (h[:, 1] - 4.5) ** 2 + (h[:, 2] + 5.0) ** 2)
        blend(on_head, 'dark', 0.55 * c['shade'], np.clip(1 - (d - 0.9) / 1.4, 0, 1) * 0.85)
    d = np.sqrt((h[:, 0] / 1.5) ** 2 + ((h[:, 1] - 0.6) / 1.5) ** 2 + ((h[:, 2] + 4.8) / 1.3) ** 2)
    blot = noise(pb * 1.4 + 5)
    blend(on_head, 'dried', c['v'] * 0.8, np.clip(1.5 - d, 0, 1) * (blot > 0.42) * 0.7)
    # veins
    for scale, off, pal, k in ((0.62, 31.0, 'dark', 0.42), (0.9, 77.0, 'gore', 0.22)):
        vein = np.abs(c['fbm'](pb * scale + off, 2) - 0.5)
        blend(skin & (vein < 0.016), pal, c['v'] * 0.8, k)
    part = np.array([q.part for q in m.cubes])[cube]
    blend(part == 'vein', 'dark', 1.3 * c['v'], 0.55)
    blend(part == 'crease', 'dark', 1.2 * c['v'], 0.4 * skin)
    blend((part == 'scab') & (blot > 0.40), 'dried', c['v'] * 0.8, 0.8)
    blend(part == 'wart', 'dried', c['v'], 0.35)
    blend(part == 'palmhollow', 'dark', 1.3 * c['v'], 0.45)
    blend((part == 'cuticle') & ~skin, 'dried', c['v'] * 0.7, 0.75)
    # hands and feet are nearly black, as if frozen off
    ends = np.array([b[0] in 'ft' and b[:2] != 'to' or b.startswith(('hand', 'toes', 'foot')) for b in bones])
    ends &= ~np.array([b.startswith(('forearm', 'thigh')) for b in bones])
    blend(skin & ends, 'dark', c['v'] * 1.0, 0.30 + 0.35 * c['tt'])
    fore = np.array([b.startswith('forearm') for b in bones])
    y = np.zeros(len(rgb))
    for n in 'LR':
        k = bones == 'forearm_' + n
        y[k] = (m.bones['forearm_' + n].pivot[1] - pb[k, 1]) / 11.4
    blend(skin & fore, 'dark', c['v'], smooth(0.45, 1.1, y + 0.25 * (noise(pb * 0.9) - 0.5)) * 0.38)
    # stains on the gown
    cl = np.char.startswith(mats.astype(str), 'cloth')
    st = noise(pb * 0.35 + 9)
    blend(cl & (st > 0.72), 'dried', c['v'] * 0.5, 0.35)

    # frayed strips; v runs along the whole strand, not just this piece of it
    flat = np.char.endswith(mats.astype(str), '_flat')
    hair_, cf = mats == 'hair_flat', mats == 'cloth_flat'
    fv = c['tt']
    x = tx['fuv'][:, 0] * tx['fsz'][:, 0]
    y = (pb @ np.array([0, 1.0, 0])) * 4
    sd = c['sd'].astype(int)
    col = np.floor(x * np.where(hair_, 4, 2))
    end = paint._hash(col, sd, col * 0 + 3)
    gap = paint._hash(col, sd, col * 0 + 9)
    hole = paint._hash(np.floor(x), np.floor(y / 5), sd)
    keep_hair = (fv < 0.45 + 0.55 * end) & ((gap > 0.18 + 0.25 * fv) | (fv < 0.10))
    keep_cloth = (fv < 0.62 + 0.38 * end) & ((hole > 0.10) | (fv < 0.35))
    v = (
        0.50
        - 0.12 * fv
        + 0.5 * (paint._hash(col, col * 0, sd) - 0.5)
        + 0.1 * (paint._hash(col, np.floor(y), sd) - 0.5)
    )
    rgb[hair_] = paint.ramp(paint.PAL['hair'], v[hair_], 12, dith[hair_])
    v = 0.60 - 0.30 * fv + 0.30 * (paint._hash(col, col * 0, sd) - 0.5) + 0.25 * (noise(pb * 0.8) - 0.5)
    rgb[cf] = paint.ramp(paint.PAL['cloth'], v[cf], 12, dith[cf])
    blend(cf & (st > 0.72), 'dried', v * 0.5, 0.35)
    c['alpha'][flat & ~np.where(hair_, keep_hair, keep_cloth)] = 0
