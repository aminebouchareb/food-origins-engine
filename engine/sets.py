"""Reusable location builders. Each returns {'lights': {...}} and uses local coordinates offset by origin."""
import math, random
from .core import D, mat, mesh, link, box, cyl, ball, poly, tube, lathe, text, light, empty, Ctx
from . import props as P


def _shaft(name, root, a, b, w0, w1, power=.05, color=(1, .76, .42)):
    """Fake volumetric light sheet from window point a to floor point b."""
    m = mat(f'Shaft {power}{color}', color, kind='fade', power=1)
    if not m.get('shaft'):
        nt = m.node_tree; nt.nodes.clear()
        N, L = nt.nodes, nt.links
        out, mix, tr, em = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeEmission')
        em.inputs[0].default_value = (*color, 1)
        vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = power
        L.new(vc.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], mix.inputs[0])
        L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
        m['shaft'] = 1
    v, f, c = [], [], []
    for i in range(7):
        k = i / 6
        for j in range(9):
            u = j / 8 * 2 - 1
            w = w0 + (w1 - w0) * k
            v.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k + u * w / 2, a[2] + (b[2] - a[2]) * k))
            g = (1 - abs(u) ** 3) * (1 - k) ** .8 * min(1, k * 6 + .3)
            c.append((g, g, g))
    for i in range(6):
        for j in range(8):
            q = i * 9 + j
            f.append((q, q + 1, q + 10, q + 9))
    o = link(name, mesh(name, v, f, m, smooth=False, colors=c), parent=root)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def window(root, loc, w, h, yaw=0, sky=(.62, .80, 1.), power=2.2, curtain=(.42, .035, .045), frame=(.24, .085, .032)):
    """Tall sash window. Local +Y goes into the wall."""
    g = empty('Window', loc, root, (0, 0, yaw))
    fr = mat(f'Window wood {frame}', frame, .4, kind='wood', coat=.2)
    box('pane', (0, -.004, 0), (w, .02, h), mat(f'Sky {sky}{power}', sky, kind='emit', power=power), g, 0)
    for x in (-w / 2, 0, w / 2):
        box('stile', (x, 0, 0), (.09 if x else .055, .12, h + .1), fr, g, .012)
    for z in (-h / 2, -h / 6, h / 6, h / 2):
        box('rail', (0, 0, z), (w, .10 if abs(z) > h / 3 else .07, .10 if abs(z) > h / 3 else .05), fr, g, .01)
    box('sill', (0, -.08, -h / 2 - .08), (w + .3, .26, .08), fr, g, .015)
    box('head', (0, -.05, h / 2 + .12), (w + .34, .2, .16), fr, g, .02)
    if curtain:
        m = mat(f'Curtain {curtain}', curtain, .8, kind='cloth')
        for s in (-1, 1):
            v, f = [], []
            for i in range(12):
                k = i / 11
                z = h / 2 + .06 - k * (h + .10)
                pinch = 1 - .52 * math.exp(-((k - .62) / .17) ** 2)
                for j in range(17):
                    u = j / 16
                    v.append((s * (w / 2 + .14 - u * w * .30 * pinch), -.13 - .035 * math.sin(u * 22), z))
            for i in range(11):
                for j in range(16):
                    q = i * 17 + j
                    f.append((q, q + 1, q + 18, q + 17))
            link('curtain', mesh('curtain', v, f, m, sharp=0), parent=g)
            tube('tieback', [(s * (w / 2 + .16), -.20, -.12 * h), (s * (w / 2 + .02), -.21, -.135 * h), (s * (w / 2 - .06), -.18, -.12 * h)], .02, mat('Brass', (.83, .52, .16), .25, 1.), parent=g)
        tube('rod', [(-w / 2 - .25, -.14, h / 2 + .08), (0, -.14, h / 2 + .08), (w / 2 + .25, -.14, h / 2 + .08)], .022, mat('Brass', (.83, .52, .16), .25, 1.), parent=g)
    return g


def _walls(root, x0, x1, y0, y1, h, m_back, m_side, door=None, skip=()):
    """Four walls; door = (xmin, xmax, height) cut in the back wall."""
    T = .2
    if door:
        a, b, dh = door
        box('back L', ((x0 + a) / 2, y1 + T / 2, h / 2), (a - x0, T, h), m_back, root, 0)
        if x1 > b:
            box('back R', ((b + x1) / 2, y1 + T / 2, h / 2), (x1 - b, T, h), m_back, root, 0)
        box('back top', ((a + b) / 2, y1 + T / 2, (dh + h) / 2), (b - a, T, h - dh), m_back, root, 0)
    else:
        box('back', ((x0 + x1) / 2, y1 + T / 2, h / 2), (x1 - x0, T, h), m_back, root, 0)
    box('front', ((x0 + x1) / 2, y0 - T / 2, h / 2), (x1 - x0, T, h), m_back, root, 0)
    box('left', (x0 - T / 2, (y0 + y1) / 2, h / 2), (T, y1 - y0 + 2 * T, h), m_side, root, 0)
    box('right', (x1 + T / 2, (y0 + y1) / 2, h / 2), (T, y1 - y0 + 2 * T, h), m_side, root, 0)


