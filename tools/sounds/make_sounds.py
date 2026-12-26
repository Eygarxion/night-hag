#!/usr/bin/env python3
"""Every sound of the Night Hag, made from scratch: throats, strings, wood and cloth are physical models.

make_sounds.py [name ...] writes only the sounds whose names start like that.
The whispered lines in takes/ come from say.py.
"""

import json
import os
import sys

import numpy as np
import soundfile as sf

from dsp import *
from matter import *
from speech import Speech
from strings import player, section
from throat import AAH, EHH, MMM, OOH, SNARL, UHH, between, sing

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT') or os.path.join(HERE, '../../src/main/resources/assets/nighthag/sounds')

SOUNDS = {}


def sound(lufs, takes=1):
    """Marks a function that makes a sound: how loud it ends up, and how many versions of it there are."""

    def mark(f):
        SOUNDS[f.__name__] = (f, lufs, takes)
        return f

    return mark


def both(x):
    return np.stack([x, x], 1)


# ---- her voice


OPEN = (SNARL, UHH, OOH, EHH, AAH)

# measured out in a long search: what is left are the throats that are hard to tell from a real one
with open(os.path.join(HERE, 'throats.json')) as f:
    THROATS = json.load(f)


def opened(v):
    """0 shows the teeth, 4 is as wide as it goes."""
    i = min(int(v), 3)
    return between(OPEN[i], OPEN[i + 1], v - i)


def moves(t, length):
    top = t['pitch']
    up = length * t['rise']
    wide = max(up + 0.02, length * t['opens'])
    late = max(wide, length * 0.6) + 0.001
    pitch = [(0, top * t['start']), (up, top), (late, top * t.get('later', 0.88)), (length, top * t['fall'])]
    mouth = [(at, opened(v)) for at, v in zip((0, up, wide, length), t['mouth'])]
    force = [(0, 0), (t['attack'], 1), (max(length * t['hold'], t['attack'] + 0.02), 0.9), (length, 0)]
    return pitch, mouth, force


def cry(t, length=None, up=1.0, deep=1.0):
    length = length or t['length']
    pitch, mouth, force = moves(t, length)
    pitch = [(at, f * up) for at, f in pitch]
    wild = list(zip((0, length * 0.35, length), t['wild']))
    y = unit(sing(length, pitch, mouth, force, wild=wild, seed=t['seed'], **t['own']))
    if t['share'] * deep > 0:
        low = [(at, f * t['below']) for at, f in pitch]
        how = dict(tense=0.95, air=0.3, wet=0.2, flap=0.8, hiss=0.3, chest=0.08, chew=0.3)
        how |= dict(shake=0.08, sway=0.1, moods=0.3, gusts=0.3)
        y += t['share'] * deep * unit(sing(length, low, mouth, force, seed=t['seed'] + 9, **how, **t['deep']))
    return unit(y)


def roaring(t, length):
    pitch, mouth, force = moves(t, length)
    how = dict(wet=0.12, chest=0.1, chew=0.35, shake=0.08, sway=0.1, moods=0.3, gusts=0.38)
    y = unit(sing(length, pitch, mouth, force, seed=t['seed'], **how, **t['own']))
    above = [(at, f * t['above']) for at, f in pitch]
    how = dict(tense=0.9, air=0.4, wet=0.1, chew=0.15, moods=0.3, gusts=0.15, bright=6000)
    return unit(
        y + t['share'] * unit(sing(length, above, mouth, force, seed=t['seed'] + 31, **how, **t['stolen']))
    )


def shriek(length, pitch, mouth, seed, size=14.5, force=None, **how):
    if force is None:
        force = [(0, 0), (0.03, 1), (length * 0.8, 0.95), (length, 0)]
    usual = dict(tense=0.8, wild=[(0, 0.1), (length * 0.35, 0.6), (length, 0.8)], air=0.5, wet=0.2)
    usual |= dict(flap=0.65, flaprate=70, hiss=0.4, bright=6000, chew=0.2, moods=0.25, gusts=0.2)
    return unit(sing(length, pitch, mouth, force, size=size, seed=seed, **(usual | how)))


def below(length, pitch, mouth, seed, size=27, force=None, **how):
    if force is None:
        force = [(0, 0), (0.05, 1), (length * 0.8, 0.9), (length, 0)]
    usual = dict(tense=0.95, wild=0.8, air=0.3, wet=0.2, flap=0.8, flaprate=34, hiss=0.3, bright=2000)
    usual |= dict(chest=0.08, chew=0.35, shake=0.08, sway=0.1, moods=0.3, gusts=0.35)
    return unit(sing(length, pitch, mouth, force, size=size, seed=seed, **(usual | how)))


