"""Deterministic keyed particles: steam, bubbles, sparkle, salt, droplets, dust, burst, slips."""
import math, random
from .core import Ctx, D, mat, mesh, link, ball, box, empty, frame

CAM_FACING = []         # billboards get a Track-To the active shot camera


def _quad():
    if 'fxquad' not in Ctx.meshes:
        Ctx.meshes['fxquad'] = lambda m: mesh('puff', [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], m, smooth=False)
    return Ctx.meshes['fxquad']


def puff(name, m, parent=None):
    key = 'puff ' + m.name
    if key not in Ctx.meshes:
        Ctx.meshes[key] = _quad()(m)
    o = link(name, Ctx.meshes[key], parent=parent)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    CAM_FACING.append(o)
    return o


def key(o, t, loc=None, scale=None, alpha=None, rot=None):
    f = frame(t)
    if loc is not None:
        o.location = loc; o.keyframe_insert('location', frame=f)
    if scale is not None:
        o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o.keyframe_insert('scale', frame=f)
    if alpha is not None:
        o.color = (1, 1, 1, alpha); o.keyframe_insert('color', frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)


def life(o, t0, t1):
    """Hidden outside its lifetime."""
    for t, h in ((0, True), (t0, False), (t1, True)):
        if t == 0 and t0 <= 0:
            continue
        o.hide_render = o.hide_viewport = h
        o.keyframe_insert('hide_render', frame=frame(t)); o.keyframe_insert('hide_viewport', frame=frame(t))


def steam(at, t0, t1, rate=5, size=.34, rise=.75, r=.14, power=.55, alpha=.38, color=(1, .93, .84), life_s=1.5, seed=1):
    m = mat(f'Steam {power} {color}', color, kind='fade', power=power)
    rnd = random.Random(seed)
    for i in range(int((t1 - t0 + life_s) * rate)):
        a = t0 - life_s + i / rate + rnd.uniform(0, .5 / rate)
        o = puff('steam', m)
        x, y = at[0] + rnd.uniform(-r, r), at[1] + rnd.uniform(-r, r)
        dx = rnd.uniform(-.12, .12)
        for k, s, al in ((0, .35, 0), (.25, .7, alpha), (.6, 1.1, alpha * .6), (1, 1.6, 0)):
            key(o, max(0, a + k * life_s), (x + dx * k * 1.5, y, at[2] + rise * k), size * s, al)
        life(o, max(0, a), min(t1, a + life_s))


def bubbles(at, r, t0, t1, n=60, size=.026, seed=2):
    m = mat('Bubble', (1, .74, .25), .05, coat=1.)
    rnd = random.Random(seed)
    for i in range(n):
        a = t0 + (t1 - t0) * i / n
        q, g = r * math.sqrt(rnd.random()), rnd.uniform(0, 6.28)
        o = ball('bubble', (at[0] + q * math.cos(g), at[1] + q * math.sin(g), at[2]), .001, m)
        s = size * rnd.uniform(.5, 1.5)
        d = rnd.uniform(.2, .45)
        key(o, a, scale=.001); key(o, a + d * .8, scale=(s, s, s * .8)); key(o, a + d, scale=.001)
        life(o, a, a + d + .04)


def motes(box_min, box_max, n=36, size=.012, color=(1, .74, .36), power=3., t1=None, seed=3, t0=0):
    """Slow floating dust in the light shafts."""
    m = mat(f'Mote {color} {power}', color, kind='fade', power=power, noise=False)
    rnd = random.Random(seed)
    end = t1 or Ctx.end / Ctx.fps
    for i in range(n):
        o = puff('mote', m)
        p = [rnd.uniform(a, b) for a, b in zip(box_min, box_max)]
        s = size * rnd.uniform(.6, 1.8) * 2
        ph = rnd.uniform(0, 3)
        for k in range(int((end - t0) / 3) + 2):
            t = t0 + k * 3 - ph * (k > 0)
            key(o, max(t0, t), (p[0] + .16 * math.sin(k + i), p[1] + .1 * math.cos(k * 1.3 + i), p[2] + .14 * math.sin(k * .8 + i * 2)), s, .35 + .5 * ((k + i) % 2))
        if t0 or t1:
            life(o, t0, end)


def burst(at, t, n=16, speed=.9, size=.05, color=(1, .86, .60), power=1.4, d=.55, up=.5, grav=1.1, solid=False, seed=4, spread=6.283, flat=.35):
    """One-shot radial particles: slams, sparks, crunch crumbs, oil droplets."""
    m = mat(f'Crumb {color}', color, .4, coat=.4) if solid else mat(f'Burst {color} {power}', color, kind='fade', power=power, noise=False)
    rnd = random.Random(seed + int(t * 100))
    for i in range(n):
        o = ball('crumb', (0, 0, 0), .001, m) if solid else puff('burst', m)
        a = spread * i / n + rnd.uniform(-.2, .2)
        v = speed * rnd.uniform(.5, 1.1)
        vz = up * rnd.uniform(.6, 1.5)
        s = size * rnd.uniform(.5, 1.4) * (.45 if solid else 1)
        for k in (0, .25, .5, .75, 1):
            q = k * d
            e = 1 - (1 - k) ** 2
            key(o, t + q, (at[0] + v * math.cos(a) * e * d, at[1] + v * math.sin(a) * e * d * flat * 2, at[2] + vz * q - grav * q * q),
                s * (1.15 - k) if solid else s * (.5 + k), None if solid else (1 - k) * .8)
        life(o, t, t + d)