def _doorframe(root, a, b, y, h, m):
    for x in (a - .06, b + .06):
        box('jamb', (x, y - .04, h / 2), (.16, .34, h), m, root, .02)
    box('lintel', ((a + b) / 2, y - .05, h + .10), (b - a + .5, .38, .22), m, root, .03)


def tavern(o, **k):
    r = empty('SET tavern', (*o, 0))
    X0, X1, Y0, Y1, H = -4.2, 4.2, -5.2, 4.6, 4.3
    wood = mat('Dark timber', (.21, .070, .026), .42, kind='wood', coat=.25)
    floor = mat('Floor planks', (.46, .205, .080), .34, kind='planks', axis='yx', size=(1.7, .25), color2=(.33, .130, .048), coat=.18)
    paper = lambda ax: mat('Wallpaper ' + ax, (.60, .40, .17), .85, kind='stripes', axis=ax, color2=(.67, .47, .22), scale=1.25)
    box('floor', (0, (Y0 + Y1) / 2, -.05), (X1 - X0 + .4, Y1 - Y0 + .4, .1), floor, r, 0)
    _walls(r, X0, X1, Y0, Y1, H, paper('xz'), paper('yz'), door=(2.15, 3.65, 2.65))
    _doorframe(r, 2.15, 3.65, Y1, 2.65, wood)
    # panelling, rails, cornice
    for x in [-3.8 + i * .75 for i in range(8)]:
        box('panel', (x, Y1 - .035, .56), (.62, .06, .84), wood, r, .02)
        box('panel in', (x, Y1 - .07, .56), (.42, .03, .62), wood, r, .012)
    for s, x in ((-1, X0), (1, X1)):
        for i in range(12):
            y = Y0 + .45 + i * .80
            box('panel', (x - s * .035, y, .56), (.06, .66, .84), wood, r, .02)
            box('panel in', (x - s * .07, y, .56), (.03, .46, .62), wood, r, .012)
        for z, h in ((1.10, .10), (.08, .16), (H - .1, .2)):
            box('rail', (x - s * .06, (Y0 + Y1) / 2, z), (.12, Y1 - Y0, h), wood, r, .02)
    for z, h in ((1.10, .10), (.08, .16)):
        box('rail', ((X0 + 2.15) / 2 - .06, Y1 - .06, z), (2.15 - X0 - .1, .12, h), wood, r, .02)
    box('cornice', (0, Y1 - .06, H - .1), (X1 - X0, .12, .2), wood, r, .02)
    box('ceiling', (0, (Y0 + Y1) / 2, H + .05), (X1 - X0, Y1 - Y0, .1), mat('Ceiling', (.60, .44, .26), .9), r, 0)
    for y in (-3.4, -1.4, .6, 2.6):
        box('beam', (0, y, H - .14), (X1 - X0, .28, .30), wood, r, .03)
    for x in (-3.1, -1.05, 1.05):
        if x != -1.05:
            window(r, (x, Y1 - .02, 2.55), 1.15, 2.1, 0, (1., .86, .62), 1.0)
    for y in (-2.7, -.2, 2.4):
        window(r, (X0 + .02, y, 2.45), 1.35, 2.2, 90, (1., .88, .66), 1.3)
        _shaft('shaft', r, (X0 + .25, y, 3.1), (X0 + 4.6, y - .7, .05), 1.2, 1.9, .10)
    # framed pictures and sconces
    pic = [mat('Pic A', (.08, .17, .20), .5), mat('Pic B', (.30, .10, .07), .5), mat('Pic C', (.12, .19, .08), .5)]
    br = mat('Brass', (.83, .52, .16), .25, 1.)
    for (x, z, w, h), m in zip([(-1.45, 2.75, .70, .92), (-.62, 2.45, .56, .56), (-.62, 3.12, .56, .42)], pic):
        box('frame', (x, Y1 - .05, z), (w, .08, h), br, r, .025); box('art', (x, Y1 - .095, z), (w - .14, .02, h - .14), m, r, 0)
        ball('art hill', (x, Y1 - .10, z - h * .16), (w * .30, .012, h * .15), mat('Art light', (.72, .52, .25), .6), r)
    for x in (-2.05, 0.18, 1.88):
        ball('sconce', (x, Y1 - .10, 2.05), (.07, .07, .10), br, r); P.candle((x, Y1 - .20, 2.05), r, h=.16)
    # chandelier
    ch = empty('Chandelier', (-.2, 1.2, 3.05), r)
    tube('ring', [(.62 * math.cos(a), .62 * math.sin(a), 0) for a in [i * math.tau / 12 for i in range(12)]], .03, br, parent=ch, cyclic=True)
    for i in range(6):
        a = i * math.tau / 6
        P.candle((.62 * math.cos(a), .62 * math.sin(a), .02), ch, h=.15)
        if i % 2:
            tube('chain', [(.62 * math.cos(a), .62 * math.sin(a), 0), (.2 * math.cos(a), .2 * math.sin(a), .65), (0, 0, 1.2)], .012, br, parent=ch)
    # rug under the hero table
    box('rug', (0, .1, .006), (3.3, 3.0, .012), mat('Rug', (.30, .030, .035), .95, kind='cloth', scale=40.), r, 0)
    box('rug in', (0, .1, .010), (2.95, 2.65, .012), mat('Rug in', (.55, .30, .10), .95, kind='cloth', scale=40.), r, 0)
    box('rug mid', (0, .1, .014), (2.80, 2.5, .012), mat('Rug mid', (.24, .025, .035), .95, kind='cloth', scale=40.), r, 0)
    # warm kitchen glimpse through the doorway
    box('pass floor', (2.9, Y1 + 1.0, -.045), (3, 2, .1), mat('Pass stone', (.34, .25, .18), .6), r, 0)
    box('pass wall', (2.9, Y1 + 1.9, 1.6), (3, .1, 3.4), mat('Pass brick', (.50, .19, .085), .8, kind='brick', axis='xz'), r, 0)
    for x in (1.45, 4.35):
        box('pass side', (x, Y1 + 1.05, 1.6), (.1, 1.9, 3.4), mat('Pass plaster', (.52, .32, .16), .85), r, 0)
    for z in (1.5, 2.1):
        box('pass shelf', (2.9, Y1 + 1.72, z), (1.6, .28, .05), wood, r, .01)
        for i in range(4):
            cyl('pass pot', (2.4 + i * .34, Y1 + 1.70, z + .13), .11, .20, mat('Copper', (.86, .36, .15), .25, 1.), r)
    L = {'key': light('tavern key', 'AREA', (o[0] - 2.6, o[1] - 2.8, 3.6), 215, (1, .95, .87), 1.5, (o[0] + .1, o[1] + .6, 1.1)),
         'fill': light('tavern fill', 'AREA', (o[0] + 2.6, o[1] - 3.6, 2.6), 30, (.72, .80, 1), 2.6, (o[0], o[1] + .8, 1.2)),
         'rim': light('tavern rim', 'AREA', (o[0] + .9, o[1] + 2.9, 3.7), 130, (1, .82, .60), 1.1, (o[0], o[1] + .7, 1.4)),
         'room': light('tavern room', 'AREA', (o[0] - .4, o[1] + 1.9, 4.0), 95, (1, .91, .79), 3.8, (o[0] - .4, o[1] + 2.3, 0)),
         'door': light('tavern door', 'AREA', (o[0] + 2.9, o[1] + Y1 + 1.0, 3.0), 75, (1, .56, .22), .9, (o[0] + 2.9, o[1] + Y1 - .2, .9)),
         'window': light('tavern window', 'AREA', (o[0] + X0 + .3, o[1] + .2, 2.7), 150, (1, .92, .78), 1.6, (o[0], o[1] + .6, .9), size_y=2.2)}
    return {'root': r, 'lights': L}


