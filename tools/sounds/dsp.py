"""Building blocks for the sounds. Mono is a float array, stereo has a second axis of two. 44.1 kHz throughout."""

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

from native import call

SR = 44100


def rng(seed):
    return np.random.default_rng(seed)


def white(n, seed):
    return rng(seed).standard_normal(n)


def secs(t):
    return int(round(t * SR))


# filters


def _run(sos, x):
    return sosfilt(sos, x, axis=0)


def lp(x, f, order=2):
    return _run(butter(order, min(f, SR * 0.49), 'low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return _run(butter(order, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return _run(butter(order, [lo, min(hi, SR * 0.49)], 'band', fs=SR, output='sos'), x)


def peak(x, f, gain, q=1.0):
    """One band of an equaliser, gain in dB."""
    a = 10 ** (gain / 40)
    w = 2 * np.pi * f / SR
    k = np.sin(w) / (2 * q)
    b = [1 + k * a, -2 * np.cos(w), 1 - k * a]
    c = [1 + k / a, -2 * np.cos(w), 1 - k / a]
    return lfilter(np.array(b) / c[0], np.array(c) / c[0], x, axis=0)


def ring(x, freqs, decays, gains):
    out = np.zeros(len(x))
    arrays = [np.ascontiguousarray(v, float) for v in (freqs, decays, gains)]
    call('modes', len(x), float(SR), np.ascontiguousarray(x, float), len(arrays[0]), *arrays, out)
    return out


# time and level


def env(n, *pts):
    """Straight lines between (seconds, value)."""
    return np.interp(np.arange(n) / SR, [p[0] for p in pts], [p[1] for p in pts])


def curve(n, *pts):
    """The same for frequencies: straight on a logarithmic scale."""
    return np.exp(env(n, *[(t, np.log(v)) for t, v in pts]))


def fit(x, n):
    x = x[:n]
    return np.concatenate([x, np.zeros((n - len(x), *x.shape[1:]))])


def fade(x, a=0.004, b=0.03):
    e = np.ones(len(x))
    i, j = min(secs(a), len(x)), min(secs(b), len(x))
    if i:
        e[:i] = np.sin(np.linspace(0, np.pi / 2, i)) ** 2
    if j:
        e[-j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 2
    return x * (e if x.ndim == 1 else e[:, None])


def put(buf, x, t, g=1.0):
    i = secs(t)
    if i < 0:
        x, i = x[-i:], 0
    k = min(len(x), len(buf) - i)
    if k > 0:
        buf[i : i + k] += x[:k] * g
    return buf


def unit(x, top=1.0):
    return x / max(1e-9, np.abs(x).max()) * top


def wander(n, f, seed, rate=SR):
    """Slow random movement between -1 and 1, about f turns a second."""
    k = int(n / rate * f) + 4
    p = rng(seed).uniform(-1, 1, k)
    x = np.arange(n) / rate * f + 1
    i = x.astype(int)
    u = x - i
    u = u * u * (3 - 2 * u)
    return p[i % k] * (1 - u) + p[(i + 1) % k] * u


# pitch


def speed(x, rate):
    """Plays x faster or slower, like tape. rate is a number or one value per output sample."""
    if np.isscalar(rate):
        rate = np.full(int(len(x) / rate), float(rate))
    at = np.cumsum(rate) - rate[0]
    at = at[at < len(x) - 2]
    i = at.astype(int)
    u = at - i
    im, ip = np.maximum(i - 1, 0), np.minimum(i + 2, len(x) - 1)
    a, b, c, d = x[im], x[i], x[i + 1], x[ip]
    return b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))


def semis(st):
    return 2 ** (st / 12)


def smear(x, length, seed=0, size=4096):
    """Stretches x into a texture of that many seconds without any rhythm left."""
    n = secs(length)
    hop = size // 4
    win = np.hanning(size)
    y = np.zeros(n + size)
    g = rng(seed)
    src = np.pad(x, (size, size))
    for i in range(0, n, hop):
        s = size // 2 + int(i / n * len(x))
        f = np.fft.rfft(src[s : s + size] * win)
        f = np.abs(f) * np.exp(1j * g.uniform(0, 2 * np.pi, len(f)))
        y[i : i + size] += np.fft.irfft(f, size) * win
    return y[:n]


def moving(x, shape, size=1024, seed=None):
    """Runs x through a filter that never stands still. shape(frequencies, sample) gives its gain at that moment."""
    hop = size // 4
    win = np.hanning(size)
    f = np.fft.rfftfreq(size, 1 / SR)
    src = np.pad(x, size)
    out = np.zeros(len(src) + size)
    for i in range(0, len(src) - size, hop):
        at = min(len(x) - 1, max(0, i - size // 2))
        out[i : i + size] += np.fft.irfft(np.fft.rfft(src[i : i + size] * win) * shape(f, at)) * win
    return out[size : size + len(x)] / 1.5


# dirt


def sat(x, drive=2.0, bias=0.0):
    y = np.tanh(unit(x) * drive + bias) - np.tanh(bias)
    return unit(y)


def squash(x, ratio=0.5, attack=0.004, release=0.09):
    """Compressor: ratio 1 leaves everything as it is, 0 makes it all equally loud."""
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    k = np.exp(-1 / (release * SR))
    e = lfilter([1 - k], [1, -k], np.maximum(a, np.roll(a, -secs(attack))))
    g = np.maximum(e, 0.02 * e.max()) ** (ratio - 1)
    return unit(x * (g if x.ndim == 1 else g[:, None]))


# space


def pan(x, side):
    """side from -1 (left ear) to 1 (right ear): later, quieter and duller at the far ear."""
    late = secs(0.00062 * abs(side))
    far = lp(x, 16000 * (1 - 0.86 * abs(side)) + 200, 1) * (1 - 0.72 * abs(side) ** 0.7)
    near = np.pad(x, (0, late))
    far = np.pad(far, (late, 0))
    return np.stack([far, near] if side > 0 else [near, far], 1)


def around(x, sides):
    """The same, moving. sides: one value per sample."""
    n = len(x)
    s = np.abs(sides)
    dull = lp(x, 2600, 1)
    t = np.arange(n)
    out = []
    for ear in (-1, 1):
        far = np.clip(-ear * sides, 0, 1)
        y = (x * (1 - far) + dull * far) * (1 - 0.72 * far**0.7) * (1 + 0.12 * s * (1 - np.sign(far)))
        out.append(np.interp(t - far * 0.00062 * SR, t, y))
    return np.stack(out, 1)


def wide(x, cents=14, ms=9):
    a = speed(x, semis(cents / 100))
    b = speed(x, semis(-cents / 100))
    n = max(len(a), len(b)) + secs(ms / 1000)
    left, right = fit(a, n), put(np.zeros(n), b, ms / 1000)
    mid = fit(x, n)
    return np.stack([0.75 * mid + 0.6 * left, 0.75 * mid + 0.6 * right], 1)


# seconds until it is gone, the first echo, the highest and the lowest tone that comes back
ROOMS = {
    'bedroom': (0.32, 0.004, 5200, 160),
    'under': (0.22, 0.001, 1500, 90),
    'hall': (2.6, 0.03, 3600, 120),
    'cellar': (1.3, 0.012, 2400, 80),
    'skull': (0.09, 0.0005, 6500, 250),
}


def verb(x, room='bedroom', wet=0.3, seed=5):
    decay, pre, hi, lo = ROOMS[room]
    n = secs(decay * 1.3 + 0.03)
    t = np.arange(n) / SR
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    y = np.zeros((len(x) + n + secs(pre), 2))
    y[: len(x)] = x * (1 - 0.4 * wet)
    for ear in (0, 1):
        r = white(n, seed * 2 + ear)
        # high tones die first
        tail = lp(r, hi) * np.exp(-t * 6.9 / decay) + 0.7 * lp(r, hi * 0.3) * np.exp(-t * 4.6 / decay)
        g = rng(seed * 31 + ear)
        for _ in range(9):
            tail[int(g.uniform(0.002, 0.05) * SR)] += g.choice([-1, 1]) * g.uniform(3, 9)
        tail = hp(tail, lo)
        tail /= np.sqrt((tail**2).sum())
        w = fftconvolve(x.mean(1) * 0.6 + x[:, ear] * 0.4, tail)
        put(y[:, ear], w, pre, wet * 1.5)
    return y


def swell(x, room='hall', length=0.8, seed=3):
    """The echo of x played backwards: it is sucked in towards the moment x begins."""
    e = verb(fade(x[: secs(0.25)], 0.002, 0.05), room, 1.0, seed)[secs(0.03) : secs(0.03 + length)]
    return unit(fade(e, 0.004, length * 0.5))[::-1]


def mono(x):
    return x if x.ndim == 1 else x.mean(1)


# output


def loudness(x):
    """Roughly LUFS: what the ear makes of it, measured over the loudest 0.4 s."""
    y = hp(peak(x if x.ndim == 2 else x[:, None], 2500, 4, 0.5), 60)
    p = np.square(y).sum(1) * (1 if y.shape[1] == 2 else 2)
    k = min(len(p), secs(0.4))
    c = np.cumsum(np.concatenate([[0], p]))
    return 10 * np.log10(max((c[k:] - c[:-k]).max() / k, 1e-9)) - 3.7


def limit(x, top=0.9, look=0.003, release=0.06):
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    k = secs(look)
    ahead = np.lib.stride_tricks.sliding_window_view(np.pad(a, (0, k)), k + 1).max(1)
    g = np.empty(len(a))
    call(
        'follow', len(a), np.minimum(1, top / np.maximum(ahead, 1e-9)), float(np.exp(-1 / (release * SR))), g
    )
    g = np.convolve(np.pad(g, (k - 1, 0), 'edge'), np.ones(k) / k, 'valid')
    return x * (g if x.ndim == 1 else g[:, None])


def master(x, lufs, top=0.88):
    x = hp(x, 28)
    for _ in range(3):
        x = limit(x * 10 ** ((lufs - loudness(x)) / 20), top)
    return x