def rattling(phrases, seed, air=0.12, size=14.5):
    """The voice of someone who has been dead for a while: single loose slaps of the vocal folds.

    phrases: (start, end, slaps per second at the start and at the end, mouth at the start and at the end, level)
    """
    y = np.zeros(secs(max(p[1] for p in phrases)))
    for i, (a, b, r0, r1, m0, m1, level) in enumerate(phrases):
        n = b - a
        rate = [(0, r0), (n * 0.4, (r0 * r1) ** 0.5 * 1.1), (n, r1)]
        force = [(0, 0), (min(0.05, n * 0.2), 1), (n * 0.75, 0.8), (n, 0)]
        how = dict(tense=0.75, wild=0.65, air=air, wet=0.4, hiss=0.5, shake=0.08, gusts=0.3, bright=4500)
        x = sing(n, rate, [(0, m0), (n, m1)], force, size=size, seed=seed + i, **how)
        put(y, unit(hp(x, 380)), a, level)
    return y


def inhale(length, seed, start=UHH, end=EHH, loose=0.2, size=17.5):
    force = [(0, 0.03), (length * 0.7, 1), (length * 0.95, 0.8), (length, 0)]
    how = dict(
        voice=0,
        air=7,
        hiss=0.9,
        flap=loose,
        flaprate=[(0, 30), (length, 56)],
        wet=0.2,
        gusts=0.14,
        bright=5500,
    )
    return unit(sing(length, 120, [(0, start), (length, end)], force, size=size, seed=seed, **how))


def exhale(length, seed, start=EHH, end=UHH, loose=0.2, size=14.7):
    force = [(0, 0), (length * 0.16, 1), (length * 0.6, 0.5), (length, 0)]
    how = dict(voice=0.06, tense=0.4, wild=0.8, air=6, hiss=1.1, flap=loose, wet=0.2, gusts=0.15, bright=4200)
    how['flaprate'] = [(0, 34), (length, 17)]
    return unit(
        sing(length, [(0, 95), (length, 60)], [(0, start), (length, end)], force, size=size, seed=seed, **how)
    )


def stab(length, notes, seed=0, press=0.95):
    return section(length, notes, seed, press=press, speed=[(0, 1.7), (0.2, 1), (length, 0.3)], vibrato=0.05)


@sound(-8.5, 2)
def scream_close(i):
    total, start, end = 4.4, 0.285, 2.13
    y = np.zeros((secs(total), 2))
    k = secs(end - start)
    own = THROATS['scream'][i]
    loud = fit(pan(cry(own, end - start), 0.08), k)
    loud += 0.22 * fit(pan(cry(THROATS['scream'][i + 2], end - start, 1.03, 0), -0.8), k)
    loud += 0.3 * fit(wide(roaring(THROATS['roar'][i] | dict(rise=0.05, opens=0.2), end - start), 9, 15), k)
    put(
        loud,
        stab(0.9, (70, 71, 76, 77.4), 5 + i) * env(secs(0.9), (0, 1), (0.2, 0.4), (0.9, 0))[:, None],
        0,
        0.22,
    )
    put(loud, both(boom(120, 36, 0.8)), 0, 0.3)
    loud = unit(fade(peak(loud, 3100, 3, 0.8), 0.001, 0.012))
    room = verb(loud, 'hall', 1.0, 9)[len(loud) :]
    put(y, verb(loud, 'bedroom', 0.28)[: len(loud)], start)
    put(y, pan(inhale(0.262, 5 + i), 0.25), 0.0, 0.12)
    # she is gone, only the ears still ring
    n = secs(total - end)
    u = np.arange(n) / SR
    whistle = sum(g * np.sin(2 * np.pi * f * u) for f, g in ((5230, 1), (5291, 0.6), (7411, 0.3)))
    whistle *= env(n, (0, 0), (0.08, 1), (0.9, 0.5), (total - end, 0))
    put(y, np.stack([whistle, np.roll(whistle, 400)], 1), end, 0.012)
    put(y, fade(room[:n], 0.001, 0.8), end, 0.16)
    return y


@sound(-9, 2)
def scream(i):
    y = np.zeros(secs(0.285 + 1.845))
    put(y, inhale(0.262, 5 + i), 0, 0.2)
    put(y, cry(THROATS['scream'][i], 1.845), 0.285)
    put(y, roaring(THROATS['roar'][i] | dict(rise=0.05, opens=0.2), 1.845), 0.285, 0.2)
    return mono(verb(y, 'bedroom', 0.4))


@sound(-9.5, 2)
def burst(i):
    y = np.zeros((secs(1.3), 2))
    n = 0.66
    put(y, wide(cry(THROATS['attack'][i], n)), 0.02, 1.1)
    put(
        y,
        wide(roaring(THROATS['roar'][1 - i] | dict(rise=0.08, opens=0.2, start=0.8), n), 8, 13),
        0.0,
        (0.5, 0.7)[i],
    )
    k = secs(0.45)
    rip = unit(cloth(k, env(k, (0, 0.4), (0.06, 1), (0.45, 0)), 100 + i)) + 0.5 * whoosh(
        0.45, 300, 6000, 0.3, 101 + i
    )
    put(y, pan(rip, 0.5), 0.0, 0.3)
    for t, size in ((0.0, 2.4), (0.07, 1.7), (0.12, 2.9)):
        put(y, pan(tap(size, 104 + i + int(t * 100), 0.8), 0.4), t, 0.4)
    put(y, pan(thump(80, 0.35, 108 + i, 0.06, 1.0, 0.004), 0.3), 0, 0.3)
    put(y, both(boom(100, 40, 0.5)), 0, 0.3)
    return verb(y, 'bedroom', 0.25)