def kitchen(o, **k):
    r = empty('SET kitchen', (*o, 0))
    X0, X1, Y0, Y1, H = -3.8, 4.0, -4.8, 3.3, 3.9
    wood = mat('Kitchen timber', (.27, .105, .040), .5, kind='wood')
    box('floor', (0, (Y0 + Y1) / 2, -.05), (X1 - X0 + .4, Y1 - Y0 + .4, .1), mat('Flagstones', (.34, .27, .21), .5, kind='tiles', axis='xy', size=(.72, .72), color2=(.27, .22, .19), mortar=.02), r, 0)
    bk = lambda ax: mat('Brick ' + ax, (.50, .175, .085), .82, kind='brick', axis=ax, color2=(.36, .115, .060), grout=(.33, .23, .16))
    _walls(r, X0, X1, Y0, Y1, H, bk('xz'), bk('yz'), door=(-3.35, -1.95, 2.55))
    _doorframe(r, -3.35, -1.95, Y1, 2.55, wood)
    box('pass wall', (-2.6, Y1 + 1.6, 1.5), (2.4, .1, 3), mat('Pass warm', (.62, .40, .18), .85), r, 0)
    box('pass floor', (-2.6, Y1 + .9, -.045), (2.4, 1.6, .1), wood, r, 0)
    for y in (-3, -1, 1, 2.6):
        box('beam', (0, y, H - .12), (X1 - X0, .26, .26), wood, r, .03)
    box('ceiling', (0, (Y0 + Y1) / 2, H + .05), (X1 - X0, Y1 - Y0, .1), mat('Kitchen ceiling', (.42, .32, .22), .9), r, 0)
    window(r, (-.62, Y1 - .02, 2.40), 1.30, 1.7, 0, (.50, .74, 1.), 1.0, curtain=None)
    # hood + shelves + copper
    cu = mat('Copper', (.86, .36, .15), .25, 1.)
    iron = mat('Cast iron', (.030, .030, .034), .42, .7)
    tube('rack', [(-.1, 1.7, 3.02), (1.0, 1.7, 3.02), (2.1, 1.7, 3.02)], .022, iron, parent=r)
    for i in range(6):
        x = .0 + i * .40
        s = .15 + .035 * ((i * 7) % 3)
        tube('hook', [(x, 1.7, 3.02), (x + .02, 1.7, 2.94), (x, 1.7, 2.86)], .010, iron, parent=r)
        g = empty('hung pan', (x, 1.7, 2.86 - .20 - s), r, (90, 0, 0))
        lathe('pan', [(.0001, 0), (s * .9, 0), (s, .09), (s * .95, .09), (s * .86, .015), (.0001, .015)], cu, parent=g, seg=28)
        box('pan handle', (0, s + .10, .07), (.035, .24, .016), cu, g, .006)
    for z in (1.55, 2.15):
        box('shelf', (1.75, Y1 - .20, z), (2.2, .36, .06), wood, r, .012)
        for i in range(7):
            x = .85 + i * .30
            m = [mat('Jar A', (.72, .52, .22), .3, coat=.6), mat('Jar B', (.28, .42, .22), .3, coat=.6), mat('Jar C', (.80, .76, .64), .3, coat=.6), cu][(i * 3 + int(z * 2)) % 4]
            hh = .20 + .06 * ((i * 5) % 3)
            lathe('jar', [(.0001, 0), (.085, 0), (.10, .03), (.10, hh - .05), (.06, hh), (.07, hh + .03), (.0001, hh + .03)], m, (x, Y1 - .20, z + .03), r, 20)
    for i in range(3):         # garlic / herb strings
        x = -1.62 + i * .16
        for j in range(5):
            ball('garlic', (x + .02 * (-1) ** j, Y1 - .10, 2.35 - j * .12), (.055, .055, .06), mat('Garlic', (.86, .80, .68), .5) if i != 1 else mat('Pepper', (.65, .045, .02), .3), r)
    # counter (continuous work surface) and stove
    P.table((-.15, 0, 0), 2.75, 1.02, .92, r, (.40, .17, .065), 'Counter', .09)
    box('counter shelf', (-.15, .05, .30), (2.35, .75, .05), wood, r, .01)
    for i in range(3):
        cyl('crock', (-.95 + i * .55, .02, .47), .17, .28, mat('Crock', (.62, .47, .30), .35, coat=.4), r, .04)
    st = empty('Stove', (2.0, .02, 0), r)
    box('stove body', (0, 0, .46), (1.25, 1.02, .78), iron, st, .03)
    box('stove top', (0, 0, .885), (1.38, 1.14, .07), iron, st, .02)
    for x in (-.55, .55):
        for y in (-.42, .42):
            cyl('foot', (x, y, .05), .06, .1, iron, st)
    fire = mat('Fire', (1, .30, .045), kind='emit', power=9.)
    box('fire door', (-.22, -.52, .50), (.62, .05, .44), iron, st, .03)
    for i in range(4):
        box('fire slot', (-.22, -.548, .37 + i * .085), (.44, .012, .036), fire, st, 0)
    box('oven door', (.38, -.52, .50), (.38, .05, .44), iron, st, .03)
    tube('oven bar', [(.24, -.58, .62), (.38, -.60, .62), (.52, -.58, .62)], .016, mat('Silver', (.80, .81, .84), .28, .45), parent=st)
    cyl('flue', (.42, .40, 2.4), .12, 3.0, iron, st, .01)
    # potato stores on the floor
    P.basket((-1.62, 1.75, 0), r, .36, .42, seed=4, heap=.20, size=.13)
    P.basket((3.35, 1.55, 0), r, .40, .50, seed=9, heap=.24, size=.14)
    for x, y, a in ((3.1, 2.6, 12), (3.4, 2.5, -9)):
        lathe('sack', [(.0001, 0), (.30, .02), (.36, .22), (.30, .55), (.16, .68), (.22, .78), (.0001, .74)], mat('Burlap', (.50, .34, .17), .95, kind='cloth', scale=50.), (x, y, 0), r, 24, (0, a * .5, a))
    L = {'key': light('kitchen key', 'AREA', (o[0] - 1.9, o[1] - 2.6, 3.4), 180, (1, .90, .77), 1.4, (o[0] + .1, o[1] + .5, 1.2)),
         'fill': light('kitchen fill', 'AREA', (o[0] + 2.2, o[1] - 3.4, 2.4), 26, (.74, .82, 1), 2.4, (o[0] + .3, o[1] + .5, 1.2)),
         'rim': light('kitchen rim', 'AREA', (o[0] - .6, o[1] + 2.6, 3.3), 120, (.55, .74, 1.), 1.0, (o[0] + .2, o[1] + .6, 1.3)),
         'fire': light('kitchen fire', 'AREA', (o[0] + 2.6, o[1] - .9, 1.0), 26, (1, .40, .10), .7, (o[0] + 1.0, o[1] + .9, 1.4)),
         'pan': light('kitchen pan', 'POINT', (o[0] + 1.85, o[1] + .02, 1.30), 0, (1, .74, .34), .16),
         'room': light('kitchen room', 'AREA', (o[0], o[1] + 1.4, 3.6), 70, (1, .82, .62), 3.0, (o[0], o[1] + 1.8, 0))}
    return {'root': r, 'lights': L}


