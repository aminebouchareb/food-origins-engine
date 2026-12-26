"""Vector cartoon faces: flat meshes wrapped on the cylindrical head and swapped by visibility."""
import math
from .core import Ctx, mat, mesh, link

R = .25          # head radius
N = 14           # strips per shape


def _ink():
    return (mat('Face ink', (.006, .005, .006), .95, specular=.05), mat('Face white', (.95, .95, .93), .35),
            mat('Face mouth', (.20, .012, .016), .6), mat('Face tongue', (.80, .16, .15), .5))


class Shape:
    def __init__(self):
        self.v, self.f, self.mi = [], [], []

    def strip(self, u0, u1, top, bot, mi, layer, n=N):
        """Vertical strips between bot(u) and top(u), projected on the head."""
        b = len(self.v)
        r = R + .0022 + layer * .0016
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            t, o = top(u), bot(u)
            if t < o:
                t = o = (t + o) / 2
            a = u / R
            for z in (o, t):
                self.v.append((r * math.sin(a), -r * math.cos(a), z))
        for i in range(n):
            k = b + 2 * i
            self.f.append((k, k + 2, k + 3, k + 1)); self.mi.append(mi)

    def ellipse(self, cx, cz, w, h, mi, layer, lid=None, low=None):
        e = lambda u: h * math.sqrt(max(0, 1 - ((u - cx) / w) ** 2))
        top = lambda u: min(cz + e(u), lid(u) if lid else 9)
        bot = lambda u: max(cz - e(u), low(u) if low else -9)
        # cosine spacing gives round ends
        b0 = len(self.v)
        r = R + .0022 + layer * .0016
        n = 18
        for i in range(n + 1):
            u = cx - w * math.cos(math.pi * i / n)
            t, o = top(u), bot(u)
            if t < o:
                t = o = min(t, cz + e(u))
            a = u / R
            for z in (o, t):
                self.v.append((r * math.sin(a), -r * math.cos(a), z))
        for i in range(n):
            k = b0 + 2 * i
            self.f.append((k, k + 2, k + 3, k + 1)); self.mi.append(mi)

    def line(self, u0, u1, fn, th, mi, layer):
        """Tapered brush stroke following fn(u)."""
        w = lambda u: th * (.35 + .65 * math.sqrt(max(0, 1 - ((2 * u - u0 - u1) / (u1 - u0)) ** 2)))
        self.strip(u0, u1, lambda u: fn(u) + w(u) / 2, lambda u: fn(u) - w(u) / 2, mi, layer)

    def build(self, name, parent):
        me = mesh(name, self.v, self.f, list(_ink()), smooth=True, sharp=0)
        for p, m in zip(me.polygons, self.mi):
            p.material_index = m
        return link(name, me, parent=parent)


# --- eyes + brows. brow = (height, inner-end drop, arch); lid = (height, slope to nose)
EYES = {
    'neutral':  dict(brow=(.128, 0, .010)),
    'blink':    dict(closed=-1, brow=(.120, 0, .008)),
    'happy':    dict(closed=1, brow=(.136, -.006, .012)),
    'angry':    dict(lid=(.052, .34), brow=(.098, .040, .0), th=.026),
    'rage':     dict(lid=(.046, .46), brow=(.084, .056, .0), th=.032, w=.036),
    'narrow':   dict(lid=(.030, .16), low=.004, brow=(.082, .024, .0), th=.026),
    'suspicious': dict(lid=(.034, .10), low=.010, brow=(.092, .014, .004), right=.046),
    'confused': dict(brow=(.108, .012, .004), right=.040),
    'worried':  dict(brow=(.132, -.034, .006), h=.056),
    'sad':      dict(lid=(.062, -.26), brow=(.118, -.036, .004)),
    'wide':     dict(w=.038, h=.062, glint=1.35, brow=(.138, -.012, .012)),
    'awe':      dict(w=.042, h=.066, glint=1.8, brow=(.142, -.018, .010)),
    'smug':     dict(lid=(.040, .08), brow=(.112, .016, .010), right=.034),
    'disgust':  dict(lid=(.036, .22), low=.0, brow=(.094, .030, .0), right=.030, th=.026),
    'dots':     dict(w=.015, h=.022, glint=.5, brow=(.140, -.022, .010)),      # frozen shock
    'crushed':  dict(lid=(.056, -.34), brow=(.112, -.044, .004)),
    'sly':      dict(lid=(.034, .20), low=.004, brow=(.092, .030, .004), right=.034, th=.026),
    'deadpan':  dict(lid=(.046, .0), brow=(.104, .0, .0)),
}
MOUTHS = {
    'neutral': dict(w=.048, k=.006), 'smile': dict(w=.075, k=.030), 'smirk': dict(w=.066, k=.016, skew=.026),
    'frown': dict(w=.066, k=-.028), 'grim': dict(w=.074, k=-.012, th=.018), 'wavy': dict(w=.068, wavy=.010),
    'small': dict(w=.026, k=.0), 'grin': dict(w=.092, k=.036, open=.056, teeth=1.),
    'evil': dict(w=.092, k=.034, open=.046, teeth=1., skew=.024),
    'joy': dict(w=.090, k=.022, open=.098, teeth=.28, tongue=1),
    'o': dict(w=.028, k=0, open=.052, ring=1), 'gasp': dict(w=.040, k=0, open=.092, ring=1),
    'grit': dict(w=.082, k=-.014, open=.050, teeth=1.),
    'chew1': dict(w=.040, k=-.010, th=.018), 'chew2': dict(w=.052, wavy=.007, th=.018),
    'gulp': dict(w=.034, wavy=.006, th=.016), 'sob': dict(w=.056, k=-.034, th=.017),
    'wicked': dict(w=.104, k=.050, open=.044, teeth=1., skew=.018),
    # speech shapes, one family per mood
    'talk_a': dict(w=.046, k=.004, open=.026, teeth=.5), 'talk_b': dict(w=.054, k=.004, open=.060, teeth=.28, tongue=1),
    'mad_a': dict(w=.072, k=-.016, open=.040, teeth=.8), 'mad_b': dict(w=.082, k=-.022, open=.096, teeth=.26, tongue=1),
    'glad_a': dict(w=.072, k=.022, open=.036, teeth=.7), 'glad_b': dict(w=.080, k=.020, open=.082, teeth=.3, tongue=1),
}