def throwing(i):
    """It builds up while she lifts him, and tears open at 0.36 s when she throws."""
    n = 1.32
    t = THROATS['roar'][i]
    big = roaring(t | dict(rise=0.27, opens=0.33, start=0.55, hold=max(t['hold'], 0.75)), n)
    own = np.zeros(len(big))
    put(own, cry(THROATS['scream'][(0, 3)[i]], n - 0.33, 0.92, 0), 0.33)
    return big, own


@sound(-8.5, 2)
def roar_close(i):
    big, own = throwing(i)
    n = len(big) + secs(0.03)
    y = np.zeros((n, 2))
    put(y, wide(big, 7, 14), 0, 1.0)
    put(y, wide(own, 12, 9), 0, 0.3)
    u = np.arange(n) / SR
    rumble = np.sin(2 * np.pi * 41 * u) * (0.6 + 0.4 * wander(n, 14, 3))
    rumble *= env(n, (0, 0.2), (0.36, 1), (1.1, 0.8), (1.35, 0))
    y = squash(y, 0.85) + 0.18 * rumble[:, None]
    return verb(peak(y, 2600, 3), 'bedroom', 0.25)


@sound(-10, 2)
def roar(i):
    big, own = throwing(i)
    return mono(verb(squash(big + 0.25 * own, 0.85), 'bedroom', 0.35))


@sound(-13, 3)
def attack(i):
    return mono(verb(cry(THROATS['attack'][i]), 'bedroom', 0.3))


@sound(-13, 3)
def hurt(i):
    return mono(verb(cry(THROATS['hurt'][i]), 'bedroom', 0.3))


@sound(-12)
def death(i):
    y = np.zeros(secs(3.4))
    put(y, cry(THROATS['scream'][3] | dict(fall=0.3, hold=0.72), 1.6, 1.0, 1.4), 0)
    phrases = [
        (0, 0.75, 34, 17, AAH, UHH, 1),
        (0.85, 1.35, 26, 14, EHH, UHH, 0.7),
        (1.5, 2.1, 19, 8, UHH, OOH, 0.45),
    ]
    put(y, rattling(phrases, 228), 1.45, 0.5)
    put(y, exhale(1.4, 232), 1.75, 0.14)
    return mono(verb(y, 'cellar', 0.25))


@sound(-17, 3)
def laugh(i):
    t = THROATS['laugh'][i]
    seed, count = t['seed'], t['count']
    g = rng(seed)
    y = np.zeros(secs(3.4))
    at = 0.05
    for k in range(count):
        u = k / (count - 1)
        late = 1 + t['slower'] * k
        on = t['on'] * late * g.uniform(0.93, 1.07)
        top = t['pitch'] * (1 - (1 - t['drop']) * u) * (1 + t['uneven'] * g.uniform(-1, 1))
        top *= 1 + t['swell'] * np.sin(np.pi * u)
        n = on + t['off'] * late * g.uniform(0.93, 1.07)
        pitch = [(0, top), (on * 0.3, top * t['jump']), (on, top * 0.8), (n, top * 0.7)]
        a, b, c = (opened(v) for v in t['mouth'])
        mouth = [(0, a), (on * 0.35, b), (on, c), (n, c)]
        force = [(0, 0.2), (on * 0.2, 1), (on * 0.7, 0.7), (on, 0.35), (n, 0.1)]
        voice = [(0, 0), (on * 0.1, 0.6), (on * 0.25, 1), (on * 0.8, 1), (on, 0), (n, 0)]
        air = [(0, t['air'] + 4 * t['between']), (on * 0.3, t['air']), (on, t['air']), (n, t['air'] + 1.5)]
        how = dict(voice=voice, wild=min(1, t['wild'] + t['more'] * k), moods=0.2, gusts=0.15, chew=0.1)
        put(
            y,
            unit(sing(n, pitch, mouth, force, air=air, seed=seed + k, **how, **t['own'])),
            at,
            t['fade'] ** k,
        )
        # and something under it that laughs along
        low = [(p, f * 0.5) for p, f in pitch]
        how |= dict(size=25, bright=2500, flap=0.5, flaprate=36, tense=0.9)
        put(
            y, unit(sing(n, low, mouth, force, air=0.3, seed=seed + 40 + k, **how)), at, 0.22 * t['fade'] ** k
        )
        at += n
    put(y, inhale(0.6, seed + 90, OOH, EHH, 0.3), at + 0.05, 0.2)
    return mono(verb(y, 'bedroom', 0.35))


