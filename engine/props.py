"""Procedural food and prop library. FOODS maps a food name to a builder(origin, parent, **args)."""
import math, random
from mathutils import noise, Vector, Euler
from .core import Ctx, D, mat, mesh, link, box, cyl, ball, lathe, poly, tube, text, empty

mix = lambda a, b, t: tuple(x + (y - x) * max(0, min(1, t)) for x, y in zip(a, b))


def food_mat(glow=0., kind=''):
    if kind == 'sheer':            # wafer that lets a flame shine through
        return mat('Food sheer', kind='vcol', rough=.25, coat=.4, glow=.10, alpha=.46)
    return mat(f'Food{glow}', kind='vcol', rough=.38, coat=.25, glow=glow)


def pile(name, metas, n, r, h, parent, loc, thick, seed=1, flat=20, scale=1., upright=0):
    """Deterministic heap of instanced food pieces; no physics."""
    root = empty(name, loc, parent)
    rnd = random.Random(seed)
    for i in range(n):
        k = i / max(1, n - 1)
        rr = r * math.sqrt(1 - k * .93) * (.55 + .45 * rnd.random())
        a = i * 2.39996 + rnd.uniform(-.3, .3)
        z = thick + h * k ** .8
        tilt = flat * (1 - k * .5) + (upright if rnd.random() < .3 else 0)
        o = link(f'{name} {i}', rnd.choice(metas), (rr * math.cos(a), rr * math.sin(a), z), root,
                 (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(0, 360)), scale * rnd.uniform(.9, 1.1))
        o['piece'] = i
    return root


# ------------------------------------------------------------- food meshes
def fry_mesh(th=.10, ln=.42, seed=0, raw=False):
    key = ('fry', th, ln, seed, raw)
    if key in Ctx.meshes:
        return Ctx.meshes[key]
    rnd = random.Random(seed)
    bend, tw = rnd.uniform(-.011, .011), rnd.uniform(-.075, .075)
    seg, v, f, c = 9, [], [], []
    b = th * .10
    ring = [(-th / 2 + b, -th / 2), (th / 2 - b, -th / 2), (th / 2, -th / 2 + b), (th / 2, th / 2 - b), (th / 2 - b, th / 2), (-th / 2 + b, th / 2),
            (-th / 2, th / 2 - b), (-th / 2, -th / 2 + b)]
    body, tip = ((.96, .88, .66), (.90, .77, .44)) if raw else ((.96, .58, .085), (.66, .27, .030))
    for i in range(seg + 1):
        u = i / seg * 2 - 1
        k = .97 if abs(u) == 1 else 1. + .025 * math.sin(u * 7 + seed)
        a = tw * u
        for x, z in ring:
            w = 1 + .10 * noise.noise(Vector((x * 15 + seed, z * 15, u * 3)))
            xx, zz = x * k * w, z * k * w
            v.append((xx * math.cos(a) - zz * math.sin(a), u * ln / 2, xx * math.sin(a) + zz * math.cos(a) + bend * (1 - u * u)))
            edge = .04 + .16 * (ring.index((x, z)) % 2) if not raw else .02
            c.append(mix(body, tip, edge + max(0, abs(u) - .70) * 3.2 + .48 * noise.noise(Vector((x * 31, u * 8 + seed, z * 31)))))
    for i in range(seg):
        for j in range(8):
            k = (j + 1) % 8
            f.append((i * 8 + j, (i + 1) * 8 + j, (i + 1) * 8 + k, i * 8 + k))
    f += [tuple(range(8)), tuple(reversed(range(seg * 8, seg * 8 + 8)))]
    surface = mat('Fry crisp raw' if raw else 'Fry crisp cooked', kind='vcol', rough=.78 if raw else .66, coat=.02, scale=65., bump=.14)
    me = mesh('fry', v, f, surface, colors=c, sharp=28)
    Ctx.meshes[key] = me
    return me