def salt(at, t0, t1, n=150, spread=.17, fall=.75, seed=5):
    """Hero salt: back-lit gold/white crystals falling in slow motion."""
    ms = [mat('Salt spark', (1, .80, .40), kind='emit', power=9.), mat('Salt', (.93, .93, .95), .9)]
    rnd = random.Random(seed)
    for i in range(n):
        a = t0 + (t1 - t0) * (i / n) ** .9
        s = rnd.uniform(.004, .0085)
        o = box('salt', (0, 0, 0), (1, 1, 1), ms[i % 3 != 0], bevel=0)
        x, y = rnd.gauss(0, spread * .4), rnd.gauss(0, spread * .4)
        rr = [rnd.uniform(0, 6) for _ in range(3)]
        d = rnd.uniform(.7, 1.0)
        key(o, a, (at[0] + x * .3, at[1] + y * .3, at[2]), s, rot=rr)
        key(o, a + d, (at[0] + x * 1.7, at[1] + y * 1.7, at[2] - fall), s, rot=[q + 5 for q in rr])
        life(o, a, a + d)


def drips(at, t0, t1, n=14, r=.13, fall=.5, seed=6):
    m = mat('Oil drop', (1, .55, .07), .05, coat=1.)
    rnd = random.Random(seed)
    for i in range(n):
        a = t0 + (t1 - t0) * i / n
        g = rnd.uniform(0, 6.28)
        x, y = at[0] + r * math.cos(g), at[1] + r * math.sin(g)
        o = ball('drop', (x, y, at[2]), .001, m)
        key(o, a, (x, y, at[2]), (.004, .004, .004)); key(o, a + .12, (x, y, at[2] - .02), (.012, .012, .018))
        key(o, a + .45, (x, y, at[2] - fall), (.010, .010, .022))
        life(o, a, a + .45)


def wipe(at, t0, t1, n=70, seed=7, size=.5):
    """Warm particle wipe travelling up through frame in front of the camera."""
    m = mat('Wipe', (1, .62, .20), kind='fade', power=2.2, noise=False)
    rnd = random.Random(seed)
    for i in range(n):
        o = puff('wipe', m)
        x, y = rnd.uniform(-.5, .5) * size, rnd.uniform(-.1, .1)
        a = rnd.uniform(t0, t0 + (t1 - t0) * .45)
        s = size * rnd.uniform(.04, .20)
        key(o, a, (at[0] + x, at[1] + y, at[2] - size), s, .0); key(o, (a + t1) / 2, (at[0] + x * 1.1, at[1] + y, at[2]), s * 1.2, .9)
        key(o, t1, (at[0] + x * 1.3, at[1] + y, at[2] + size), s * .6, 0)
        life(o, a, t1)


def fling(what, at, t0, t1, n=20, spread=1.2, up=2.2, out=1.0, d=1.1, grav=3.6, size=1., fall=False, seed=8, to=None):
    """Whole objects thrown through the scene: order slips, chips, potatoes, forks. fall=True rains them from above."""
    from . import props as P
    rnd = random.Random(seed)
    for i in range(n):
        a = t0 + (t1 - t0) * i / n
        s = size * rnd.uniform(.8, 1.2)
        if what == 'slip':
            o = box('fling', (0, 0, 0), (.20, .004, .28), mat('Paper', (.93, .90, .80), .8), bevel=0)
        else:
            me = {'chip': lambda: P.disc_mesh(.17, .010, i % 5, 'chip'), 'slice': lambda: P.disc_mesh(.13, .011, i % 4, 'raw'), 'potato': lambda: P.potato_mesh(i % 5)}[what]()
            o = link('fling', me)
        g = rnd.uniform(0, 6.283)
        x, y = at[0] + (rnd.uniform(-1, 1) * spread if fall else rnd.uniform(-.1, .1)), at[1] + (rnd.uniform(-1, 1) * spread * .5 if fall else 0)
        vx, vy = (0, 0) if fall else (math.cos(g) * out * rnd.uniform(.4, 1.1), math.sin(g) * out * .7 * rnd.uniform(.4, 1.1))
        if to:
            vx, vy = (to[0] - at[0]) / d + vx * .3, (to[1] - at[1]) / d + vy * .3
        vz = 0 if fall else up * rnd.uniform(.75, 1.15)
        r0, w = [rnd.uniform(0, 6) for _ in range(3)], [rnd.uniform(-7, 7) for _ in range(3)]
        m = max(4, round(d * 10))
        for k in range(m + 1):
            q = d * k / m
            key(o, a + q, (x + vx * q, y + vy * q, at[2] + vz * q - grav * q * q / 2), s, rot=[u + v * q for u, v in zip(r0, w)])
        life(o, a, a + d)


FX = dict(fling=fling, steam=steam, bubbles=bubbles, motes=motes, burst=burst, salt=salt, drips=drips, wipe=wipe)