@sound(-18)
def rattle(i):
    parts = [
        (0, 0.62, 30, 14, AAH, UHH, 0.6),
        (0.78, 1.5, 35, 15, AAH, OOH, 0.8),
        (1.66, 2.08, 26, 14, EHH, UHH, 0.6),
        (2.18, 3.05, 20, 72, OOH, AAH, 1),
    ]
    y = rattling(parts, 500)
    put(y, inhale(0.86, 142, loose=0.4), 2.18, 0.25)
    return fade(mono(verb(y, 'skull', 0.35)), 0.01, 0.02)


@sound(-20, 3)
def breath(i):
    t = THROATS['breath'][i]
    a, b = dict(t['inhale']), dict(t['exhale'])
    n, m = a.pop('length'), b.pop('length')
    start, end = (opened(v) for v in a.pop('mouth'))
    level = a.pop('level')
    y = np.zeros(secs(n + m + t['gap'] + 0.15))
    rate = a.pop('flaprate')
    force = [(0, 0.03), (n * 0.7, 1), (n * 0.95, 0.8), (n, 0)]
    how = dict(
        voice=0,
        air=7,
        wet=t['wet'],
        gusts=t['gusts'],
        seed=t['seed'],
        flaprate=[(0, rate * 0.7), (n, rate * 1.3)],
    )
    put(y, unit(sing(n, 120, [(0, start), (n, end)], force, **how, **a)), 0, level)
    start, end = (opened(v) for v in b.pop('mouth'))
    top, rate = b.pop('peak'), b.pop('flaprate')
    force = [(0, 0), (m * top, 1), (m * 0.6, 0.5), (m, 0)]
    how = dict(tense=0.4, wild=0.8, air=6, wet=t['wet'], gusts=t['gusts'], seed=t['seed'] + 1)
    how['flaprate'] = [(0, rate * 1.4), (m, rate * 0.7)]
    put(y, unit(sing(m, [(0, 95), (m, 60)], [(0, start), (m, end)], force, **how, **b)), n + t['gap'])
    # it never quite empties
    put(y, rattling([(0, 0.4, 24, 13, EHH, UHH, 1)], t['seed'] + 2, 0.5), n + t['gap'] + m * 0.45, 0.1)
    return mono(verb(fade(y, 0.01, 0.15), 'skull', 0.25))


# ---- whispers in the head


LINES = ('asleep', 'under', 'down', 'heart', 'scream', 'move', 'wake', 'mine')


def whispered(name, throat=1.0, slow=1.1, sharp=3):
    s = Speech.take(name)
    at = np.linspace(0, s.n - 1.001, int(s.n * slow))
    return unit(hp(s.say(at, 0, throat=throat, bright=sharp, breath=1.0), 320, 3))


def murmur(length, seed):
    n = secs(length)
    y = np.zeros((n, 2))
    g = rng(seed)
    for k in range(9):
        x = whispered(LINES[g.integers(8)] + '_' + 'ab'[k % 2], g.uniform(0.8, 1.15), 1.0)
        if k % 3 == 0:
            x = x[::-1]
        put(y, pan(lp(x, 3500), g.uniform(-1, 1)), g.uniform(-0.6, length - 0.6), g.uniform(0.3, 1))
    return unit(y)


def whisper_mix(name, seed, close):
    sharp = 4 if close else 2.5
    a = whispered(name + '_a', 0.94, 1.06, sharp)
    b = whispered(name + '_b', 0.8, 1.0)
    b = whispered(name + '_b', 0.8, len(a) / len(b), sharp)
    length = max(len(a), len(b)) / SR + 1.4
    n = secs(length)
    y = np.zeros((n, 2))
    side = 1 if seed % 2 else -1
    start = 0.55
    way = side * np.linspace(0.95, 0.35 if close else -0.9, max(len(a), len(b)))
    put(y, around(a, way[: len(a)]), start, 1.0)
    put(y, around(b, -0.8 * way[: len(b)]), start, 0.15)
    s = swell(a, 'hall', 0.5, seed)
    put(y, s * (1 - 0.5 * side, 1 + 0.5 * side), start - 0.5, 0.12)
    far = env(n, (0, 0), (0.6, 1), (length - 0.6, 1), (length, 0))
    put(y, murmur(length, seed) * far[:, None], 0, 0.03 if close else 0.045)
    if close:
        y = peak(y, 200, 3)
    return fade(verb(y, 'skull' if close else 'bedroom', 0.15 if close else 0.28), 0.05, 0.4)


@sound(-21, 4)
def whisper(i):
    return whisper_mix(LINES[i], 200 + i, False)


@sound(-16, 4)
def whisper_close(i):
    return whisper_mix(LINES[4 + i], 210 + i, True)


# ---- fear


def glass(n, seed, partials=(613, 877, 1291, 1777, 2309, 3121)):
    y = np.zeros((n, 2))
    for k, f in enumerate(partials):
        bend = 1 + 0.006 * wander(n, 0.9, seed + k)
        for ear, d in ((0, 0.9985), (1, 1.0015)):
            p = 2 * np.pi * np.cumsum(f * d * bend) / SR
            y[:, ear] += np.sin(p) * (0.5 + 0.5 * wander(n, 1.7, seed + 9 * k + ear)) / (k + 1.5)
    return unit(y)