def eyes(name, parent):
    p = EYES[name]
    s = Shape()
    ez, ex = .040, .083
    w, h = p.get('w', .031), p.get('h', .050)
    th = p.get('th', .021)
    for sd in (-1, 1):
        cx = sd * ex
        nose = lambda u, sd=sd, cx=cx: -(u - cx) * sd          # + toward the nose
        if 'closed' in p:
            c = p['closed']
            s.line(cx - .040, cx + .040, lambda u, cx=cx: ez + c * (.016 - 16 * (u - cx) ** 2), .017, 0, 1)
        else:
            lid = low = None
            if 'lid' in p:
                lh, sl = p['lid']
                lid = lambda u, n=nose: ez + lh - .02 - sl * n(u)
            if 'low' in p:
                low = lambda u: ez - .034 + p['low']
            s.ellipse(cx, ez, w, h, 0, 1, lid, low)
            gz = ez + (.018 if 'lid' not in p else .0)
            g = p.get('glint', 1.)                 # surprise = bigger black ovals and highlight, never white eyeballs
            s.ellipse(cx - .010 * g, gz + .012 * (g - 1), .0075 * g, .0100 * g, 1, 2, lid)
        bh, drop, arch = p['brow']
        if sd == -1:
            bh += p.get('right', 0)            # one raised brow
            drop = drop if not p.get('right') else -.004
        s.line(cx - .050, cx + .050, lambda u, n=nose, bh=bh, d=drop, cx=cx:
               ez + bh - .04 - d * (n(u) / .05) * .5 - d * .3 + arch * (1 - ((u - cx) / .05) ** 2), th, 0, 5)
    return s.build('eyes ' + name, parent)


def mouth(name, parent, z=-.108):
    p = MOUTHS[name]
    s = Shape()
    w, k, sk = p['w'], p.get('k', 0), p.get('skew', 0)
    if 'wavy' in p:
        base = lambda u: z + p['wavy'] * math.sin(u / w * 7)
    else:
        base = lambda u: z + k * ((u / w) ** 2 - .4) + sk * u / w
    op = p.get('open')
    if not op:
        s.line(-w, w, base, p.get('th', .015), 0, 1)
    elif p.get('ring'):
        s.ellipse(0, z, w + .008, op / 2 + .008, 0, 1)
        s.ellipse(0, z, w, op / 2, 2, 2)
        s.ellipse(0, z - op * .28, w * .7, op * .16, 3, 3)
    else:
        dome = lambda u: math.sqrt(max(0, 1 - (u / w) ** 2)) ** .8
        up = lambda u: base(u) + op * .32 * min(1, dome(u) * 1.6)
        lo = lambda u: base(u) - op * .68 * dome(u)
        s.strip(-w - .009, w + .009, lambda u: up(max(-w, min(w, u))) + .008, lambda u: lo(max(-w, min(w, u))) - .008, 0, 1)
        s.strip(-w, w, up, lo, 2, 2)
        te = p.get('teeth', 0)
        if te >= .5:
            s.strip(-w * .95, w * .95, lambda u: up(u) - .003, lambda u: up(u) - .003 - (up(u) - lo(u) - .006) * te, 1, 3)
            for i in range(-3, 4):
                x = i * w * .27
                s.strip(x - .0012, x + .0012, up, lo, 0, 4, 1)
            if te == 1.:
                s.strip(-w * .95, w * .95, lambda u: (up(u) + lo(u)) / 2 + .0013, lambda u: (up(u) + lo(u)) / 2 - .0013, 0, 4)
        elif te:
            s.strip(-w * .8, w * .8, lambda u: up(u) - .002, lambda u: up(u) - .002 - op * te * min(1, dome(u) * 1.4), 1, 3)
        if p.get('tongue'):
            s.strip(-w * .6, w * .6, lambda u: lo(u) + op * .34 * math.sqrt(max(0, 1 - (u / w / .6) ** 2)), lambda u: lo(u) + .002, 3, 3)
    return s.build('mouth ' + name, parent)
