"""Original synthesised music and sound effects (numpy only, no samples or licences needed)."""
import numpy as np

rng = np.random.default_rng(23)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def lp(x, fc, sr):
    """FFT low-pass with a soft shoulder."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))


def hp(x, fc, sr): return x - lp(x, fc, sr)


def reverb(x, wet=.15, sr=48000, t=.5):
    n = int(sr * t)
    r = np.random.default_rng(1)
    k = np.exp(-np.linspace(0, 7, n))
    m = len(x) + n; L = 1 << (m - 1).bit_length()
    X, out = np.fft.rfft(x, L), []
    for _ in range(2):
        ir = lp(r.normal(size=n) * k, 5000, sr); ir[:int(.012 * sr)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
        y = np.fft.irfft(X * np.fft.rfft(ir, L), L)[:m] * wet
        y[:len(x)] += x; out.append(y)
    return np.stack(out, 1)


# ---------------------------------------------------------------- instruments
def piano(m, d, sr, v=1.):
    t = np.arange(int((d + .35) * sr)) / sr; f = hz(m); y = 0
    for k in range(1, 9):
        y = y + np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * t) * np.exp(-t * (2.2 + k * 1.1)) / k ** 1.25
    y += .25 * rng.normal(size=len(t)) * np.exp(-t * 160)
    return y * v * np.minimum(1, (d + .35 - t) / .1)


def pizz(m, d, sr, v=1.):
    t = np.arange(int(.45 * sr)) / sr; f = hz(m)
    y = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (9 + 5 * k)) / k for k in range(1, 7))
    return y * v * 1.1


def bass(m, d, sr, v=1.):
    t = np.arange(int((d + .1) * sr)) / sr; f = hz(m)
    y = (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) + .18 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 4.5)
    return y * v * np.minimum(1, t / .004) * np.minimum(1, (d + .1 - t) / .05)


def strings(m, d, sr, v=1.):
    t = np.arange(int((d + .3) * sr)) / sr; y = 0
    for det in (-.10, 0, .11):
        ph = 2 * np.pi * hz(m + det) * t + .25 * np.sin(2 * np.pi * 5.3 * t + det * 30)
        y = y + sum(np.sin(k * ph) / k for k in range(1, 9))
    return lp(y, 2600, sr) * v * .35 * np.minimum(1, t / .09) * np.minimum(1, (d + .3 - t) / .3)


def brass(m, d, sr, v=1.):
    t = np.arange(int((d + .08) * sr)) / sr; e = np.minimum(1, t / .03) * np.minimum(1, (d + .08 - t) / .08)
    y = sum(np.sin(2 * np.pi * hz(m) * k * t) * np.exp(-(k - 1) * (.34 + .25 * np.exp(-t * 14))) for k in range(1, 11))
    return y * e * v * .55


def synth(m, d, sr, v=1.):
    t = np.arange(int((d + .06) * sr)) / sr
    y = np.sign(np.sin(2 * np.pi * hz(m) * t)) * .5 + np.sin(2 * np.pi * hz(m + 12) * t) * .3
    return lp(y, 3200, sr) * np.exp(-t * 7) * v * .7 * np.minimum(1, (d + .06 - t) / .02)


def drum(kind, sr, v=1.):
    t = np.arange(int(.5 * sr)) / sr; n = rng.normal(size=len(t))
    if kind == 'kick': y = np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 32)) / 2.2)) * np.exp(-t * 11)
    elif kind == 'tom': y = np.sin(2 * np.pi * (75 * t + 5 * (1 - np.exp(-t * 20)))) * np.exp(-t * 7) + .15 * lp(n, 900, sr) * np.exp(-t * 30)
    elif kind == 'snare': y = (.55 * hp(n, 1300, sr) * np.exp(-t * 20) + .5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28)) * .7
    elif kind == 'clap': y = hp(lp(n, 5200, sr), 900, sr) * (np.exp(-t * 30) + .7 * np.exp(-((t - .016) * 160) ** 2)) * .6
    elif kind == 'hat': y = hp(n, 7000, sr) * np.exp(-t * 60) * .35
    else: y = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 60) * .5
    return y * v


INST = dict(piano=piano, pizz=pizz, bass=bass, strings=strings, brass=brass, synth=synth)


def put(buf, y, t, sr, pan=0.):
    i = int(t * sr)
    if i >= len(buf) or i < 0:
        return
    y = y[:len(buf) - i]
    buf[i:i + len(y), 0] += y * np.sqrt((1 - pan) / 2) * 1.2; buf[i:i + len(y), 1] += y * np.sqrt((1 + pan) / 2) * 1.2


# ---------------------------------------------------------------- cues: each fills [t0, t1]
def comic(b, t0, t1, sr):
    """Light period parlour rag: oom-pah bass, off-beat pizzicato, cheeky piano."""
    q, ch = 60 / 132, [(48, (64, 67, 72)), (43, (62, 67, 71)), (45, (64, 69, 72)), (41, (65, 69, 72)), (48, (64, 67, 72)), (38, (66, 69, 72)), (43, (65, 67, 71)), (48, (64, 67, 72))]
    mel = [76, 0, 79, 76, 0, 72, 74, 76, 74, 0, 71, 67, 0, 71, 74, 0, 76, 0, 81, 79, 0, 76, 72, 69, 72, 0, 69, 65, 67, 69, 72, 0]
    n, t = 0, t0
    while t < t1 - .05:
        root, tri = ch[(n // 4) % 8]
        if n % 2 == 0:
            put(b, bass(root - (5 if n % 4 == 2 else 0), q * .7, sr, .55), t, sr)
        else:
            for k in tri: put(b, pizz(k, q, sr, .16), t, sr, -.3)
        for h in (0, 1):
            m = mel[(n * 2 + h) % 32]
            if m: put(b, piano(m, q * .42, sr, .26), t + h * q * .5 + (.02 if h else 0), sr, .25)
        n += 1; t += q


def suspense(b, t0, t1, sr):
    q, n, t = 60 / 116 / 2, 0, t0
    for i, (m, a) in enumerate([(38, 0), (39, .28), (41, .55), (44, .8)]):
        s = t0 + (t1 - t0) * a
        put(b, strings(m, min(t1, t0 + (t1 - t0) * (a + .3)) - s, sr, .30 + .05 * i), s, sr, -.2); put(b, strings(m + 12, min(t1, t0 + (t1 - t0) * (a + .3)) - s, sr, .16), s, sr, .3)
    while t < t1 - .05:
        k = (t - t0) / (t1 - t0)
        put(b, pizz(50 + [0, 3, 6, 3, 1, 4, 7, 4][n % 8], q, sr, .22 + .16 * k), t, sr, .3)
        if n % 4 == 0 or (k > .3 and n % 4 == 3) or (k > .6 and n % 2 == 0): put(b, drum('tom', sr, .5 + .4 * k), t, sr)
        if k > .45 and n % 2: put(b, drum('hat', sr, .4), t, sr, .4)
        n += 1; t += q


def anticipation(b, t0, t1, sr):
    n = int((t1 - t0) * 9)
    for i in range(n):
        put(b, pizz(64 + (i % 2) + i // 9, .1, sr, .14 * (1 - .55 * i / n)), t0 + i / 9, sr, .3 * (-1) ** i)
    put(b, strings(52, t1 - t0 - .3, sr, .22), t0, sr); put(b, strings(59, t1 - t0 - .3, sr, .14), t0, sr)


def triumph(b, t0, t1, sr):
    q, ch = 60 / 144, [(48, (60, 64, 67)), (53, (60, 65, 69)), (55, (59, 62, 67)), (48, (60, 64, 67))]
    mel = [72, 72, 76, 79, 0, 76, 79, 84, 81, 81, 77, 81, 0, 84, 81, 77, 79, 79, 83, 86, 0, 83, 79, 83, 84, 0, 79, 76, 72, 0, 84, 0]
    n, t = 0, t0
    while t < t1 - .05:
        root, tri = ch[(n // 4) % 4]
        put(b, drum('kick', sr, .8), t, sr); put(b, drum('hat', sr, .5), t + q / 2, sr, .3)
        if n % 2: put(b, drum('clap', sr, .7), t, sr)
        put(b, bass(root - 12, q * .4, sr, .7), t, sr); put(b, bass(root, q * .3, sr, .5), t + q / 2, sr)
        for k in tri: put(b, piano(k, q * .3, sr, .13), t + q / 2, sr, -.3)
        for h in (0, 1):
            m = mel[(n * 2 + h) % 32]
            if m: put(b, brass(m, q * .42, sr, .22), t + h * q / 2, sr, .15)
        n += 1; t += q


def modern(b, t0, t1, sr):
    q, n, t = 60 / 108, 0, t0
    while t < t1 - .05:
        put(b, drum('kick', sr, .8), t, sr)
        if n % 2: put(b, drum('snare', sr, .6), t, sr)
        for h in range(2): put(b, drum('hat', sr, .5), t + h * q / 2, sr, .3)
        r = [45, 45, 41, 43][n % 4]
        put(b, bass(r, q * .35, sr, .7), t, sr); put(b, bass(r + 12, q * .2, sr, .5), t + q * .75, sr)
        for h, m in enumerate([(69, 0), (72, 76), (69, 72), (0, 74)][n % 4]):
            if m: put(b, synth(m, q * .35, sr, .22), t + h * q / 2, sr, -.2)
        n += 1; t += q


CUES = dict(comic=comic, suspense=suspense, anticipation=anticipation, triumph=triumph, modern=modern)


def score(cues, dur, sr):
    """cues: [[start, end, name, gain], ...]"""
    b = np.zeros((int(dur * sr), 2))
    for t0, t1, name, g in cues:
        c = np.zeros((int(dur * sr), 2)); CUES[name](c, t0, t1, sr)
        i, j = int(t0 * sr), min(len(c), int((t1 + .12) * sr)); c[j:] = 0
        f = int(.12 * sr); c[j - f:j] *= np.linspace(1, 0, f)[:, None]
        seg = c[i:j]; c /= np.sqrt(np.mean(seg ** 2)) + 1e-9
        b += c * .09 * g
    return b


# ---------------------------------------------------------------- effects
def _n(sr, d): return rng.normal(size=int(sr * d)), np.arange(int(sr * d)) / sr


def sfx(kind, sr):
    if kind == 'scrape':
        n, t = _n(sr, .34); return hp(lp(n, 3800, sr), 900, sr) * np.sin(np.pi * np.minimum(1, t / .32)) * (.8 + .4 * np.sin(2 * np.pi * 46 * t)) * .55
    if kind == 'slam':
        n, t = _n(sr, .7); y = np.sin(2 * np.pi * (62 * t + 3.4 * (1 - np.exp(-t * 30)))) * np.exp(-t * 9) * 1.3 + lp(n, 1800, sr) * np.exp(-t * 34) * 1.3
        for i, f in enumerate((2310, 3170, 4420)): y += np.sin(2 * np.pi * f * t) * np.exp(-np.maximum(0, t - .06 - .03 * i) * 24) * (t > .06 + .03 * i) * .10
        return y
    if kind == 'step':
        n, t = _n(sr, .14); return (np.sin(2 * np.pi * 105 * t) * np.exp(-t * 40) + lp(n, 1500, sr) * np.exp(-t * 60) * .7) * .55
    if kind == 'chop':
        n, t = _n(sr, .2); return np.sin(2 * np.pi * 210 * t) * np.exp(-t * 38) * .8 + hp(lp(n, 5200, sr), 700, sr) * np.exp(-t * 75) * 1.0
    if kind == 'fry':
        n, t = _n(sr, 1.6); cr = (rng.random(len(t)) > .9988) * rng.uniform(.4, 1, len(t)); cr = np.convolve(cr, np.exp(-np.arange(200) / 22) * rng.normal(size=200))[:len(t)]
        return (hp(n, 4200, sr) * .10 + cr * .5) * np.minimum(1, t / .05) * np.minimum(1, (1.6 - t) / .7)
    if kind == 'hit':
        n, t = _n(sr, 1.3); return np.sin(2 * np.pi * (41 * t + 2.2 * (1 - np.exp(-t * 18)))) * np.exp(-t * 3.4) * 1.1 + lp(n, 600, sr) * np.exp(-t * 9) * .9
    if kind == 'sting':
        t = np.arange(int(sr * .8)) / sr; return sum(brass(m, .5, sr, .5)[:len(t)] for m in (48, 54, 57)) * .5
    if kind == 'salt':
        n, t = _n(sr, .9); return hp(n, 6500, sr) * (.5 + .5 * np.sin(2 * np.pi * 5 * t)) * np.sin(np.pi * t / .9) * .22 + sum(np.sin(2 * np.pi * f * t) * np.exp(-np.maximum(0, t - i * .11) * 9) * (t > i * .11) for i, f in enumerate((2093, 2637, 3136, 4186))) * .055
    if kind == 'crunch':
        y = np.zeros(int(sr * .42))
        for i, (s, g) in enumerate([(0, 1.), (.035, .8), (.075, .9), (.12, .5), (.165, .6), (.23, .3), (.29, .2)]):
            n, t = _n(sr, .07); a = int(s * sr); y[a:a + len(t)] += hp(lp(n, 6800, sr), 650, sr) * np.exp(-t * 70) * g * 2.2
        return y
    if kind == 'paper':
        n, t = _n(sr, .55); return hp(lp(n, 7500, sr), 1500, sr) * np.convolve(rng.random(len(t)) ** 6, np.ones(480) / 480, 'same') * 3.2 * np.sin(np.pi * t / .55)
    if kind == 'pop':
        n, t = _n(sr, .22); return hp(lp(n, 6000, sr), 300, sr) * np.exp(-t * 45) * 1.2 + np.sin(2 * np.pi * 330 * np.exp(-t * 6) * t) * np.exp(-t * 26) * .7
    if kind == 'whoosh':
        n, t = _n(sr, .4); return hp(lp(n, 2600, sr), 350, sr) * np.sin(np.pi * t / .4) ** 2 * .5
    if kind == 'clink':
        t = np.arange(int(sr * .4)) / sr; return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, k in ((2480, 14), (3910, 20), (5230, 26))) * .16
    if kind == 'gasp':
        n, t = _n(sr, .45); return hp(lp(n, 3000, sr), 800, sr) * np.sin(np.pi * t / .45) ** 1.5 * .30
    if kind == 'cheer':
        t = np.arange(int(sr * 1.6)) / sr; y = np.zeros(len(t))
        for _ in range(22):
            f = rng.uniform(170, 480); s = rng.uniform(0, .4); v = 2 * np.pi * (f * t + f * .02 * np.sin(2 * np.pi * rng.uniform(3, 6) * t))
            y += sum(np.sin(k * v) * np.exp(-((k * f - 850) / 700) ** 2) for k in range(1, 7)) * np.clip((t - s) * 8, 0, 1) * np.clip((1.6 - t) * 2.5, 0, 1)
        return y * .07 + lp(rng.normal(size=len(t)), 2200, sr) * .05 * np.sin(np.pi * t / 1.6)
    if kind == 'chatter':
        t = np.arange(int(sr * 2)) / sr; y = np.zeros(len(t))
        for _ in range(9):
            f = rng.uniform(110, 230); syl = np.convolve(np.repeat(rng.random(int(2 * 7) + 1), sr // 7)[:len(t)], np.ones(1200) / 1200, 'same') ** 2
            y += sum(np.sin(2 * np.pi * f * k * t) * np.exp(-((k * f - 550) / 420) ** 2) for k in range(1, 9)) * syl
        return y * .035 * np.minimum(1, t / .3) * np.minimum(1, (2 - t) / .3)
    raise KeyError(f'Unknown sound effect {kind}')


def effects(ev, dur, sr):
    """ev: [[time, kind] or [time, kind, gain], ...]"""
    b = np.zeros((int(dur * sr), 2))
    for e in ev:
        put(b, sfx(e[1], sr) * .5 * (e[2] if len(e) > 2 else 1), e[0], sr, 0)
    return b