@sound(-27)
def drone(i):
    length, cross = 14.0, 3.0
    n = secs(length + cross)
    y = np.zeros((n, 2))
    # one bowed note each, stretched until nothing is left of the bow
    for i, (note, side, level) in enumerate(
        (
            (38, 0, 0.8),
            (50, -0.6, 0.5),
            (56.4, 0.6, 0.45),
            (57.3, -0.3, 0.4),
            (68.6, 0.8, 0.22),
            (74.4, -0.8, 0.16),
        )
    ):
        x = smear(player(5, note, 1 + i, 0.5, place=0.06, vibrato=0.05), length + cross, i, 16384)
        slow = 0.55 + 0.45 * wander(n, 0.22, 20 + i)
        y += level * pan(unit(lp(x, 2400)) * slow, side)[:n]
    y += 0.08 * glass(n, 5) * (0.3 + 0.7 * np.abs(wander(n, 0.4, 6)))[:, None]
    wind = lp(np.stack([white(n, 7), white(n, 8)], 1), 300, 1)
    y += 0.1 * unit(wind) * (0.6 + 0.4 * wander(n, 0.35, 9))[:, None]
    u = np.arange(n) / SR
    y += 0.2 * (np.sin(2 * np.pi * 36.7 * u) * np.sin(2 * np.pi * 0.21 * u) ** 2)[:, None]
    k = secs(cross)
    t = np.linspace(0, np.pi / 2, k)[:, None]
    out = y[: n - k].copy()
    out[:k] = out[:k] * np.sin(t) + y[n - k :] * np.cos(t)
    return out


@sound(-16)
def riser(i):
    hit_, length = 4.56, 5.6
    n = secs(hit_)
    creep = lambda a, up: [(0, a), (1.5, a + 0.1), (3.4, a + 0.35 * up), (hit_, a + up)]
    harder = [(0, 0.35), (2.4, 0.55), (hit_, 1.0)]
    faster = [(0, 5), (hit_, 14)]
    notes = [
        creep(a, up) for a, up in ((57, 2.4), (58.1, 3.1), (62.9, 2.2), (64, 3.4), (69.2, 3.0), (70.1, 4.2))
    ]
    y = 0.9 * section(
        hit_, notes, 220, each=2, press=harder, tremolo=faster, place=[(0, 0.1), (hit_, 0.035)], vibrato=0.05
    )
    y *= env(n, (0, 0.03), (1.0, 0.08), (2.4, 0.22), (3.6, 0.5), (hit_, 1.0))[:, None]
    low = section(hit_, [creep(31, 1.5), creep(31.3, 1.8)], 240, 0.3, 1, press=harder, size=1.5, vibrato=0.03)
    y += lp(low, 420) * env(n, (0, 0.05), (2.0, 0.35), (hit_, 0.9))[:, None]
    y += glass(n, 241) * (env(n, (0, 0.02), (2, 0.05), (hit_, 0.22)))[:, None]
    air = np.stack([whoosh(1.5, 180, 7000, 0.985, 242), whoosh(1.5, 180, 7000, 0.985, 243)], 1)
    put(y, air, hit_ - 1.5, 0.5)
    out = np.zeros((secs(length), 2))
    put(out, fade(y, 0.01, 0.006), 0)
    put(out, both(boom(75, 30, 0.9)), hit_, 0.8)
    tail = verb(y[-secs(0.3) :], 'cellar', 1.0)[secs(0.3) :]
    put(out, fade(tail[: secs(length - hit_)], 0.001, 0.5), hit_, 0.12)
    return out


@sound(-14.5)
def riser_face(i):
    """The other one: she comes up from under the bed at 1.05 s and the strings see it first."""
    end = 4.22
    y = np.zeros((secs(end), 2))
    see = 1.04
    hush = glass(secs(see), 250, (2093, 2217, 3136, 3322)) * env(secs(see), (0, 0), (see, 1))[:, None]
    put(y, hush, 0, 0.1)
    e = env(secs(2.6), (0, 0), (0.012, 1), (0.35, 0.5), (2.6, 0))[:, None]
    put(y, stab(2.6, (45, 46.1, 51, 57.2, 58.3, 63.1, 70.2, 71.4), 251) * e, see, 1.0)
    put(y, both(boom(95, 34, 1.4)), see, 0.6)
    t0 = 1.5
    k = end - t0
    creep = lambda a, up: [(0, a), (1.6, a + 0.15 * up), (k, a + up)]
    notes = [
        creep(a, up) for a, up in ((69.3, 2.2), (70.4, 3.1), (75.2, 4.3), (76.1, 3.3), (57.4, 2.1), (58.5, 3))
    ]
    how = dict(press=[(0, 0.5), (k, 1.0)], tremolo=[(0, 7), (k, 17)], place=[(0, 0.08), (k, 0.03)])
    grow = env(secs(k), (0, 0.05), (1.2, 0.28), (k, 1.0))[:, None]
    put(y, section(k, notes, 260, **how) * grow, t0, 0.8)
    put(y, murmur(k, 280) * env(secs(k), (0, 0), (1.5, 0.4), (k, 1))[:, None], t0, 0.3)
    # a pulse that gets faster
    t, gap = 1.7, 0.42
    while t < end - 0.05:
        put(y, both(boom(68, 40, 0.3, 0.03)), t, 0.2 + 0.25 * (t - 1.7) / 2.5)
        t += gap
        gap *= 0.87
    out = np.zeros((secs(end + 0.03), 2))
    put(out, fade(y, 0.02, 0.008), 0)
    return out


