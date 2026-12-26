"""Cellos and violins for the nerves: a bow that sticks to a string and slips, and the box behind it."""

import numpy as np
from scipy.signal import resample_poly

from dsp import SR, pan, put, ring, rng, secs, unit, wander
from native import call
from throat import RATE, _curve

# where the wood of a cello rings, how long and how strong
BOX = (98, 172, 196, 224, 302, 383, 470, 566, 700, 860, 1040, 1300, 1650, 2050, 2450, 2900, 3500, 4300)
RINGS = (14, 28, 30, 26, 24, 22, 20, 20, 18, 18, 16, 14, 12, 10, 9, 8, 7, 6)
LOUD = (0.8, 1.2, 1.3, 1.1, 0.8, 0.9, 0.7, 0.7, 0.7, 0.6, 0.55, 0.55, 0.6, 0.8, 0.85, 0.6, 0.4, 0.3)


def player(
    length, note, seed=1, press=0.55, speed=1.0, place=0.09, vibrato=0.12, tremolo=0.0, size=1.0, dark=0.55
):
    """One player. note: midi number, a bend is [(seconds, note), ...]. press: 0.4 is fine, 1 is ugly.

    place: where the bow is, 0.03 is right at the bridge and glassy. tremolo: strokes per second
    """
    n = int(length * RATE) + 2
    m = secs(length) * 2
    g = rng(seed)
    t = np.arange(n) / RATE
    slow = lambda f, k: wander(n, f, seed + k, RATE)
    beat = 2 * np.pi * (5.3 + g.uniform(-0.6, 0.6)) * t * (1 + 0.06 * slow(2, 1)) + g.uniform(0, 6)
    tone = _curve(note, n) + _curve(vibrato, n) * np.sin(beat) + 0.05 * slow(3, 2) + g.normal(0, 0.06)
    v = _curve(speed, n) * (1 + 0.12 * slow(4, 3))
    strokes = _curve(tremolo, n)
    if strokes.any():
        turn = np.cumsum(strokes * (1 + 0.12 * slow(6, 4))) / RATE
        v = v * np.tanh(3 * np.sin(2 * np.pi * turn + g.uniform(0, 6)))
    force = np.clip(_curve(press, n) * (1 + 0.15 * slow(7, 5)), 0.05, 1.1)
    where = np.clip(_curve(place, n) * (1 + 0.1 * slow(1.5, 6)), 0.02, 0.4)

    fine = lambda x: np.interp(np.linspace(0, n - 1, m), np.arange(n), x)
    out = np.zeros(m)
    hz = 440 * 2 ** ((tone - 69) / 12)
    call('bow', m, SR * 2.0, fine(hz), fine(v * 0.3), fine(force), fine(where), float(dark), int(seed), out)
    y = resample_poly(out, 1, 2)
    f = np.array(BOX) / size * g.uniform(0.96, 1.04, len(BOX))
    return 0.25 * y + ring(
        y, f, np.array(RINGS) / (np.pi * f), np.array(LOUD) * g.uniform(0.7, 1.3, len(BOX))
    )


def section(length, notes, seed=1, spread=0.9, each=2, **how):
    """Several of them, spread over the room. notes: one entry (a number or a bend) per voice."""
    g = rng(seed)
    y = np.zeros((secs(length) + 64, 2))
    for i, note in enumerate(notes):
        for k in range(each):
            late = g.uniform(0, 0.02)
            x = unit(player(length - late, note, seed + 31 * i + 7 * k, **how))
            put(y, pan(x, g.uniform(-spread, spread)), late, 1 / np.sqrt(len(notes) * each))
    return y[: secs(length)]