def disc_mesh(r=.16, th=.012, seed=0, kind='chip'):
    """Irregular round: 'chip' curls and browns at the rim, 'raw' is a pale flat slice."""
    key = ('disc', r, th, seed, kind)
    if key in Ctx.meshes:
        return Ctx.meshes[key]
    rnd = random.Random(seed * 7 + 1)
    A, B = (56, 14) if kind == 'hero' else (30, 8)
    chip = kind not in ('raw', 'sheer')
    curl = rnd.uniform(.9, 1.5) * (.45 if kind == 'hero' else 1) if chip else .06
    ph, asp = rnd.uniform(0, 6.28), rnd.uniform(.86, .98)
    v, f, c = [], [], []
    spots = [(rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), rnd.uniform(.07, .17)) for _ in range(7)]

    def h(x, y):
        X, Y = x * math.cos(ph) + y * math.sin(ph), -x * math.sin(ph) + y * math.cos(ph)
        z = curl * r * .42 * (X * X - .75 * Y * Y)
        if chip:
            z += r * .10 * noise.noise(Vector((x * 2.6 + seed, y * 2.6, 1))) + r * .035 * noise.noise(Vector((x * 8, y * 8 + seed, 2)))
        return z
    for side in (1, -1):
        for i in range(B + 1):
            q = (i / B) ** .85
            for j in range(A):
                a = math.tau * j / A
                edge = 1 + (.07 if chip else .03) * noise.noise(Vector((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, 3))) + (.025 if chip else 0) * noise.noise(Vector((math.cos(a) * 6 + seed, math.sin(a) * 6, 5)))
                if kind == 'bitten':          # scalloped bite missing from the top edge
                    da = abs((a - math.pi / 2 + math.pi) % math.tau - math.pi)
                    if da < 1.05:
                        edge *= min(1, .30 + .62 * (da / 1.05) ** 2 + .07 * abs(math.sin(a * 7)))
                x, y = q * math.cos(a) * edge, q * math.sin(a) * edge * asp
                if kind == 'half' and y < 0:      # snapped edge
                    y = q * .09 * noise.noise(Vector((x * 9 + seed, 4, 4)))
                v.append((x * r, y * r, h(x, y) + side * th / 2 * (1 if i < B else .3)))
                n = noise.noise(Vector((x * 3 + seed, y * 3, 9)))
                if chip:
                    col = mix((1., .66, .10), (.93, .47, .035), .5 + n * .8)
                    col = mix(col, (.50, .17, .012), (q - .80) * 4 + n * .4)
                    for sx, sy, sr in spots:
                        dd = math.hypot(x - sx, y - sy)
                        col = mix(col, (.70, .27, .03), .6 * (1 - dd / sr) if dd < sr else 0)
                else:
                    col = mix((.97, .90, .62), (.93, .82, .46), (q - .75) * 3 + n * .3)
                    if q > .97:
                        col = (.55, .33, .14)
                c.append(col)
    off = (B + 1) * A
    for s in (0, 1):
        for i in range(B):
            for j in range(A):
                k = (j + 1) % A
                q = (s * off + i * A + j, s * off + (i + 1) * A + j, s * off + (i + 1) * A + k, s * off + i * A + k)
                f.append(q if s == 0 else tuple(reversed(q)))
    for j in range(A):
        k = (j + 1) % A
        f.append((B * A + j, off + B * A + j, off + B * A + k, B * A + k))
    me = mesh(kind, v, f, food_mat(kind=kind), colors=c, sharp=0)
    Ctx.meshes[key] = me
    return me


def potato_mesh(seed=0):
    key = ('potato', seed)
    if key in Ctx.meshes:
        return Ctx.meshes[key]
    v, f, c, A, B = [], [], [], 26, 16
    for i in range(B + 1):
        p = math.pi * i / B
        for j in range(A):
            a = math.tau * j / A
            n = Vector((math.sin(p) * math.cos(a), math.sin(p) * math.sin(a), math.cos(p)))
            w = 1 + .16 * noise.noise(n * 1.3 + Vector((seed * 3.1, 0, 0))) + .03 * noise.noise(n * 5)
            v.append((n.x * .78 * w, n.y * .80 * w, n.z * 1.08 * w))
            e = noise.noise(n * 4.2 + Vector((seed, 5, 0)))
            c.append(mix(mix((.60, .36, .16), (.46, .25, .10), .5 + e), (.20, .10, .04), (e - .42) * 6))
    for i in range(B):
        for j in range(A):
            k = (j + 1) % A
            f.append((i * A + j, (i + 1) * A + j, (i + 1) * A + k, i * A + k))
    me = mesh('potato', v, f, mat('Potato skin', kind='vcol', rough=.75, scale=22., bump=.5), colors=c, sharp=0)
    Ctx.meshes[key] = me
    return me


