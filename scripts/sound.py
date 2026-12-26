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


def dread(b, t0, t1, sr):
    """Almost nothing: sub drone, a rubbing semitone and a clock."""
    d, t = t1 - t0, np.arange(int((t1 - t0) * sr)) / sr
    y = (np.sin(2 * np.pi * hz(26) * t) + .6 * np.sin(2 * np.pi * hz(38) * t + .4 * np.sin(2 * np.pi * .7 * t))) * np.minimum(1, t / .3)
    put(b, y * .8 * (.6 + .4 * t / d), t0, sr)
    put(b, strings(62, d - .3, sr, .10), t0, sr, -.4)
    for m, a in ((63, .35), (69, .6), (75, .8)):
        put(b, strings(m, d * (1 - a) - .3, sr, .13), t0 + d * a, sr, .4)
    for i in range(int(d / .5)):
        put(b, sfx('tick', sr) * .5, t0 + i * .5, sr, .3 * (-1) ** i)


def heist(b, t0, t1, sr):
    """Kitchen caper: racing plucks climb a semitone at a time over toms and a walking bass."""
    q, n, t, d = 60 / 152 / 2, 0, t0, t1 - t0
    while t < t1 - .04:
        k = (t - t0) / d
        up = int(k * 5)
        put(b, pizz(50 + up + [0, 7, 12, 7, 3, 7, 12, 15][n % 8], q, sr, .34 + .10 * k), t, sr, .35 * (-1) ** n)
        if n % 2 == 0: put(b, bass(38 + up + [0, 0, 6, 5][(n // 2) % 4], q * 1.6, sr, .75), t, sr)
        if n % 4 == 2: put(b, drum('snare', sr, .30 + .25 * k), t, sr, .2)
        if n % 8 in (0, 3): put(b, drum('tom', sr, .8), t, sr)
        put(b, drum('hat', sr, .25 + .35 * k), t, sr, -.3)
        if n % 16 == 12: put(b, brass(50 + up, q * 1.5, sr, .32), t, sr); put(b, brass(56 + up, q * 1.5, sr, .26), t, sr)
        n += 1; t += q
    put(b, strings(62, d * .45, sr, .16), t0 + d * .5, sr); put(b, strings(65, d * .3, sr, .16), t0 + d * .66, sr)


def lonely(b, t0, t1, sr):
    for i, m in enumerate((69, 65, 62, 57)):
        a = t0 + (t1 - t0) * i / 4
        put(b, piano(m, (t1 - t0) / 4 + .3, sr, .4), a, sr, .1)


def sneak(b, t0, t1, sr):
    """Tiptoe: plucks with holes in them."""
    q, n, t = .20, 0, t0
    while t < t1 - .05:
        m = [50, 0, 53, 0, 56, 0, 55, 0, 50, 0, 47, 0][n % 12]
        if m: put(b, pizz(m, q, sr, .5), t, sr, .2); put(b, bass(m - 12, q * .5, sr, .4), t, sr)
        n += 1; t += q


def montage(b, t0, t1, sr):
    """Decades fly past: a run of arpeggios that jumps up a tone per era."""
    d, q = t1 - t0, 60 / 168 / 2
    for n in range(int(d / q)):
        t, up = t0 + n * q, int(5 * n * q / d) * 2
        put(b, synth(60 + up + [0, 4, 7, 12, 16, 12, 7, 4][n % 8], q, sr, .35), t, sr, .4 * (-1) ** n)
        put(b, piano(72 + up + [0, 4, 7, 12][n % 4], q, sr, .16), t, sr)
        if n % 2 == 0: put(b, drum('kick', sr, .9), t, sr); put(b, bass(36 + up, q * 1.6, sr, .8), t, sr)
        if n % 4 == 2: put(b, drum('clap', sr, .7), t, sr)
        put(b, drum('hat', sr, .5), t, sr, .3)


CUES = dict(comic=comic, suspense=suspense, anticipation=anticipation, triumph=triumph, modern=modern, dread=dread, heist=heist, lonely=lonely, sneak=sneak, montage=montage)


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
    if kind == 'heartbeat':
        t = np.arange(int(sr * .55)) / sr; y = np.zeros(len(t))
        for a, g, f in ((0, 1., 58), (.19, .72, 50)):
            u = np.maximum(0, t - a); y += (t >= a) * (np.sin(2 * np.pi * (f * u + 1.3 * (1 - np.exp(-u * 40)))) + .35 * np.sin(2 * np.pi * 2.6 * f * u) * np.exp(-u * 40)) * np.exp(-u * 17) * g
        return y * 1.7
    if kind == 'crack':
        y = np.zeros(int(sr * .5))
        for a, g in ((0, 1.), (.018, .7), (.052, .5), (.10, .25), (.17, .16), (.21, .12)):
            n, t = _n(sr, .10); i = int(a * sr); y[i:i + len(t)] += (hp(n, 1800, sr) * np.exp(-t * 150) * 2.6 + np.sin(2 * np.pi * 1450 * t) * np.exp(-t * 130) * 1.1) * g
        return y
    if kind == 'bigcrunch':
        y = np.zeros(int(sr * .9))
        for i, (a, g) in enumerate([(0, 1.), (.022, .9), (.05, 1.), (.085, .8), (.12, .75), (.165, .55), (.21, .45), (.27, .35), (.33, .22), (.41, .15)]):
            n, t = _n(sr, .11); j = int(a * sr); y[j:j + len(t)] += (hp(lp(n, 8200, sr), 500, sr) * np.exp(-t * 60) * 2.3 + np.sin(2 * np.pi * (300 + 90 * (i % 3)) * t) * np.exp(-t * 55) * .7) * g
        t = np.arange(len(y)) / sr
        return y + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 16) * .9
    if kind == 'doorslam':
        n, t = _n(sr, 1.1); y = np.sin(2 * np.pi * (47 * t + 3.2 * (1 - np.exp(-t * 26)))) * np.exp(-t * 6) * 1.6 + lp(n, 1300, sr) * np.exp(-t * 22) * 2.0
        for a in (.13, .20, .26): y += (t > a) * hp(lp(n, 3500, sr), 600, sr) * np.exp(-np.maximum(0, t - a) * 60) * .35
        return y
    if kind == 'laugh':
        d = 1.7; t = np.arange(int(sr * d)) / sr; y = np.zeros(len(t))
        for v in range(17):
            f0, r, s0 = rng.choice([rng.uniform(120, 190), rng.uniform(210, 330)]), rng.uniform(4.3, 5.8), rng.uniform(0, .35)
            u = np.maximum(0, t - s0); ph = (u * r) % 1
            e = np.clip(ph * 14, 0, 1) * np.exp(-ph * 4.2) * (t > s0) * np.exp(-u * 1.1)
            w = 2 * np.pi * np.cumsum(f0 * (1.25 - .16 * u) * (1 - .10 * ph)) / sr
            y += sum(np.sin(h * w) * (np.exp(-((h * f0 - 780) / 260) ** 2) + .55 * np.exp(-((h * f0 - 1250) / 260) ** 2) + .12 / h) for h in range(1, 11)) * e
        return (y * .15 + hp(lp(rng.normal(size=len(t)), 2600, sr), 700, sr) * .03) * np.minimum(1, (d - t) / .3)
    if kind == 'forks':
        y = np.zeros(int(sr * 1.1))
        for i in range(26):
            a = abs(rng.normal(0, .035)) if i < 12 else rng.uniform(.12, .5)
            g, f = (1. if i < 12 else .4 * np.exp(-a * 2)), rng.uniform(2100, 3300); t = np.arange(int(sr * .5)) / sr; j = int(a * sr)
            y[j:j + len(t)] += sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * (16 + 8 * m)) for m in (1, 1.58, 2.31)) * g * .16
        n, t = _n(sr, .3); y[:len(t)] += lp(n, 1500, sr) * np.exp(-t * 40) * .9
        return y
    if kind == 'clang':
        t = np.arange(int(sr * 1.5)) / sr
        return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) * g for f, k, g in ((690, 3.2, .5), (1130, 4, .45), (1870, 5, .35), (2760, 7, .25), (4100, 10, .18))) * .6 + lp(rng.normal(size=len(t)), 2500, sr) * np.exp(-t * 60) * .6
    if kind == 'riser':
        d = 1.4; n, t = _n(sr, d); k = t / d
        return (hp(n, 1500, sr) * .30 + np.sin(2 * np.pi * np.cumsum(90 * 6 ** k) / sr) * .35) * k ** 2.2 * np.minimum(1, (d - t) / .015)
    if kind == 'stinger':
        n, t = _n(sr, 1.6); y = np.sin(2 * np.pi * (36 * t + 2.8 * (1 - np.exp(-t * 20)))) * np.exp(-t * 2.6) * 1.5 + lp(n, 800, sr) * np.exp(-t * 14) * 1.2
        for m in (50, 56, 61, 62): z = strings(m, .7, sr, .55)[:len(t)]; y[:len(z)] += z
        return y
    if kind == 'boil':
        d = 1.8; t = np.arange(int(sr * d)) / sr; y = np.zeros(len(t))
        for _ in range(60):
            a, f = rng.uniform(0, d - .15), rng.uniform(180, 620); u = np.arange(int(.09 * sr)) / sr; j = int(a * sr)
            y[j:j + len(u)] += np.sin(2 * np.pi * (f * u + f * 5 * u * u)) * np.exp(-u * 45) * rng.uniform(.2, .7)
        return y * .7 * np.minimum(1, t / .1) * np.minimum(1, (d - t) / .5)
    if kind == 'shimmer':
        t = np.arange(int(sr * 1.8)) / sr
        return sum((t > i * .055) * np.sin(2 * np.pi * hz(76 + m) * t) * np.exp(-np.maximum(0, t - i * .055) * 3.4) for i, m in enumerate((0, 4, 7, 12, 16, 19, 24))) * .11
    if kind == 'tick':
        n, t = _n(sr, .06); return hp(n, 2500, sr) * np.exp(-t * 260) * .8 + np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 190) * .35
    if kind == 'knock':
        n, t = _n(sr, .16); return np.sin(2 * np.pi * 420 * t) * np.exp(-t * 48) * 1.1 + lp(n, 2200, sr) * np.exp(-t * 110) * .9
    if kind == 'grab':
        n, t = _n(sr, .22); return lp(n, 1100, sr) * np.exp(-t * 32) * 1.8 + np.sin(2 * np.pi * 95 * t) * np.exp(-t * 26) * 1.1
    if kind == 'rattle':
        y = np.zeros(int(sr * .5))
        for i in range(6): t = np.arange(int(.08 * sr)) / sr; j = int((i * .075 + rng.uniform(0, .02)) * sr); y[j:j + len(t)] += (np.sin(2 * np.pi * 2900 * t) + .6 * np.sin(2 * np.pi * 4300 * t)) * np.exp(-t * 70) * .3
        return y
    if kind == 'rumble':
        n, t = _n(sr, 1.6); return lp(n, 160, sr) * 5 * np.sin(np.pi * t / 1.6) ** .7
    raise KeyError(f'Unknown sound effect {kind}')


def effects(ev, dur, sr):
    """ev: [[time, kind] or [time, kind, gain], ...]"""
    b = np.zeros((int(dur * sr), 2))
    for e in ev:
        put(b, sfx(e[1], sr) * .5 * (e[2] if len(e) > 2 else 1), e[0], sr, 0)
    return b