@sound(-17)
def heartbeat(i):
    y = np.zeros(secs(0.62))
    for t, f, g in ((0.0, 58, 1.0), (0.235, 74, 0.62)):
        n = secs(0.3)
        u = np.arange(n) / SR
        p = np.sin(2 * np.pi * np.cumsum(f * (0.62 + 0.75 * np.exp(-u / 0.028))) / SR) * np.exp(-u / 0.062)
        p += 0.35 * lp(white(n, int(f)), 190) * np.exp(-u / 0.03)
        p += 0.1 * bp(white(n, 3), 200, 700) * np.exp(-u / 0.018)
        put(y, fade(p, 0.006, 0.05), t, g)
    return sat(lp(y, 900), 1.8)


# ---- the room


# seed, how many, how long, slips per second at the start, in the middle and at the end, then the wood itself
CREAKS = (
    (523, 2, 0.25, (900, 1100, 63), dict(size=1.7, wobble=0.043, jitter=0.018, dark=0.2, decay=0.6), 0.032),
    (483, 1, 0.22, (84.5, 342, 84.9), dict(size=2.3, wobble=0.14, jitter=0.04, dark=0.62, decay=0.11), 0.058),
    (333, 2, 0.33, (900, 1100, 112), dict(size=1.3, wobble=0.24, jitter=0.0031, dark=0.5, decay=0.37), 0.038),
)


@sound(-21, 3)
def creak(i):
    seed, count, length, slips, wood, gap = CREAKS[i]
    g = rng(seed)
    y = np.zeros(secs(1.1))
    at = 0.03
    for k in range(count):
        n = length * g.uniform(0.6, 1.2)
        start, middle, end = (v * g.uniform(0.8, 1.25) for v in slips)
        x = hinge(n, [(0, start), (n * 0.4, middle), (n, end)], seed + k, **wood)
        put(y, unit(x), at, g.uniform(0.6, 1))
        at += n + gap
    return mono(verb(fade(y, 0.01, 0.1), 'under', 0.35))


@sound(-19, 2)
def scratch(i):
    length = 1.5
    seed, count, gap, swing, hurry, chatter = (
        (355, 3, 0.066, 0.82, 0.8, 120),
        (782, 3, 0.053, 1.1, 0.88, 107),
    )[i]
    g = rng(seed)
    v = np.zeros(secs(length))
    stroke = (length - 0.08) / count - gap
    for k in range(count):
        n = secs(stroke * g.uniform(0.8, 1))
        at = secs(0.03 + k * (stroke + gap))
        v[at : at + n] = (
            np.sin(np.linspace(0, np.pi, n)) ** swing * np.linspace(1, 0.6, n) * g.uniform(0.7, 1)
        )
    return mono(verb(nails(length, v, seed, 2, hurry, chatter), 'under', 0.35))


def palm(seed, f=95, body=0.05):
    n = secs(0.2)
    skin = bp(white(n, seed), 400, 2600, 1) * np.exp(-np.arange(n) / SR / 0.014)
    y = thump(f, 0.4, seed + 1, body, 0.8, 0.005)
    return unit(put(y, unit(skin), 0, 1.6))


@sound(-19, 2)
def taps(i):
    y = np.zeros(secs(0.75))
    for k in range(4):
        t = 0.02 + 0.1 * k + (0, 0.006, -0.004, 0.01)[(k + i) % 4]
        put(y, palm(310 + 5 * k + 20 * i, 130 + 9 * k, 0.03), t, 0.55)
        put(y, tap(1.4 - 0.1 * k, 312 + k + 9 * i, 0.2), t, 0.22)
        put(y, unit(debris(secs(0.03), 900, 2500, 8000, seed=314 + k + 10 * i)), t, 0.08)
    return mono(verb(y, 'bedroom', 0.18))


@sound(-22, 2)
def drag(i):
    n = secs(1.6)
    y = cloth(n, env(n, (0, 0), (0.15, 0.8), (1.35, 1), (1.6, 0)), 320 + i)
    for k, t in enumerate(np.arange(0.05, 1.45, 1 / 7.6)):
        put(y, palm(330 + k + 20 * i, 150 + 11 * (k % 3), 0.02), t, 0.35)
        put(y, tap(1.5, 340 + k, 0.1), t + 0.012, 0.05)
    return mono(verb(fade(y, 0.02, 0.15), 'bedroom', 0.12))