# ------------------------------------------------------------- food heaps
def fries(loc, parent=None, th=.10, n=15, r=.21, ln=.42, raw=False, seed=4, h=.20, name='Fries'):
    root = empty(name, loc, parent)
    rnd = random.Random(seed)
    per = max(3, round(2 * r / (th * 1.18)))
    i = layer = 0
    while i < n:                    # crossed layers settle believably without physics
        cnt = max(2, per - layer // 2)
        for j in range(cnt):
            if i >= n:
                break
            off = (j - (cnt - 1) / 2) * th * 1.2
            a = (layer % 3) * 62 + rnd.uniform(-13, 13)
            ca, sa = math.cos(D(a)), math.sin(D(a))
            s = rnd.uniform(-.05, .05)
            link(f'{name} {i}', fry_mesh(th, ln, i % 6, raw), (off * ca - s * sa, off * sa + s * ca, th * .52 + layer * th * .82), root,
                 (rnd.uniform(-9, 9), rnd.uniform(-7, 7), a + rnd.uniform(-7, 7)))
            i += 1
        layer += 1
    return root


def chips(loc, parent=None, n=26, r=.24, size=.17, h=.20, seed=3, name='Chips', hero=False):
    ms = [disc_mesh(size, .010, s, 'chip') for s in range(8)]
    return pile(name, ms, n, r, h, parent, loc, .035, seed, 34, upright=26)


def slices(loc, parent=None, n=14, r=.17, size=.13, h=.09, seed=5, name='Slices'):
    return pile(name, [disc_mesh(size, .011, s, 'raw') for s in range(5)], n, r, h, parent, loc, .012, seed, 9)


def potatoes(loc, parent=None, n=9, r=.20, size=.13, h=.16, seed=2, name='Potatoes'):
    return pile(name, [potato_mesh(s) for s in range(5)], n, r, h, parent, loc, size * .7, seed, 90, size)


def one(kind, loc=(0, 0, 0), parent=None, rot=(0, 0, 0), size=1., name=None, **k):
    """A single hero piece: fry, thin_fry, chip, hero_chip, slice, potato."""
    me = {'fry': lambda: fry_mesh(k.get('th', .10), k.get('ln', .42), 2), 'thin_fry': lambda: fry_mesh(.05, .38, 3),
          'chip': lambda: disc_mesh(.17, .010, 2, 'chip'), 'hero_chip': lambda: disc_mesh(.30, .014, 5, 'hero'),
          'bitten': lambda: disc_mesh(.17, .010, 2, 'bitten'),
          'half': lambda: disc_mesh(.17, .010, 2, 'half'), 'sheer': lambda: disc_mesh(.15, .006, 3, 'sheer'),
          'slice': lambda: disc_mesh(.13, .011, 1, 'raw'), 'potato': lambda: potato_mesh(1)}[kind]()
    return link(name or kind, me, loc, parent, rot, size)


def popcorn(loc, parent=None, n=60, r=.23, size=.055, h=.24, seed=6, name='Popcorn'):
    def kernel(s):
        key = ('kernel', s)
        if key not in Ctx.meshes:
            rnd = random.Random(s); v, f, c = [], [], []
            for _ in range(5):
                o = Vector([rnd.uniform(-.55, .55) for _ in range(3)]); rr = rnd.uniform(.5, .75); b = len(v)
                for i in range(7):
                    for j in range(10):
                        p, a = math.pi * i / 6, math.tau * j / 10
                        v.append(o + Vector((math.sin(p) * math.cos(a), math.sin(p) * math.sin(a), math.cos(p))) * rr)
                        c.append(mix((1, .95, .80), (1, .78, .30), o.length * .7))
                f += [(b + i * 10 + j, b + i * 10 + 10 + j, b + i * 10 + 10 + (j + 1) % 10, b + i * 10 + (j + 1) % 10) for i in range(6) for j in range(10)]
            Ctx.meshes[key] = mesh('kernel', v, f, food_mat(), colors=c, sharp=0)
        return Ctx.meshes[key]
    return pile(name, [kernel(s) for s in range(5)], n, r, h, parent, loc, size * .6, seed, 180, size)


def cookies(loc, parent=None, n=7, r=.17, h=.16, seed=8, name='Cookies'):
    root = empty(name, loc, parent); rnd = random.Random(seed)
    dough, choc = mat('Cookie', (.72, .38, .13), .8, kind='cloth', scale=30.), mat('Chocolate', (.07, .025, .012), .35, coat=.4)
    for i in range(n):
        a, k = i * 2.4, i // 3
        g = empty(name + str(i), (r * .8 * math.cos(a) * (k < 2), r * .8 * math.sin(a) * (k < 2), .03 + k * .062), root, (rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(0, 360)))
        cyl('cookie', (0, 0, 0), .15, .05, dough, g, .02)
        for j in range(8):
            ball('choc', (.11 * math.sqrt(rnd.random()) * math.cos(j * 2.4), .11 * math.sqrt(rnd.random()) * math.sin(j * 2.4), .024), (.022, .022, .014), choc, g)
    return root


def drink(loc, parent=None, color=(.55, .22, .05), name='Drink', **_):
    root = empty(name, loc, parent)
    lathe('glass', [(.10, 0), (.13, .34), (.122, .34), (.094, .02), (.0001, .02)], mat('Glass', (1, 1, 1), .02, kind='glass'), parent=root)
    lathe('liquid', [(.0001, .022), (.092, .022), (.116, .28), (.0001, .28)], mat(f'Liquid {tuple(color)}', tuple(color), .1, coat=.5), parent=root)
    tube('straw', [(.02, 0, .05), (.05, 0, .32), (.10, 0, .46)], .012, mat('Straw', (.85, .1, .1), .4), parent=root)
    return root


FOODS = dict(fries=fries, chips=chips, slices=slices, potatoes=potatoes, popcorn=popcorn, cookies=cookies, drink=drink)


# ------------------------------------------------------------- tableware, kitchenware
def plate(loc, parent=None, r=.34, name='Plate'):
    root = empty(name, loc, parent)
    s = r / .34
    lathe(name + ' mesh', [(.0001, 0), (.20, 0), (.215, .008), (.335, .042), (.34, .050), (.33, .054), (.205, .022), (.0001, .020)],
          mat('China', (.88, .87, .83), .16, coat=.6), parent=root, seg=48, sharp=0).scale = (s, s, s)
    tube(name + ' rim', [(r * .93 * math.cos(a), r * .93 * math.sin(a), .049 * s) for a in [i * math.tau / 12 for i in range(12)]], .005,
         mat('Plate blue', (.05, .12, .34), .3), parent=root, cyclic=True)
    return root


def cutlery(loc, parent=None, name='Cutlery', fork=True):
    root = empty(name, loc, parent)
    m = mat('Silver', (.80, .81, .84), .28, .45)
    for s in (-1, 1):
        if s < 0 and not fork:                     # the diner is already holding it
            continue
        box(name + ' handle', (s * .47, 0, .012), (.026, .24, .014), m, root, .005)
        if s > 0:
            poly(name + ' blade', [(-.02, 0), (.022, 0), (.018, .17), (0, .20), (-.02, .17)], .008, m, (s * .47, .11, .012), root, (-90, 0, 0))
        else:
            box(name + ' fork', (s * .47, .15, .012), (.055, .06, .012), m, root, .004)
            for i in (-1, 0, 1):
                box(name + ' tine', (s * .47 + i * .021, .21, .012), (.010, .09, .010), m, root, .002)
    return root


def cloche(loc, parent=None, r=.37, h=.32, name='Cloche'):
    """Polished silver dome that hides a dish."""
    root = empty(name, loc, parent)
    m = mat('Polished silver', (.86, .88, .92), .13, 1.)
    dome = [(r * math.cos(math.pi / 2 * i / 12), .045 + (h - .045) * math.sin(math.pi / 2 * i / 12)) for i in range(12)]
    lathe(name + ' dome', [(r * 1.05, 0), (r * 1.07, .012), (r * 1.05, .026), (r, .03)] + dome + [(.0001, h)], m, parent=root, seg=56, sharp=0, cap=False)
    lathe(name + ' bead', [(r * 1.0, .058), (r * 1.022, .07), (r * .995, .082)], mat('Brass', (.83, .52, .16), .25, 1.), parent=root, seg=56, cap=False)
    cyl(name + ' stem', (0, 0, h + .02), .018, .05, m, root)
    ball(name + ' knob', (0, 0, h + .065), (.042, .042, .036), mat('Brass', (.83, .52, .16), .25, 1.), root)
    return root


def fork(loc=(0, 0, 0), parent=None, rot=(0, 0, 0), size=1., name='Fork'):
    """Oversized dinner fork. Points along -Z, so it continues a straight R6 arm."""
    root = empty(name, loc, parent, rot)
    root.scale = (size,) * 3
    m = mat('Polished silver', (.86, .88, .92), .13, 1.)
    box(name + ' handle', (0, 0, -.06), (.040, .020, .34), m, root, .008)
    box(name + ' neck', (0, 0, -.27), (.022, .016, .12), m, root, .006)
    box(name + ' head', (0, 0, -.345), (.110, .018, .06), m, root, .008)
    for i in range(4):
        box(name + ' tine', (-.045 + i * .030, 0, -.425), (.013, .013, .13), m, root, .004)
    return root


def door(loc, parent=None, w=1.5, h=2.62, color=(.21, .070, .026), rot=(0, 0, 0), name='Door'):
    """Hinged at its local x = 0: animate with spin(z)."""
    root = empty(name, loc, parent, rot)
    m, br = mat(f'Door wood {color}', color, .42, kind='wood', coat=.25), mat('Brass', (.83, .52, .16), .25, 1.)
    box(name + ' slab', (w / 2, 0, h / 2), (w - .03, .09, h), m, root, .015)
    for sy in (-1, 1):
        for z, hh in ((h * .27, h * .36), (h * .73, h * .38)):
            box(name + ' panel', (w / 2, sy * .05, z), (w * .72, .03, hh), m, root, .02)
            box(name + ' inset', (w / 2, sy * .068, z), (w * .56, .02, hh * .78), m, root, .015)
        box(name + ' push plate', (w - .13, sy * .058, h * .46), (.13, .02, .34), br, root, .008)
        ball(name + ' knob', (w - .13, sy * .11, h * .46), (.05, .05, .05), br, root)
    return root


def mountain(loc, parent=None, r=1.0, h=1.6, n=170, size=.15, seed=3, name='Mountain'):
    """Absurd potato mountain: an earth-dark core dressed with instanced potatoes."""
    root = empty(name, loc, parent)
    rnd = random.Random(seed)
    lathe(name + ' core', [(r * .93, 0), (r * .62, h * .36), (r * .30, h * .72), (.0001, h * .94)], mat('Potato shade', (.16, .085, .035), .95), parent=root, seg=20)
    ms = [potato_mesh(s) for s in range(5)]
    for i in range(n):
        k = ((i + .5) / n) ** 1.25                 # even cover: wide rows need more pieces than the tip
        a = i * 2.39996
        rr = r * (1 - k) * rnd.uniform(.96, 1.04)
        o = link(f'{name} {i}', ms[i % 5], (rr * math.cos(a), rr * math.sin(a), size * .5 + h * k), root, [rnd.uniform(0, 360) for _ in range(3)], size * rnd.uniform(.85, 1.25))
        o['piece'] = i
    return root


def cog(loc, parent=None, r=.5, teeth=12, depth=.12, color=(.62, .30, .10), rot=(0, 0, 0), name='Cog'):
    root = empty(name, loc, parent, rot)
    m, dark = mat(f'Cog {color}', color, .35, .8), mat('Cast iron', (.030, .030, .034), .42, .7)
    pts = []
    for i in range(teeth):
        for q, rr in ((-.30, .84), (-.20, 1.), (.20, 1.), (.30, .84)):
            a = -(i + q) * math.tau / teeth
            pts.append((r * rr * math.cos(a), r * rr * math.sin(a)))
    poly(name + ' gear', pts, depth, m, (0, depth / 2, 0), root)
    cyl(name + ' web', (0, -depth * .55, 0), r * .58, .03, dark, root, .01, rot=(90, 0, 0))
    for i in range(5):
        a = i * math.tau / 5
        cyl(name + ' bolt', (r * .38 * math.cos(a), -depth * .7, r * .38 * math.sin(a)), r * .09, .05, m, root, .01, 14, (90, 0, 0))
    cyl(name + ' hub', (0, -depth * .7, 0), r * .17, .10, m, root, .015, rot=(90, 0, 0))
    return root


def candle(loc, parent=None, holder=True, name='Candle', h=.20):
    root = empty(name, loc, parent)
    br = mat('Brass', (.83, .52, .16), .25, 1.)
    if holder:
        lathe(name + ' holder', [(.0001, 0), (.10, 0), (.10, .015), (.03, .03), (.022, .09), (.05, .11), (.05, .125), (.0001, .125)], br, parent=root, seg=24)
    z = .125 if holder else 0
    cyl(name + ' wax', (0, 0, z + h / 2), .030, h, mat('Wax', (.95, .88, .68), .5), root, .008, 16)
    ball(name + ' flame', (0, 0, z + h + .045), (.018, .018, .046), mat('Flame', (1, .52, .13), kind='emit', power=16.), root)
    return root


def basket(loc, parent=None, r=.30, h=.34, fill=True, seed=2, name='Basket', heap=.24, n=16, size=.12):
    root = empty(name, loc, parent)
    m = mat('Wicker', (.52, .29, .11), .75, kind='wood', stretch=(30, 30, 60))
    for i in range(6):
        rr = r * (.80 + .20 * (i + .5) / 6)
        tube(name + ' weave', [((rr + .008 * (-1) ** (j + i)) * math.cos(a), (rr + .008 * (-1) ** (j + i)) * math.sin(a), h * (i + .5) / 6)
                               for j, a in enumerate([k * math.tau / 20 for k in range(20)])], h / 11.5, m, parent=root, cyclic=True)
    lathe(name + ' core', [(.0001, .01), (r * .78, .01), (r * .96, h * .97), (r * .90, h * .97), (r * .72, .03), (.0001, .03)], m, parent=root)
    tube(name + ' rim', [(r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), h) for a in [k * math.tau / 16 for k in range(16)]], .026, m, parent=root, cyclic=True)
    if fill:
        potatoes((0, 0, h * .66), root, n, r * .72, size, heap, seed, name + ' potatoes')
    return root