def store(o, **k):
    r = empty('SET store', (*o, 0))
    X, Y0, Y1, H = 2.15, -5.0, 6.2, 3.6
    white = mat('Shop white', (.84, .86, .88), .4)
    box('floor', (0, .6, -.05), (2 * X + 1.6, Y1 - Y0 + .4, .1), mat('Shop tiles', (.86, .88, .90), .10, kind='tiles', axis='xy', size=(.62, .62), color2=(.70, .78, .84), mortar=.008, dirt=.08, coat=.5), r, 0)
    _walls(r, -X - .8, X + .8, Y0, Y1, H, mat('Shop wall', (.32, .62, .80), .6), white)
    box('ceiling', (0, .6, H + .05), (2 * X + 1.6, Y1 - Y0, .1), white, r, 0)
    for y in (-3, -.6, 1.8, 4.2):
        box('panel light', (0, y, H - .02), (1.5, 1.0, .04), mat('Panel', (1, .98, .94), kind='emit', power=4.), r, .01)
    cols = [(.86, .055, .035), (.03, .22, .70), (1., .62, .03), (.06, .50, .14), (.50, .06, .55), (.95, .28, .03)]
    names = ['CRISPO', 'PUFFS', 'ZING', 'CRUNCHO', 'SPUDZ', 'TATTY']
    rnd = random.Random(11)
    metal, tag = mat('Shelf metal', (.80, .82, .85), .3, .3), mat('Price', (1, .85, .10), .5)
    for s in (-1, 1):
        box('gondola back', (s * (X + .42), 1.2, 1.2), (.06, 9.4, 2.4), white, r, 0)
        for lv in range(4):
            z = .16 + lv * .60
            box('shelf', (s * (X + .10), 1.2, z), (.62, 9.4, .045), metal, r, .008)
            box('lip', (s * (X - .215), 1.2, z + .005), (.03, 9.4, .10), mat('Lip red', (.80, .06, .05), .35), r, .005)
            for j in range(20):
                y = -3.1 + j * .46
                i = ((j // 3) + lv * 2 + (s > 0)) % 6
                near = -1.5 < y < 4.5
                g = P.bag((s * (X + .02), y, z + .285), r, .40, .50, cols[i], names[i] if near else '', '', .085, 'Shelf bag', emblem=near, detail=False)
                g.rotation_euler = (D(rnd.uniform(-5, 3)), 0, D(s * 90 + rnd.uniform(-7, 7)))
                if j % 3 == 1:
                    box('tag', (s * (X - .235), y, z + .005), (.012, .15, .075), tag, r, .003)
    # end display + sign
    box('end cap', (0, Y1 - .5, .8), (2.6, .7, 1.6), mat('Lip red', (.80, .06, .05), .35), r, .04)
    for lv in range(2):
        for j in range(5):
            P.bag((-.95 + j * .475, Y1 - .95 - .1 * (1 - lv), .45 + lv * .62 + .1), r, .42, .54, cols[(j + lv) % 6], names[(j + lv) % 6], '', .09, 'End bag', detail=False)
    box('sign', (0, Y1 - .35, 2.62), (2.9, .10, .78), mat('Sign yellow', (1, .74, .06), .4), r, .06)
    text('sign text', 'SNACKS', .56, mat('Sign red', (.78, .04, .03), .4), (0, Y1 - .42, 2.62), r, extrude=.02)
    L = {'key': light('store key', 'AREA', (o[0] - 1.2, o[1] - 2.6, 3.2), 95, (1, .97, .92), 1.5, (o[0], o[1], 1.2)),
         'fill': light('store fill', 'AREA', (o[0] + 1.5, o[1] - 3.2, 2.0), 45, (.86, .93, 1), 2.2, (o[0], o[1], 1.2)),
         'rim': light('store rim', 'AREA', (o[0] + .5, o[1] + 1.8, 3.3), 80, (.90, .96, 1), 1.0, (o[0], o[1], 1.4)),
         'bag': light('store bag', 'POINT', (o[0] + .10, o[1] - .62, 2.0), 0, (1, .95, .86), .12),
         'room': light('store room', 'AREA', (o[0], o[1] + 2.4, 3.45), 130, (1, .98, .95), 1.6, (o[0], o[1] + 2.4, 0), size_y=6.)}
    return {'root': r, 'lights': L}


def passage(o, **k):
    """Dim service passage between kitchen and dining room. Actors face -Y with the glowing kitchen behind them."""
    r = empty('SET passage', (*o, 0))
    X, Y0, Y1, H = 1.75, -4.2, 3.2, 3.3
    wood = mat('Passage timber', (.10, .045, .030), .45, kind='wood', coat=.2)
    bk = lambda ax: mat('Passage brick ' + ax, (.13, .16, .24), .8, kind='brick', axis=ax, color2=(.08, .11, .18), grout=(.05, .06, .09))
    box('floor', (0, (Y0 + Y1) / 2, -.05), (2 * X + .4, Y1 - Y0 + .4, .1), mat('Passage boards', (.17, .10, .075), .30, kind='planks', axis='yx', size=(1.7, .25), color2=(.10, .06, .05), coat=.3), r, 0)
    _walls(r, -X, X, Y0, Y1, H, bk('xz'), bk('yz'), door=(-.95, .95, 2.65))
    _doorframe(r, -.95, .95, Y1, 2.65, wood)
    box('ceiling', (0, (Y0 + Y1) / 2, H + .05), (2 * X, Y1 - Y0, .1), wood, r, 0)
    for y in (-2.4, -.6, 1.2):
        box('beam', (0, y, H - .12), (2 * X, .24, .26), wood, r, .03)
    # burning kitchen beyond the door: pure colour and silhouettes, no detail competing with the faces
    box('glow wall', (0, Y1 + 2.2, 1.6), (4.4, .1, 3.6), mat('Kitchen glow', (1, .33, .06), kind='emit', power=1.5), r, 0)
    box('glow floor', (0, Y1 + 1.1, -.045), (4.4, 2.2, .1), wood, r, 0)
    iron = mat('Cast iron', (.030, .030, .034), .42, .7)
    tube('glow rack', [(-.9, Y1 + 1.4, 2.35), (0, Y1 + 1.4, 2.35), (.9, Y1 + 1.4, 2.35)], .02, iron, parent=r)
    for i, x in enumerate((-.62, -.2, .25, .66)):
        cyl('glow pan', (x, Y1 + 1.4, 1.98 - .05 * (i % 2)), .17 + .03 * (i % 2), .04, iron, r, rot=(90, 0, 0))
        box('glow handle', (x, Y1 + 1.4, 2.22), (.03, .02, .22), iron, r, 0)
    br = mat('Brass', (.83, .52, .16), .25, 1.)
    for sx in (-1, 1):
        box('rail', (sx * (X - .05), (Y0 + Y1) / 2, 1.05), (.10, Y1 - Y0, .10), wood, r, .02)
        for y in (-1.7, .5):
            box('lamp arm', (sx * (X - .10), y, 1.98), (.20, .04, .04), br, r, .01)
            cyl('lamp cap', (sx * (X - .24), y, 2.28), .09, .03, br, r)
            cyl('lamp', (sx * (X - .24), y, 2.12), .062, .24, mat('Lamp amber', (1, .50, .13), kind='emit', power=5.), r, .02)
    L = {'key': light('passage key', 'AREA', (o[0] - 1.2, o[1] - 2.6, 2.7), 60, (.62, .78, 1), .9, (o[0], o[1], 1.5)),
         'fill': light('passage fill', 'AREA', (o[0] + 1.3, o[1] - 2.8, 1.2), 16, (.38, .55, 1), 1.6, (o[0], o[1], 1.4)),
         'rim': light('passage rim', 'AREA', (o[0], o[1] + 2.7, 2.3), 120, (1, .42, .10), 1.2, (o[0], o[1], 1.5)),
         'under': light('passage under', 'AREA', (o[0] - .2, o[1] - 1.1, .7), 0, (1, .36, .08), .4, (o[0] - .5, o[1] + .3, 1.8))}
    return {'root': r, 'lights': L}


ERAS = [  # year, start, end, wall, wall accent, floor, light
    ('1895', 0, 5, (.36, .17, .06), (.62, .36, .13), (.30, .15, .06), (1, .72, .40)),
    ('1926', 5, 11, (.16, .035, .02), (.50, .12, .03), (.07, .055, .05), (1, .42, .14)),
    ('1954', 11, 16, (.10, .55, .50), (.95, .36, .42), (.86, .84, .78), (1, .95, .88)),
    ('1985', 16, 21, (.07, .015, .20), (.95, .04, .50), (.035, .02, .09), (.85, .30, 1)),
    ('TODAY', 21, 28, (.70, .82, .92), (.95, .12, .05), (.86, .90, .94), (1, 1, 1))]


def eras(o, **k):
    """Tunnel through decades of chips along +Y: the camera flies down the middle, under one year arch per zone."""
    r = empty('SET eras', (*o, 0))
    X, H, L = 1.75, 3.6, {}
    rnd = random.Random(31)
    wood, metal = mat('Era wood', (.34, .15, .05), .5, kind='wood'), mat('Era steel', (.34, .33, .34), .3, .8)
    glass, white = mat('Jar glass', (.75, .82, .80), .1, coat=1., specular=.8), mat('Era white', (.90, .90, .88), .4)
    chips = lambda at, n, rr, h, sd: P.chips(at, r, n, rr, .13, h, sd, 'Era chips')
    for yr, a, b, wall, acc, flr, lamp in ERAS:
        m, ac, w = mat('Era wall ' + yr, wall, .6), mat('Era accent ' + yr, acc, .4), b - a
        neon = yr == '1985'
        box('floor', (0, (a + b) / 2, -.05), (2 * X + 1, w, .1), mat('Era floor ' + yr, flr, .12, kind='tiles', axis='xy', size=(.7, .7), color2=tuple(c * (.35 if yr in ('1954', '1985') else .8) for c in flr), coat=.5), r, 0)
        box('ceiling', (0, (a + b) / 2, H + .05), (2 * X + 1, w, .1), m, r, 0)
        for s in (-1, 1):
            box('wall', (s * (X + .35), (a + b) / 2, H / 2), (.2, w, H), m, r, 0)
            for z in (.75, 1.45, 2.15):
                box('shelf', (s * (X + .02), (a + b) / 2, z - .03), (.55, w - .3, .05), wood if yr == '1895' else metal if not neon else mat('Neon cyan', (.05, .85, 1), kind='emit', power=2.5), r, .008)
        # arch with the year: big, high contrast, passes overhead
        arch = mat('Neon pink', (1, .05, .55), kind='emit', power=4.) if neon else ac
        for s in (-1, 1):
            box('arch leg', (s * (X - .06), a + .1, 1.35), (.22, .22, 2.7), arch, r, .03)
        box('arch', (0, a + .1, 2.86), (2 * X + .1, .24, .74), arch, r, .05)
        text('year ' + yr, yr, .66 if len(yr) < 5 else .54, mat('Year ' + yr, (.05, .85, 1) if neon else (1, .95, .84), kind='emit', power=3. if neon else 1.3), (0, a - .04, 2.86), r, extrude=.02)
        for k_, y in enumerate([a + 1.0 + i * .62 for i in range(int((w - 1.2) / .62) + 1)]):
            for s in (-1, 1):
                for lv, z in enumerate((.75, 1.45, 2.15)):
                    at, i = (s * (X - .02), y, z), k_ + lv + (s > 0)
                    if yr == '1895':
                        if i % 3 == 0:
                            lathe('sack', [(.0001, 0), (.15, .01), (.19, .16), (.15, .32), (.17, .40), (.0001, .38)], mat('Kraft paper', (.62, .40, .19), .9), at, r, 14)
                            text('stamp', 'CHIPS', .11, mat('Ink brown', (.12, .04, .02), .8), (at[0] - s * .20, y, z + .18), r, (90, 0, -s * 90))
                        else:
                            cyl('jar', (at[0], y, z + .19), .17, .36, mat('Jar of chips', (.90, .50, .08), .15, coat=1., kind='wood', stretch=(14, 14, 14), color2=(.62, .25, .03)), r, .04, 18)
                            cyl('jar lid', (at[0], y, z + .40), .15, .06, mat('Brass', (.83, .52, .16), .25, 1.), r, .01, 18)
                    elif yr == '1926':
                        if lv:
                            box('wax bag', (at[0], y, z + .22), (.22, .32, .42), mat('Wax paper', (.86, .74, .52), .35, coat=.3), r, .05)
                            box('wax band', (at[0], y, z + .22), (.23, .33, .13), ac, r, .03)
                    elif yr == '1954':
                        cyl('tin', (at[0], y, z + .24), .20, .46, [ac, mat('Tin yellow', (1, .74, .12), .25, coat=.8), mat('Tin teal', (.03, .34, .38), .25, coat=.8)][i % 3], r, .02, 22)
                        cyl('tin band', (at[0], y, z + .24), .204, .16, white, r, .004, 22)
                    else:
                        cs = [(1., .08, .42), (.05, .75, .95), (1., .80, .05), (.55, .12, .95)] if neon else [(.86, .055, .035), (.03, .22, .70), (1., .62, .03), (.06, .50, .14), (.50, .06, .55), (.95, .28, .03)]
                        nm = ['ZAP!', 'RADICAL', 'TURBO', 'WAVY'] if neon else ['CRISPO', 'PUFFS', 'ZING', 'CRUNCHO', 'SPUDZ', 'TATTY']
                        g = P.bag((at[0], y, z + .30), r, .42, .54, cs[i % len(cs)], nm[i % len(nm)], '', .09, 'Era bag', emblem=True, detail=False)
                        g.rotation_euler = (0, 0, D(s * 90 + rnd.uniform(-8, 8)))
        if yr == '1926':                           # factory: belts of chips and overhead pipes
            for s in (-1, 1):
                box('belt', (s * 1.18, (a + b) / 2 + .2, .55), (.55, w - .8, .08), mat('Belt', (.035, .03, .03), .6), r, .02)
                for y in [a + .9 + i * .8 for i in range(6)]:
                    cyl('roller', (s * 1.18, y, .46), .07, .6, metal, r, .01, 14, (0, 90, 0))
                    chips((s * 1.18, y, .60), 9, .20, .12, int(y * 7) + s)
                tube('pipe', [(s * .9, a, 3.2), (s * .9, (a + b) / 2, 3.3), (s * .9, b, 3.2)], .09, mat('Copper', (.86, .36, .15), .25, 1.), parent=r)
        L[yr] = light('eras ' + yr, 'AREA', (o[0], o[1] + (a + b) / 2, H - .1), dict(zip(('1895', '1926', '1954', '1985', 'TODAY'), (150, 170, 150, 130, 220)))[yr], lamp, 2.2, (o[0], o[1] + (a + b) / 2, 0), size_y=w * .8)
    box('end flash', (0, 28.1, H / 2), (2 * X + 1, .1, H), mat('End flash', (1, .97, .90), kind='emit', power=3.), r, 0)
    return {'root': r, 'lights': L}


def lounge(o, **k):
    """Modern living room at night. Sofa at y=1, seat top .42: use an actor with seat .62 at (0, .95)."""
    r = empty('SET lounge', (*o, 0))
    X, Y0, Y1, H = 3.0, -4.6, 2.6, 3.3
    box('floor', (0, (Y0 + Y1) / 2, -.05), (2 * X, Y1 - Y0, .1), mat('Lounge floor', (.42, .24, .13), .3, kind='planks', axis='xy', size=(1.9, .24), coat=.25), r, 0)
    _walls(r, -X, X, Y0, Y1, H, mat('Lounge wall', (.10, .20, .42), .7), mat('Lounge side', (.085, .17, .36), .7))
    box('ceiling', (0, (Y0 + Y1) / 2, H + .05), (2 * X, Y1 - Y0, .1), mat('Lounge ceiling', (.30, .34, .46), .9), r, 0)
    sofa, cush = mat('Sofa', (.90, .22, .10), .85, kind='cloth', scale=50.), mat('Cushion', (1, .62, .10), .85, kind='cloth', scale=50.)
    box('sofa base', (0, 1.0, .20), (2.5, 1.05, .40), sofa, r, .06)
    for s in (-1, 1):
        box('sofa seat', (s * .56, .92, .36), (1.10, 1.0, .14), sofa, r, .05)
        box('sofa back', (s * .56, 1.42, .82), (1.10, .30, .80), sofa, r, .09)
        box('sofa arm', (s * 1.32, 1.0, .42), (.28, 1.12, .66), sofa, r, .09)
    box('cushion', (.92, 1.08, .66), (.46, .18, .44), cush, r, .08, (-14, 8, -14))
    box('rug', (0, -.2, .01), (3.4, 2.4, .02), mat('Lounge rug', (.86, .82, .76), .95, kind='cloth', scale=30.), r, 0)
    window(r, (-1.65, Y1 - .02, 1.95), 1.3, 1.5, 0, (.05, .07, .24), .8, curtain=None, frame=(.80, .82, .86))
    rnd = random.Random(12)
    for i in range(16):                            # city lights
        box('city', (-1.65 + rnd.uniform(-.55, .55), Y1 - .05, 1.35 + rnd.uniform(0, .85) * rnd.random()), (.05, .01, .07), mat('City light', (1, .70, .28), kind='emit', power=3.), r, 0)
    box('poster', (1.35, Y1 - .04, 2.05), (1.0, .05, 1.1), mat('Poster', (1, .74, .06), .5), r, .02)
    P.one('hero_chip', (1.35, Y1 - .10, 2.12), r, (84, 0, 8), 1.15)
    text('poster text', 'CHIPS', .22, mat('Sign red', (.78, .04, .03), .4), (1.35, Y1 - .09, 1.66), r)
    cyl('lamp pole', (2.25, 1.6, .85), .03, 1.7, mat('Era steel', (.34, .33, .34), .3, .8), r)
    lathe('lamp shade', [(.34, 0), (.22, .42)], mat('Lamp shade', (1, .72, .36), kind='emit', power=2.2), (2.25, 1.6, 1.62), r, 28, cap=False)
    L = {'key': light('lounge key', 'AREA', (o[0] - 1.5, o[1] - 2.2, 2.7), 105, (1, .86, .70), 1.2, (o[0], o[1] + .8, 1.2)),
         'tv': light('lounge tv', 'AREA', (o[0] + .5, o[1] - 2.6, 1.0), 60, (.35, .62, 1), 1.5, (o[0], o[1] + .8, 1.2), size_y=.9),
         'lamp': light('lounge lamp', 'POINT', (o[0] + 2.1, o[1] + 1.2, 1.9), 34, (1, .62, .28), .25),
         'rim': light('lounge rim', 'AREA', (o[0] - 1.7, o[1] + 2.2, 2.7), 70, (.62, .40, 1), .8, (o[0], o[1] + .8, 1.5))}
    return {'root': r, 'lights': L}


SETS = dict(tavern=tavern, kitchen=kitchen, store=store, passage=passage, eras=eras, lounge=lounge)