def victim(length, pitch, seed, force=None, **how):
    if force is None:
        force = [(0, 0), (0.05, 1), (length * 0.75, 0.9), (length, 0)]
    usual = dict(tense=0.85, wild=0.25, air=0.35, nose=1.0, shake=0.025, sway=0.06, moods=0.2, gusts=0.25)
    x = unit(sing(length, pitch, MMM, force, size=17, seed=seed, **(usual | how)))
    # some of it gets out between the fingers
    n = len(x)
    leak = bp(x, 700, 2600) * np.clip(wander(n, 11, seed), 0, 1)
    return unit(lp(x, 900) + 0.6 * leak)


@sound(-15)
def grab(i):
    y = np.zeros(secs(1.1))
    put(y, palm(350, 105, 0.045), 0, 1.0)
    put(y, squelch(0.12, 352, 300, 1200), 0.015, 0.12)
    put(y, victim(0.9, [(0, 190), (0.12, 330), (0.5, 270), (0.9, 170)], 355), 0.05, 0.75)
    k = secs(0.5)
    put(y, unit(cloth(k, env(k, (0, 1), (0.5, 0)), 356)), 0, 0.25)
    return mono(verb(squash(y, 0.7), 'skull', 0.25))


@sound(-17, 4)
def muffled(i):
    length = (0.75, 0.8, 0.6, 0.95)[i]
    seed = 360 + 9 * i
    pitch = (
        [(0, 170), (0.2, 300), (0.75, 190)],
        [(0, 150), (0.3, 250), (0.5, 330), (0.8, 180)],
        [(0, 220), (0.1, 360), (0.6, 200)],
        [(0, 180), (0.2, 340), (0.45, 210), (0.65, 310), (0.95, 150)],
    )[i]
    y = np.zeros(secs(length + 0.2))
    put(y, victim(length, pitch, seed), 0.03)
    n = len(y)
    put(y, unit(cloth(n, env(n, (0, 0.3), (0.1, 1), (length + 0.2, 0)), seed + 1)), 0, 0.3)
    put(y, palm(seed + 3, 100), 0.05, 0.35)
    put(y, hinge(0.22, [(0, 260), (0.22, 430)], seed + 5, 1.5), 0.08, 0.1)
    return mono(verb(squash(y, 0.7), 'skull', 0.2))


@sound(-17, 3)
def slap(i):
    y = np.zeros(secs(0.7))
    put(y, palm(400 + 7 * i, 88 + 6 * i, 0.07), 0, 1.0)
    for k in range(3):
        put(y, tap(1.3 - 0.15 * k, 402 + k + 7 * i, 0.1), 0.012 + 0.011 * k, 0.14)
    put(y, hinge(0.3, [(0, 480), (0.3, 240)], 405 + i, 1.5), 0.07, 0.12)
    return mono(verb(y, 'bedroom', 0.2))


@sound(-15, 4)
def crack(i):
    y = np.zeros(secs(0.85))
    g = rng(420 + i)
    t = 0.0
    for k in range((2, 3, 2, 3)[i]):
        joint = unit(snap(g.uniform(0.5, 0.8), 421 + 10 * i + k, int(g.integers(3, 7)), 1.5))
        put(y, joint, t, 1.0 if k == 0 else g.uniform(0.35, 0.9))
        put(y, thump(150, 0.15, 425 + k + 10 * i, 0.012, 1.0, 0.0015), t, 0.2)
        t += g.uniform(0.085, 0.2)
    return mono(verb(squash(y, 0.5), 'skull', 0.08))


@sound(-13)
def throw(i):
    y = np.zeros(secs(1.0))
    put(y, whoosh(0.62, 110, 3800, 0.34, 440), 0, 0.9)
    put(y, whoosh(0.35, 500, 7000, 0.4, 441), 0.05, 0.35)
    n = secs(0.5)
    put(y, unit(cloth(n, env(n, (0, 0.4), (0.12, 1), (0.5, 0)), 442)), 0.02, 0.4)
    # you
    pitch = [(0, 260), (0.12, 430), (0.5, 360), (0.72, 250)]
    yell = shriek(0.72, pitch, [(0, UHH), (0.1, AAH), (0.72, OOH)], 443, 17, wild=0.25, flap=0.2)
    put(y, yell, 0.08, 0.4)
    put(y, unit(boom(110, 45, 0.4)), 0, 0.5)
    return mono(verb(y, 'bedroom', 0.25))


@sound(-13, 2)
def thud(i):
    y = np.zeros(secs(0.95))
    put(y, thump(64, 0.5, 450 + i, 0.09, 1.2, 0.006), 0, 1.0)
    put(y, unit(plank(hit(0.4, 0.004, 452 + i, 0.4), 2.6, 453 + i, 20, 90, 1400, 1.0, 0.8)), 0.003, 0.7)
    n = secs(0.3)
    put(y, unit(debris(n, env(n, (0, 500), (0.3, 0)), 300, 2500, (0.001, 0.006), 455 + i)), 0.02, 0.2)
    put(y, palm(457 + i, 90), 0.13 + 0.03 * i, 0.5)
    k = secs(0.4)
    put(y, unit(cloth(k, env(k, (0, 1), (0.4, 0)), 459 + i)), 0, 0.25)
    put(y, unit(boom(85, 38, 0.5)), 0, 0.45)
    return mono(verb(y, 'bedroom', 0.3))