def knife(loc=(0, 0, 0), parent=None, rot=(0, 0, 0), name='Knife'):
    """Blade lies along -Y from the grip so a forward R6 arm can chop with it."""
    root = empty(name, loc, parent, rot)
    st = mat('Blade', (.75, .77, .80), .16, 1.)
    box(name + ' grip', (0, 0, 0), (.045, .20, .06), mat('Grip', (.10, .035, .015), .45), root, .015)
    me = mesh(name + ' blade', [(x, y, z) for x in (-.007, .007) for y, z in ((-.09, .05), (-.60, .045), (-.66, .01), (-.58, -.085), (-.09, -.085))],
              [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)], st, smooth=False)
    link(name + ' blade', me, parent=root)
    return root


def pan(loc, parent=None, r=.36, name='Pan', oil=True):
    root = empty(name, loc, parent)
    iron = mat('Cast iron', (.030, .030, .034), .42, .7)
    lathe(name + ' body', [(.0001, 0), (r * .86, 0), (r * .92, .02), (r, .13), (r * 1.03, .135), (r * .97, .13), (r * .88, .035), (.0001, .03)], iron, parent=root, seg=44)
    box(name + ' handle', (r + .22, 0, .12), (.46, .07, .035), iron, root, .014)
    if oil:
        cyl(name + ' oil', (0, 0, .078), r * .93, .02, mat('Oil', (.85, .42, .04), .06, coat=1.), root, .002, 44)
    return root


def spider(loc=(0, 0, 0), parent=None, rot=(0, 0, 0), name='Spider'):
    """Wire skimmer reaching along -Y from the hand."""
    root = empty(name, loc, parent, rot)
    m = mat('Silver', (.80, .81, .84), .28, .45)
    tube(name + ' handle', [(0, .10, 0), (0, -.25, 0), (0, -.42, -.02)], .016, m, parent=root)
    c = -.62
    tube(name + ' ring', [(.20 * math.cos(a), c + .20 * math.sin(a), -.02) for a in [i * math.tau / 12 for i in range(12)]], .014, m, parent=root, cyclic=True)
    for i in range(-2, 3):
        w = math.sqrt(.04 - (i * .065) ** 2)
        tube(name + ' wire', [(i * .065, c - w, -.02), (i * .065, c, -.06), (i * .065, c + w, -.02)], .006, m, parent=root)
        tube(name + ' wire', [(-w, c + i * .065, -.02), (0, c + i * .065, -.06), (w, c + i * .065, -.02)], .006, m, parent=root)
    return root


def board(loc, parent=None, w=.95, d=.62, name='Board'):
    root = empty(name, loc, parent)
    m = mat('Board wood', (.66, .36, .15), .5, kind='wood')
    box(name + ' slab', (0, 0, .025), (w, d, .05), m, root, .02)
    box(name + ' tab', (-w / 2 - .06, 0, .025), (.14, .16, .045), m, root, .02)
    return root