@sound(-15)
def gasp(i):
    t = THROATS['gasp'][0]
    n = t['length']
    y = np.zeros(secs(2.4))
    mouth = [(at, opened(v)) for at, v in zip((0, n * 0.4, n), t['mouth'])]
    force = [(0, 0.05), (n * t['peak'], 1), (n * 0.85, 0.8), (n, 0)]
    put(y, unit(sing(n, list(zip((0, n), t['pitch'])), mouth, force, seed=t['seed'], **t['own'])), 0, 0.9)
    at = n + 0.14
    for k, (a, g) in enumerate(((0.38, 0.75), (0.27, 0.4), (0.35, 0.55), (0.25, 0.32), (0.32, 0.3))):
        x = inhale(a, 472 + k, loose=0) if k % 2 else exhale(a, 472 + k, AAH, UHH, 0.05, 16.5)
        put(y, fade(x, 0.03, 0.06), at, g)
        at += a + 0.03
    return mono(verb(squash(y, 0.7), 'bedroom', 0.12))


@sound(-20, 4)
def step(i):
    y = np.zeros(secs(0.35))
    put(y, palm(480 + 5 * i, 105 + 8 * i, 0.035), 0, 1.0)
    put(y, unit(plank(hit(0.25, 0.003, 482 + i, 0.4), 2.2, 483 + i, 16, 110, 1200, 0.7, 0.8)), 0.002, 0.45)
    put(y, squelch(0.13, 485 + i, 400, 1900), 0.006, 0.25)
    put(y, tap(1.0, 487 + i, 0.1), 0.03, 0.08)
    return mono(verb(fade(y, 0.001, 0.06), 'bedroom', 0.15))


@sound(-18, 3)
def swipe(i):
    n = secs(0.4)
    v = (6.8, 7.4, 6.2)[i] * np.exp(-0.5 * ((np.linspace(0, 1, n) - 0.42) / 0.15) ** 2)
    y = cut(0.4, v, (1.0, 0.8, 0.65, 0.5), 490 + i)
    k = secs(0.3)
    y[:k] += 0.12 * unit(cloth(k, env(k, (0, 0), (0.12, 1), (0.3, 0)), 495 + i))
    return mono(verb(y, 'bedroom', 0.15))


@sound(-15, 2)
def vanish(i):
    y = np.zeros((secs(1.5), 2))
    t = THROATS['attack'][i]
    put(y, pan(cry(t | dict(fall=0.3), 0.4, 0.75), 0), 0, 0.5)
    back = cry(THROATS['scream'][i + 1], 0.5, 0.9)
    back = verb(back, 'hall', 1.0, i)
    back = unit(fade(back[secs(0.4) : secs(1.3)], 0.002, 0.4))[::-1]
    put(y, back * env(len(back), (0, 0.2), (0.9, 1))[:, None], 0.1, 0.7)
    put(y, pan(whoosh(1.0, 60, 2600, 0.86, 514 + i), 0), 0.03, 0.8)
    put(y, both(boom(70, 28, 0.6)), 0.9, 0.6)
    return mono(verb(y, 'cellar', 0.25))


@sound(-12, 2)
def appear(i):
    y = np.zeros(secs(1.25))
    put(y, unit(snap(1.2, 520 + i, 4)), 0, 0.4)
    put(y, unit(snap(0.9, 524 + i, 3)), 0.07, 0.25)
    t = THROATS['roar'][i]
    put(y, roaring(t | dict(rise=0.15, opens=0.25), 0.7), 0.02, 0.9)
    put(y, cry(THROATS['attack'][2 - i], 0.6, 0.6, 0), 0.02, 0.45)
    put(y, rattling([(0, 0.8, 40, 16, AAH, UHH, 1)], 540 + i), 0.3, 0.25)
    put(y, unit(boom(105, 36, 0.8)), 0, 0.3)
    return mono(verb(squash(y, 0.65), 'cellar', 0.3))


# ----


def save(name, x):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + '.ogg')
    for _ in range(3):
        # the encoder overshoots on hard transients and the game would clip that
        sf.write(path, x.astype(np.float32), SR, format='OGG', subtype='VORBIS')
        top = np.abs(sf.read(path)[0]).max()
        if top <= 0.97:
            break
        x = x * 0.95 / top


if __name__ == '__main__':
    wanted = tuple(sys.argv[1:])
    for name, (make, lufs, takes) in SOUNDS.items():
        if wanted and not name.startswith(wanted):
            continue
        for i in range(takes):
            save(name if takes == 1 else f'{name}_{i + 1}', master(make(i), lufs))
        print(name, takes, flush=True)