def slips(loc, parent=None, n=7, name='Order slips', spread=.16, seed=3):
    root = empty(name, loc, parent)
    rnd = random.Random(seed)
    pa, ink = mat('Paper', (.93, .90, .80), .8), mat('Paper ink', (.10, .07, .06), .7)
    for i in range(n):
        g = empty(name + str(i), (rnd.uniform(-1, 1) * spread, rnd.uniform(-1, 1) * spread, .012 + i * .012), root, (rnd.uniform(-10, 10), rnd.uniform(-10, 10), rnd.uniform(-50, 50)))
        box('slip', (0, 0, 0), (.20, .30, .004), pa, g, 0)
        for j in range(4):
            box('line', (-.01 * j, .09 - j * .055, .003), (.13 - .02 * (j % 2), .014, .002), ink, g, 0)
    return root


def saltbowl(loc, parent=None, name='Salt bowl'):
    root = empty(name, loc, parent)
    lathe(name, [(.0001, 0), (.08, 0), (.14, .09), (.128, .09), (.07, .02), (.0001, .02)], mat('Salt ware', (.10, .20, .38), .25, coat=.5), parent=root)
    lathe(name + ' salt', [(.115, .065), (.06, .10), (.0001, .115)], mat('Salt', (.93, .93, .95), .9), parent=root)
    return root


def tablecloth(loc, w, d, z, parent=None, color=(.88, .82, .68), drop=.24, name='Tablecloth'):
    """Rectangular cloth with rounded corners and soft hanging folds."""
    root = empty(name, loc, parent)
    m = mat(f'Cloth linen {color}', color, .85, kind='cloth', scale=60.)
    pts, n = [], 120
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        e = 2 / 9
        pts.append((math.copysign(abs(c) ** e, c) * w / 2, math.copysign(abs(s) ** e, s) * d / 2))
    v, f = [(0, 0, z)], []
    rings = [(.90, 0, 0), (1, 0, 0), (1.012, -.018, 0), (1.02, -.10, .012), (1.03, -.18, .022), (1.04, -drop, .030)]
    for sc, dz, wob in rings:
        for i, (x, y) in enumerate(pts):
            k = 1 + wob * math.sin(i * math.tau / n * 15)
            ex = (sc - 1) * .5
            v.append((x * (k if sc > 1 else sc) + math.copysign(ex, x) * (abs(x) > w * .3), y * (k if sc > 1 else sc) + math.copysign(ex, y) * (abs(y) > d * .3), z + dz))
    f += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for r in range(len(rings) - 1):
        f += [(1 + r * n + i, 1 + (r + 1) * n + i, 1 + (r + 1) * n + (i + 1) % n, 1 + r * n + (i + 1) % n) for i in range(n)]
    link(name, mesh(name, v, f, m, sharp=0), parent=root)
    return root


def chair(loc, yaw=0, parent=None, seat=.22, color=(.16, .055, .022), name='Chair'):
    root = empty(name, loc, parent, (0, 0, yaw))
    m = mat(f'Chair wood {color}', color, .4, kind='wood', coat=.3)
    box(name + ' seat', (0, 0, seat - .03), (.86, .60, .06), m, root, .02)
    for x in (-.38, .38):
        for y in (-.25, .25):
            box(name + ' leg', (x, y, (seat - .06) / 2), (.06, .06, seat - .06), m, root, .012)
        box(name + ' post', (x, .28, .72), (.065, .055, 1.02), m, root, .015)
    for z in (.62, .86, 1.12):
        box(name + ' rail', (0, .285, z), (.74, .035, .10 if z < 1 else .17), m, root, .015)
    return root


def table(loc, w, d, h, parent=None, color=(.30, .115, .045), name='Table', top=.07):
    root = empty(name, loc, parent)
    m = mat(f'Table wood {color}', color, .45, kind='wood', coat=.2)
    box(name + ' top', (0, 0, h - top / 2), (w, d, top), m, root, .02)
    box(name + ' apron', (0, 0, h - top - .06), (w * .88, d * .84, .12), m, root, .01)
    for x in (-1, 1):
        for y in (-1, 1):
            box(name + ' leg', (x * w * .42, y * d * .38, (h - top) / 2), (.10, .10, h - top), m, root, .02)
    return root


def bag(loc, parent=None, w=.62, h=.86, color=(.86, .055, .035), label='CRISPO', sub='', t=.17, name='Bag', open_top=False, emblem=True, detail=True):
    """Puffy pillow bag, fictional brand. open_top leaves a dark mouth with foil lining."""
    key = ('bag', w, h, color, t, open_top, detail)
    root = empty(name, loc, parent)
    X, Z = (22, 28) if detail else (8, 9)
    me = Ctx.meshes.get(key)
    if not me:
        v, f = [], []
        for side in (-1, 1):
            for i in range(Z + 1):
                q = i / Z * 2 - 1
                for j in range(X + 1):
                    u = j / X * 2 - 1
                    e = 1 - q ** 6 if not open_top else (1 - max(0, -q) ** 6)
                    puff = t * (1 - abs(u) ** 3.2) ** .7 * max(0, e) ** .7
                    if open_top and q > .6:
                        puff *= 1 + (q - .6) * .9
                    cr = .010 * noise.noise(Vector((u * 5, q * 5, side))) * (1 - abs(q) ** 8) + (.008 * math.sin(u * 40) if abs(q) > .9 and not open_top else 0)
                    pinch = 1 - .06 * (1 - q * q)
                    v.append((u * w / 2 * pinch, side * (puff + .004) + cr, q * h / 2))
        n = (X + 1) * (Z + 1)
        for s in (0, 1):
            for i in range(Z):
                for j in range(X):
                    a = s * n + i * (X + 1) + j
                    q = (a, a + 1, a + X + 2, a + X + 1)
                    f.append(q if s == 0 else tuple(reversed(q)))
        for i in range(Z):
            for j in (0, X):
                a = i * (X + 1) + j
                f.append((a, a + X + 1, a + X + 1 + n, a + n))
        me = mesh(name, v, f, mat(f'Foil {color}', color, .24, .25, coat=.7), sharp=0)
        Ctx.meshes[key] = me
    link(name + ' body', me, parent=root)
    wh, ye = mat('Print white', (.93, .93, .90), .35), mat('Print yellow', (1, .72, .06), .35)
    if emblem:
        cyl(name + ' burst', (0, -t - .012, -h * .10), w * .33, .012, ye, root, .002, 40, (90, 0, 0))
    if label:
        text(name + ' label', label, w * .235, wh, (0, -t - .022, h * .24), root)
    if sub:
        text(name + ' sub', sub, w * .10, wh, (0, -t - .012, -h * .405), root)
    if open_top:
        lathe(name + ' lining', [(1, 0), (.84, -h * .06), (.62, -h * .25), (.55, -h * .5), (.48, -h * .8), (.0001, -h * .82)], mat('Foil inside', (.50, .52, .56), .50, .35), (0, 0, h / 2 - .003), root, 32, cap=False).scale = (w * .455, t * 1.32, 1)
    return root
