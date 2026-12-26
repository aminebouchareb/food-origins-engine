"""Classic R6-silhouette actors: rig, wardrobe, pose library and performance verbs.

Facing: yaw 0 looks toward -Y (camera). Units: 1 Roblox stud = 0.4.
Arm pose = (lift, spread, inward) degrees; lift 90 points forward, 180 straight up.
'R' is the actor's own right hand (viewer left when facing camera).
"""
import math, random
from mathutils import Euler, Vector
from .core import (Ctx, D, mat, box, cyl, ball, poly, tube, lathe, empty, link, mesh, track, Switch, rounded_profile, frame)
from . import faces

HIP = .60          # leg pivot height when standing
TORSO = (.80, .40, .80)

SKIN = {'light': (.80, .46, .28), 'fair': (.86, .52, .34), 'tan': (.70, .40, .22), 'brown': (.40, .19, .095),
        'dark': (.20, .088, .045)}
HAIR = {'black': (.020, .016, .016), 'brown': (.11, .048, .022), 'ginger': (.52, .17, .04), 'grey': (.52, .50, .47),
        'blond': (.76, .50, .17)}

# (right arm), (left arm), body(lean fwd, side, twist), head(nod, tilt, turn)
POSES = {
    'rest':     dict(R=(4, 4, 0), L=(4, 4, 0), body=(0, 0, 0)),
    'table':    dict(R=(64, 0, 14), L=(64, 0, 14), body=(4, 0, 0)),
    'shove':    dict(R=(92, 0, 20), L=(92, 0, 20), body=(20, 0, 0)),
    'recoil':   dict(R=(50, 8, 0), L=(50, 8, 0), body=(-9, 0, 0)),
    'slam_up':  dict(R=(150, 10, 0), L=(52, 0, 12), body=(-10, 0, 0)),
    'slam':     dict(R=(75, 0, 10), L=(75, 0, 10), body=(15, 0, 0)),
    'point':    dict(R=(72, 0, 12), L=(98, 0, -58), body=(8, 0, 6)),
    'jab':      dict(R=(73, 0, 12), L=(106, 0, 6), body=(13, 0, -10)),
    'jab_back': dict(R=(56, 0, 12), L=(62, 14, -4), body=(-6, 0, 8)),
    'hold_up':  dict(R=(112, 0, 26), L=(58, 0, 14), body=(-4, 0, 0)),
    'wind_up':  dict(R=(158, 12, 0), L=(52, 0, 14), body=(-9, 0, 6)),
    'toss':     dict(R=(76, 0, 10), L=(74, 0, 14), body=(14, 0, -6)),
    'reach':    dict(R=(78, 0, 24), L=(73, 0, 14), body=(13, 0, 0)),
    'bite':     dict(R=(94, 0, 70), L=(62, 0, 14), body=(3, 0, 0)),
    'lean_in':  dict(R=(78, 0, 14), L=(78, 0, 14), body=(17, 0, 0)),
    'joy':      dict(R=(10, 122, 0), L=(10, 122, 0), body=(-8, 0, 0)),
    'joy2':     dict(R=(10, 148, 0), L=(10, 148, 0), body=(-4, 0, 0)),
    'cheer':    dict(R=(8, 166, 0), L=(8, 166, 0), body=(-4, 0, 0)),
    'cheer_dn': dict(R=(8, 122, 0), L=(8, 122, 0), body=(4, 0, 0)),
    'order':    dict(R=(8, 168, 0), L=(56, 4, 8), body=(0, 4, 0)),
    'beckon':   dict(R=(56, 0, 12), L=(20, 128, 0), body=(-4, 0, -8)),
    'beckon2':  dict(R=(62, 0, 12), L=(40, 70, 0), body=(2, 0, 4)),
    'carry':    dict(R=(72, 0, 15), L=(72, 0, 15), body=(-2, 0, 0)),
    'serve':    dict(R=(84, 0, 14), L=(84, 0, 14), body=(17, 0, 0)),
    'nervous':  dict(R=(42, 6, 22), L=(42, 6, 22), body=(-13, 0, 0)),
    'work':     dict(R=(73, 0, 26), L=(73, 0, 26), body=(9, 0, 0)),
    'chop_up':  dict(R=(112, 0, 30), L=(68, 0, 26), body=(3, 0, 0)),
    'chop_dn':  dict(R=(82, 0, 32), L=(76, 0, 26), body=(12, 0, 0)),
    'inspect':  dict(R=(104, 0, 22), L=(30, 4, 8), body=(-3, 0, 0)),
    'hero':     dict(R=(168, 10, 0), L=(26, 24, 0), body=(-8, 0, 8)),
    'grab':     dict(R=(24, 6, 0), L=(88, 0, -4), body=(12, 0, -8)),
    'show':     dict(R=(118, 0, 8), L=(24, 10, 0), body=(-5, 0, 6)),
    'sprinkle': dict(R=(120, 0, 16), L=(40, 10, 10), body=(5, 0, 0)),
    'crossed':  dict(R=(72, 0, 74), L=(104, 0, 72), body=(-6, 0, 0)),
    'sigh':     dict(R=(10, 6, 0), L=(10, 6, 0), body=(10, 0, 0)),
    'droop':    dict(R=(2, 2, 0), L=(2, 2, 0), body=(9, 0, 0)),
    'shock':    dict(R=(24, 48, 0), L=(24, 48, 0), body=(-11, 0, 0)),
    'offer':    dict(R=(4, 6, 0), L=(66, 0, 10), body=(8, 0, 0)),
    'lift_lid': dict(R=(150, 14, 0), L=(20, 8, 0), body=(-4, 0, 4)),
    'nibble':   dict(R=(96, 0, 55), L=(62, 0, 14), body=(3, 0, 0)),
    'nibble_st': dict(R=(96, 0, 55), L=(8, 6, 0), body=(2, 0, 0)),
    'fork_up':  dict(R=(100, 0, 22), L=(64, 0, 14), body=(2, 0, 0)),
    'fist':     dict(R=(120, 0, 20), L=(120, 0, 20), body=(6, 0, 0)),
    'fist_dn':  dict(R=(84, 0, 34), L=(84, 0, 34), body=(12, 0, 0)),
    'shout':    dict(R=(14, 100, 0), L=(14, 100, 0), body=(10, 0, 0)),
    'halt':     dict(R=(96, 0, -8), L=(10, 70, 0), body=(8, 0, 0)),
    'plead':    dict(R=(46, 0, 30), L=(46, 0, 30), body=(-7, 0, 0)),
    'bag':      dict(R=(70, 0, 8), L=(70, 0, 8), body=(0, 0, 0)),
    'bag_low':  dict(R=(46, 0, 8), L=(46, 0, 8), body=(3, 0, 0)),
    'bag_open': dict(R=(80, 10, 4), L=(80, 10, 4), body=(7, 0, 0)),
}


def limb(name, loc, parent, cloth, end, end_h, h=.80, w=.392, edge=.022):
    """R6 limb: pivot 0.2 below its top; cloth upper block plus skin/shoe end block."""
    p = empty(name, loc, parent)
    box(name + ' cloth', (0, 0, .2 - (h - end_h) / 2), (w, w, h - end_h), cloth, p, edge)
    box(name + ' end', (0, 0, .2 - h + end_h / 2 + .002), (w * .985, w * .985, end_h), end, p, min(.03, edge * 1.35))
    return p


class Actor:
    def __init__(self, name, look, at=(0, 0, 0), yaw=0, sit=False, origin=(0, 0, 0)):
        self.name, self.look = name, look
        self.o = origin
        L = look
        classic = bool(L.get('classic_edges'))
        skin = mat('Skin %s%s' % (L['skin'], ' matte' if classic else ''), SKIN[L['skin']], .62 if classic else .5, coat=0 if classic else .12, specular=.3 if classic else .5)
        hair = mat('Hair ' + L.get('hair_color', 'black'), HAIR[L.get('hair_color', 'black')], .75, specular=.15)
        c = lambda k, d: mat(f"Cloth {L.get(k, d)}", tuple(L.get(k, d)), .8, kind='cloth')
        shirt, pants, sleeve = c('shirt', (.85, .84, .80)), c('pants', (.03, .03, .04)), c('sleeve', L.get('shirt', (.85, .84, .80)))
        shoe = mat('Shoe %s' % (L.get('shoe', (.035, .022, .018)),), tuple(L.get('shoe', (.035, .022, .018))), .3, coat=.3)
        self.root = empty(name, (0, 0, 0))
        self.hips = empty(name + ' hips', (0, 0, HIP), self.root)
        self.body = empty(name + ' body', (0, 0, .2), self.hips)          # torso bottom centre
        edge = .008 if classic else .022
        box(name + ' torso', (0, 0, .4), TORSO, shirt, self.body, .012 if classic else .03)
        self.head = empty(name + ' head', (0, 0, 1.025), self.body)
        hp = [(round(a, 4), round(b, 4)) for a, b in rounded_profile(faces.R, .50, .105, 6)]
        lathe(name + ' headmesh', hp, skin, parent=self.head, seg=40, sharp=0)
        cyl(name + ' neck', (0, 0, -.235), .13, .09, skin, self.head)
        self.arm = {'R': limb(name + ' armR', (-.6, 0, .60), self.body, sleeve, skin, .16, edge=edge),
                    'L': limb(name + ' armL', (.6, 0, .60), self.body, sleeve, skin, .16, edge=edge)}
        self.leg = {'R': limb(name + ' legR', (-.2, 0, 0), self.hips, pants, shoe, .15, edge=edge),
                    'L': limb(name + ' legL', (.2, 0, 0), self.hips, pants, shoe, .15, edge=edge)}
        self.hand = {k: empty(f'{name} hand{k}', (0, 0, -.60), a) for k, a in self.arm.items()}
        self.tray = empty(name + ' tray', (0, -.60, .47), self.body)
        self.facepivot = empty(name + ' gaze', (0, 0, 0), self.head)
        self._wardrobe(L, hair, skin)
        self.sw, self.face_ev = {}, []
        self.mood = 'talk'
        self.speech = []
        self.sit0, self.seat = sit, L.get('seat', .42)
        T = track
        self.t = {
            'loc': T(self.root, 'location', (at[0] + origin[0], at[1] + origin[1], at[2] if len(at) > 2 else 0)),
            'yaw': T(self.root, 'rotation_euler', (0, 0, yaw)),
            'hip': T(self.hips, 'location', (0, 0, self.seat if sit else HIP)),
            'body': T(self.body, 'rotation_euler', (0, 0, 0)),
            'head': T(self.head, 'rotation_euler', (0, 0, 0)),
            'gaze': T(self.facepivot, 'rotation_euler', (0, 0, 0)),
            'R': T(self.arm['R'], 'rotation_euler', self._arm('R', (4, 4, 0))),
            'L': T(self.arm['L'], 'rotation_euler', self._arm('L', (4, 4, 0))),
            'lR': T(self.leg['R'], 'rotation_euler', (-90 if sit else 0, 0, 0)),
            'lL': T(self.leg['L'], 'rotation_euler', (-90 if sit else 0, 0, 0)),
        }
        self.busy = []

    # ------------------------------------------------------------ wardrobe
    def _wardrobe(self, L, hair, skin):
        n, b, h = self.name, self.body, self.head
        F = -.2005                              # torso front plane
        cm = lambda k, d=(0.8, .8, .8): mat(f'Cloth {tuple(L.get(k) or d)}', tuple(L.get(k) or d), .75, kind='cloth')
        white, gold = mat('Linen', (.86, .84, .78), .8, kind='cloth'), mat('Brass', (.83, .52, .16), .25, 1.)
        ink = mat('Cloth ink', (.022, .022, .03), .7, kind='cloth')
        if L.get('vest'):
            v = cm('vest')
            for s in (-1, 1):
                poly(n + ' vest', [(s * .012, .05), (s * .412, .05), (s * .412, .795), (s * .25, .795), (s * .012, .42)], .022, v, (0, F, 0), b)
                box(n + ' vest side', (s * .402, 0, .42), (.016, .41, .75), v, b, .006)
            box(n + ' vest back', (0, .205, .42), (.81, .018, .75), v, b, .006)
            for i in range(3):
                ball(n + ' button', (.035, F - .028, .13 + i * .11), .017, gold, b)
        if L.get('coat'):
            v = cm('coat')
            for s in (-1, 1):
                poly(n + ' coat', [(s * .20, 0), (s * .425, 0), (s * .425, .81), (s * .20, .81), (s * .25, .45)], .040, v, (0, F, 0), b)
                poly(n + ' lapel', [(s * .20, .80), (s * .33, .80), (s * .37, .62), (s * .30, .60), (s * .245, .42), (s * .185, .60)], .016,
                     mat('Satin', (.045, .042, .055), .28), (0, F - .040, 0), b)
                box(n + ' coat side', (s * .412, 0, .40), (.026, .44, .81), v, b, .01)
                box(n + ' epaulet', (s * .33, 0, .806), (.19, .44, .03), v, b, .012)
            box(n + ' coat back', (0, .212, .30), (.85, .03, 1.02), v, b, .012)
        if L.get('collar', True) and not L.get('hood'):
            for s in (-1, 1):
                poly(n + ' collar', [(s * .005, .74), (s * .15, .84), (s * .19, .76), (s * .08, .66)], .034, white, (0, F, 0), b)
        if L.get('bowtie'):
            v = mat(f"Bow {L['bowtie']}", tuple(L['bowtie']), .35)
            for s in (-1, 1):
                poly(n + ' bow', [(0, .745), (s * .115, .80), (s * .125, .665), (0, .72)], .045, v, (0, F - .025, 0), b)
            box(n + ' knot', (0, F - .055, .733), (.05, .05, .06), v, b, .012)
        if L.get('watch'):
            tube(n + ' chain', [(.03, F - .036, .30), (.10, F - .046, .22), (.19, F - .046, .24)], .007, gold, parent=b)
            cyl(n + ' watch', (.185, F - .050, .20), .038, .018, gold, b, rot=(90, 0, 0))
            cyl(n + ' dial', (.185, F - .060, .20), .029, .01, white, b, rot=(90, 0, 0), bevel=.001)
        if L.get('apron'):
            v = cm('apron')
            poly(n + ' bib', [(-.24, .36), (.24, .36), (.20, .74), (-.20, .74)], .024, v, (0, F, 0), b)
            box(n + ' band', (0, 0, .335), (.835, .435, .07), v, b, .012)
            poly(n + ' skirt', [(-.33, .32), (.33, .32), (.36, -.34), (-.36, -.34)], .026, v, (0, F - .004, 0), b)
            poly(n + ' pocket', [(-.15, .20), (.15, .20), (.14, .03), (-.14, .03)], .012, white, (0, F - .030, 0), b)
            for s in (-1, 1):
                poly(n + ' strap', [(s * .13, .74), (s * .20, .74), (s * .20, .808), (s * .13, .808)], .024, v, (0, F, 0), b)
                box(n + ' cuff', (0, 0, -.40), (.415, .415, .07), white, self.arm['R' if s < 0 else 'L'], .015)
        if L.get('cuffs'):
            for a in self.arm.values():
                box(n + ' cuff', (0, 0, -.415), (.408, .408, .045), white, a, .012)
        if L.get('dress'):
            lathe(n + ' skirt', [(.34, .06), (.38, 0), (.50, -.32), (.52, -.36), (.0001, -.36)], cm('dress'), parent=b,
                  wave=_ruffle, seg=48)
            box(n + ' sash', (0, 0, .07), (.83, .43, .09), white, b, .02)
        if L.get('hood'):
            v = cm('hood')
            tube(n + ' hood roll', [(-.27, -.12, .81), (0, -.22, .77), (.27, -.12, .81), (.28, .16, .86), (0, .27, .90), (-.28, .16, .86)],
                 .066, v, parent=b, cyclic=True)
            poly(n + ' pouch', [(-.27, .06), (.27, .06), (.20, .30), (-.20, .30)], .026, v, (0, F, 0), b)
            for s in (-1, 1):
                tube(n + ' cord', [(s * .07, F - .07, .74), (s * .085, F - .035, .64), (s * .08, F - .03, .50)], .010, white, parent=b)
                box(n + ' cuffband', (0, 0, -.41), (.41, .41, .06), v, self.arm['R' if s < 0 else 'L'], .02)
        self._hair(L.get('hair', 'short'), hair)
        if L.get('moustache'):
            self._moustache(L['moustache'], hair)
        if L.get('sideburns'):
            for s in (-1, 1):
                box(n + ' sideburn', (s * .243, -.030, .0), (.022, .075, .15), hair, h, .008)
        if L.get('hat') == 'toque':
            lathe(n + ' toque', [(.0001, 0), (.245, 0), (.25, .02), (.25, .15), (.27, .19), (.335, .26), (.34, .33), (.27, .40), (.12, .43), (.0001, .43)],
                  white, (0, .02, .17), h, 40, wave=_pleat, rot=(-5, 0, 0))
        elif L.get('hat') == 'bowler':
            v = cm('hat_color', (.05, .04, .04))
            lathe(n + ' bowler', [(.0001, 0), (.36, .01), (.375, .03), (.36, .035), (.262, .03), (.255, .13), (.20, .23), (.10, .27), (.0001, .275)], v, (0, 0, .16), h, 36)
        elif L.get('hat') == 'bonnet':
            v = cm('hat_color', (.8, .6, .6))
            lathe(n + ' bonnet', [(.0001, 0), (.33, .01), (.35, .03), (.27, .05), (.24, .15), (.12, .20), (.0001, .21)], v, (0, .02, .17), h, 40, wave=_ruffle)
            ball(n + ' rose', (.18, -.17, .27), (.055, .055, .045), mat('Rose', (.7, .05, .08), .5), h)
        elif L.get('hat') == 'tophat':
            v = cm('hat_color', (.022, .020, .026))
            lathe(n + ' top hat', [(.0001, 0), (.385, .01), (.40, .03), (.385, .038), (.262, .034), (.252, .10), (.268, .44), (.255, .455), (.0001, .455)], v, (0, .01, .165), h, 40)
            lathe(n + ' hat band', [(.268, .04), (.262, .12)], cm('band', (.62, .03, .05)), (0, .01, .165), h, 40, cap=False)
        elif L.get('hat') == 'headphones':
            v = cm('hat_color', (.9, .9, .92))
            tube(n + ' headband', [(-.285, .02, .02), (-.27, .02, .25), (0, .02, .375), (.27, .02, .25), (.285, .02, .02)], .026, v, parent=h)
            for s in (-1, 1):
                cyl(n + ' earcup', (s * .285, .02, -.02), .105, .085, v, h, .03, rot=(0, 90, 0))
        if L.get('monocle'):
            c, r_ = .083, .066
            tube(n + ' monocle', [(c + r_ * math.cos(a), -math.sqrt(max(0, .268 ** 2 - (c + r_ * math.cos(a)) ** 2)), .040 + r_ * 1.05 * math.sin(a)) for a in [i * math.tau / 10 for i in range(10)]], .0075, gold, parent=h, cyclic=True)
        if L.get('glasses'):
            for s in (-1, 1):
                tube(n + ' lens', [(s * .083 + .058 * math.cos(a), -.262 + .03 * abs(s * .083 + .058 * math.cos(a)) * 2, .036 + .058 * math.sin(a))
                                   for a in [i * math.tau / 8 for i in range(8)]], .007, gold, parent=h, cyclic=True)

    def _hair(self, style, m):
        n, h = self.name, self.head
        if style == 'none':
            return
        if style in ('block_slick', 'block_short'):
            # Reference silhouette: broad flat cap, straight side panels, restrained bevels.
            # No row of shiny cylindrical quiffs obscuring the face.
            # The fringe never drops below z=.172, the top of the highest eyebrow.
            box(n + ' block hair crown', (0, .018, .232), (.530, .500, .088), m, h, .016)
            box(n + ' block hair back', (0, .200, .045), (.530, .136, .33), m, h, .014)
            for s in (-1, 1):
                box(n + ' block hair side', (s * .238, .040, .085), (.054, .37, .25), m, h, .012)
            if style == 'block_slick':
                box(n + ' side swept fringe', (-.072, -.212, .215), (.37, .09, .086), m, h, .012)
                box(n + ' side part', (.186, -.204, .228), (.14, .09, .062), m, h, .012)
                box(n + ' swept top', (-.05, -.02, .284), (.40, .42, .04), m, h, .014)
            else:
                for i, (x, w) in enumerate(((-.172, .175), (.005, .18), (.180, .165))):
                    box(n + ' short fringe', (x, -.210, .216 + .005 * (i % 2)), (w, .085, .086), m, h, .012)
            return
        # helmet shell cut away around the face: reads as chunky Roblox hair, never clips the head
        seg, prof = 48, [(a, z) for a, z in rounded_profile(faces.R + .016, .535, .12, 6)][1:]
        low = {'short': -.05, 'slick': -.08, 'mop': -.12, 'long': -.26, 'bun': -.10}[style]
        fringe = {'short': .168, 'slick': .172, 'mop': .135, 'long': .150, 'bun': .165}[style]
        v, f, idx = [], [], {}
        for i, (r, z) in enumerate(prof):
            for j in range(seg):
                a = math.tau * j / seg
                v.append((r * math.cos(a), r * math.sin(a) + .006, z))

        def line(a):
            front = max(0, -math.sin(a)) ** .5
            wob = {'mop': .018 * math.sin(a * 11), 'short': .008 * math.sin(a * 9)}.get(style, 0)
            side = 1 if math.cos(a) > 0 else -1
            part = .03 * math.cos(a) * front if style == 'slick' else 0
            return low + (fringe - low) * min(1, max(0, (front - .28) / .30)) + wob + part
        for i in range(len(prof) - 1):
            for j in range(seg):
                a = math.tau * (j + .5) / seg
                if (prof[i][1] + prof[i + 1][1]) / 2 > line(a) - .012:
                    k = (j + 1) % seg
                    f.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
        # pull the cut edge onto the hairline so it is smooth
        used = {x for q in f for x in q}
        for i in range(len(prof)):
            for j in range(seg):
                k = i * seg + j
                if k in used and i and v[k][2] < line(math.tau * j / seg):
                    v[k] = (v[k][0], v[k][1], line(math.tau * j / seg))
        o = link(n + ' hair', mesh(n + ' hair', v, f, m, sharp=50), parent=h)
        s = o.modifiers.new('Thickness', 'SOLIDIFY'); s.thickness, s.offset = .024, 0
        if style == 'mop':                         # dark curls, as on the hoodie character of the candy reference
            rnd = random.Random(n)
            for r, z, k in ((.245, .175, 15), (.205, .245, 12), (.115, .285, 7), (0, .30, 1)):
                for i in range(k):
                    a = math.tau * (i + .5 * (k % 2)) / k
                    if r > .24 and math.sin(a) < -.2:
                        z0 = z + .012 + rnd.uniform(-.006, .012)
                    else:
                        z0 = z + rnd.uniform(-.02, .02)
                    ball(n + ' curl', (r * math.cos(a), r * math.sin(a), z0), (.062, .048, .044), m, h)
        if style == 'short':
            rnd = random.Random(n)
            for i in range(6):
                a = -2.6 + i * (2.1 / 5)
                z = fringe + .055
                box(n + ' tuft', (.215 * math.cos(a), .215 * math.sin(a), z + .05), (.105, .09, .15), m, h, .03,
                    rot=(rnd.uniform(-14, 6), rnd.uniform(-14, 14), math.degrees(a) + 90))
            for i in range(4):
                box(n + ' crown', (-.12 + i * .08, -.02 + .03 * (i % 2), .275), (.12, .30, .07), m, h, .03, rot=(rnd.uniform(-8, 8), rnd.uniform(-14, 14), rnd.uniform(-20, 20)))
        if style == 'slick':
            for i, (x, z, w) in enumerate([(-.150, .238, .10), (-.075, .262, .11), (.010, .280, .12), (.095, .272, .11), (.168, .240, .10)]):
                box(n + ' wave', (x, -.045, z), (w, .40, .10), m, h, .045, rot=(13, x * 150, -x * 60), seg=3)
                box(n + ' front', (x, -.205, z - .045), (w * .98, .11, .13), m, h, .045, rot=(-14, x * 110, -x * 90), seg=3)
        if style == 'bun':
            ball(n + ' bun', (0, .13, .33), (.13, .13, .12), m, h)
        if style == 'long':
            box(n + ' longback', (0, .20, -.17), (.44, .13, .40), m, h, .05)

    def _moustache(self, style, m):
        for s in (-1, 1):
            sh = faces.Shape()
            if style == 'handlebar':
                c = lambda u: -.050 - .020 * math.sin(min(1, abs(u) / .085) * math.pi) + (max(0, abs(u) - .075) ** 2) * 9
                w = lambda u: .046 * (1 - (abs(u) / .150) ** 1.6) + .010
                e = .150
            else:
                c = lambda u: -.050 - .10 * abs(u)
                w = lambda u: .036 * (1 - (abs(u) / .088) ** 2) + .008
                e = .088
            a, b = sorted((s * .003, s * e))
            if self.look.get('flat_face'):
                a, b = (-e, 0) if s < 0 else (0, e)        # halves meet: no skin-coloured seam
            sh.strip(a, b, lambda u: c(u) + w(u) / 2, lambda u: c(u) - w(u) / 2, 0, 9)
            o = sh.build(self.name + ' moustache', self.head)
            o.data.materials[0] = m
            o.scale = (1.012, 1.012, 1)
            if not self.look.get('flat_face'):
                mod = o.modifiers.new('Thickness', 'SOLIDIFY'); mod.thickness, mod.offset = .022, 0

    # ------------------------------------------------------------ performance verbs
    @staticmethod
    def _arm(side, p):
        s = -1 if side == 'R' else 1
        lift, spread, inward = p
        return (-lift, -s * spread, -s * inward)

    def pose(self, t, name, d=.3, over=.10):
        """Blend to a library pose; a trailing '~' mirrors it left/right."""
        p = POSES[name.rstrip('~')]
        if name.endswith('~'):
            p = dict(R=p['L'], L=p['R'], body=(p['body'][0], -p['body'][1], -p['body'][2]))
        for k in 'RL':
            self.t[k].to(t, d, self._arm(k, p[k]), over)
        self.t['body'].to(t, d * 1.1, p['body'], over)

    def face_to(self, t, x, y, d=.3):
        """Turn head, then torso, toward a set-local point without leaving the seat."""
        px, py, _ = self.t['loc'].rest
        want = math.degrees(math.atan2(x + self.o[0] - px, -(y + self.o[1] - py)))
        delta = (want - self.t['yaw'].rest[2] + 180) % 360 - 180
        head = max(-58, min(58, delta * .75))
        twist = max(-36, min(36, delta - head))
        self.t['body'].to(t + .05, d * 1.2, (2, 0, twist), .08)
        self.look_at(t, head, 0, 0, d)

    def cheer(self, t0, t1, rate=2.2, hop=.07):
        """Synchronised celebration loop."""
        q, i, t = 1 / rate, 0, t0
        while t < t1 - .05:
            self.pose(t, 'cheer', q * .45); self.pose(t + q * .5, 'cheer_dn', q * .4)
            self.look_at(t, 8 * (-1) ** i, -6, 6 * (-1) ** i, q * .5)
            if hop:
                self.hop(t, hop, q * .8)
            t += q; i += 1

    def arm_to(self, t, side, lift, spread, inward, d=.3):
        self.t[side].to(t, d, self._arm(side, (lift, spread, inward)), .08)

    def lean(self, t, fwd=0, side=0, twist=0, d=.3):
        """Torso only: side + = viewer right for an actor facing the camera."""
        self.t['body'].to(t, d, (fwd, side, twist), .06)

    def look_at(self, t, turn=0, nod=0, tilt=0, d=.25):
        """turn + = actor's left (viewer right); nod + = down."""
        self.t['head'].to(t, d, (nod, tilt, turn), .10)

    def gaze(self, t, turn=0, up=0, d=.10):
        self.t['gaze'].to(t, d, (0, 0, turn))

    def face(self, t, eyes, mouth=None, mood=None):
        self.face_ev.append((t, eyes, mouth))

    def move(self, t, x, y, d=.6):
        self.t['loc'].to(t, d, (x + self.o[0], y + self.o[1], None))

    def warp(self, t, x, y, yaw=None, origin=None):
        """Cut-only teleport: use exactly on a camera cut."""
        o = origin or self.o
        self.o = o
        self.t['loc'].to(t - 1 / Ctx.fps, 1 / Ctx.fps, (x + o[0], y + o[1], None))
        if yaw is not None:
            self.t['yaw'].to(t - 1 / Ctx.fps, 1 / Ctx.fps, (0, 0, yaw))

    def turn(self, t, yaw, d=.35):
        self.t['yaw'].to(t, d, (0, 0, yaw), .05)

    def stand(self, t, d=.35):
        self.t['hip'].to(t, d, (0, 0, HIP), .12)
        for k in ('lR', 'lL'):
            self.t[k].to(t, d, (0, 0, 0))

    def sit(self, t, d=.35):
        self.t['hip'].to(t, d, (0, 0, self.seat))
        for k in ('lR', 'lL'):
            self.t[k].to(t, d, (-90, 0, 0))

    def hop(self, t, h=.10, d=.36, n=1):
        base = self.t['hip'].ev[-1][2][2] if self.t['hip'].ev else (self.seat if self.sit0 else HIP)
        for i in range(n):
            a = t + i * d
            self.t['hip'].to(a, d * .45, (0, 0, base + h)); self.t['hip'].to(a + d * .45, d * .5, (0, 0, base))

    def walk(self, t, x, y, d=1., steps=4, swing=True, yaw=None):
        """Classic grounded R6 walk: legs scissor, hips dip at contact, optional arm swing."""
        if yaw is not None:
            self.turn(t - .08, yaw, .22)
        self.t['loc'].to(t, d, (x + self.o[0], y + self.o[1], None))
        q = d / steps
        for i in range(steps):
            s = 1 if i % 2 else -1
            a = t + i * q
            last = i == steps - 1
            self.t['lR'].to(a, q * .5, (34 * s, 0, 0)); self.t['lR'].to(a + q * .5, q * .5, (0, 0, 0))
            self.t['lL'].to(a, q * .5, (-34 * s, 0, 0)); self.t['lL'].to(a + q * .5, q * .5, (0, 0, 0))
            self.t['hip'].to(a, q * .5, (0, 0, HIP - .07)); self.t['hip'].to(a + q * .5, q * .5, (0, 0, HIP))
            if swing:
                self.t['R'].to(a, q * .5, self._arm('R', (-30 * s, 4, 0))); self.t['L'].to(a, q * .5, self._arm('L', (30 * s, 4, 0)))
            if last and swing:
                self.pose(a + q * .5, 'rest', q * .5)

    def shake(self, t, n=2, amp=20, d=.22):
        for i in range(n * 2):
            self.look_at(t + i * d, amp if i % 2 else -amp, 2, 0, d)
        self.look_at(t + n * 2 * d, 0, 0, 0, d)

    def nod(self, t, n=2, amp=12, d=.16):
        for i in range(n):
            self.look_at(t + 2 * i * d, 0, amp, 0, d); self.look_at(t + (2 * i + 1) * d, 0, -2, 0, d)

    def _latest(self, k, t):
        """Authored value of one channel at time t (events may be listed in any order)."""
        v = list(self.t[k].rest)
        for _, _, tg, _ in sorted((e for e in self.t[k].ev if e[0] <= t + 1e-6), key=lambda e: e[0]):
            v = [a if b is None else b for a, b in zip(v, tg)]
        return v

    def aim(self, t, side, x, y, z, d=.3, over=.05):
        """Point an arm so the hand goes to a set-local point: shoulders to grab, plates to push, chips to pick."""
        body = Euler([D(a) for a in self._latest('body', t)]).to_matrix()
        yaw = Euler((0, 0, D(self._latest('yaw', t)[2]))).to_matrix()
        lx, ly, lz = self._latest('loc', t)
        w = yaw.transposed() @ Vector((x + self.o[0] - lx, y + self.o[1] - ly, z - lz)) - Vector((0, 0, self._latest('hip', t)[2] + .2))
        v = (body.transposed() @ w - Vector((-.6 if side == 'R' else .6, 0, .6))).normalized()
        self.t[side].to(t, d, (-math.degrees(math.acos(max(-1, min(1, -v.z)))), 0, math.degrees(math.atan2(v.x, -v.y))), over)

    def laugh(self, t0, t1, rate=4.4, amp=1.):
        """Rocking belly laugh; each actor gets a slightly different rhythm."""
        q = 1 / (rate * (.9 + .2 * random.Random(self.name).random()))
        t, i = t0, 0
        while t < t1 - .04:
            self.t['body'].to(t, q * .5, ((-12 if i % 2 else 5) * amp, 3 * (-1) ** (i // 2), 0))
            self.look_at(t, 5 * (-1) ** (i // 2), (-14 if i % 2 else 4) * amp, 0, q * .5)
            t += q * .5; i += 1

    def tremble(self, t0, t1, amp=1.2, rate=11):
        """Nervous shaking around the pose held at t0; whatever sits on the tray shakes too."""
        b = self._latest('body', t0)
        for i in range(int((t1 - t0) * rate)):
            s = 1 if i % 2 else -1
            self.t['body'].to(t0 + i / rate, 1 / rate, (b[0] + .5 * amp * s, b[1] + amp * s, b[2]))
        self.t['body'].to(t1, .1, b)

    def chop(self, t0, t1, rate=3., amp=1.):
        """Alternating anticipation/strike poses; returns strike times for props and SFX."""
        q, hits, t = 1 / rate, [], t0
        while t + q <= t1 + 1e-6:
            up = tuple(b + (a - b) * amp for a, b in zip(POSES['chop_up']['R'], POSES['chop_dn']['R']))
            self.t['R'].to(t, q * .55, self._arm('R', up)); self.t['R'].to(t + q * .55, q * .25, self._arm('R', POSES['chop_dn']['R']), .06)
            self.t['body'].to(t, q * .55, (5, 0, 0)); self.t['body'].to(t + q * .55, q * .25, (12, 0, 0))
            hits.append(round(t + q * .8, 3)); t += q
        self.t['L'].to(t0, .2, self._arm('L', POSES['chop_dn']['L']))
        return hits

    def chew(self, t0, t1, rate=6):
        for i in range(int((t1 - t0) * rate)):
            self.face(t0 + i / rate, self.face_ev[-1][1] if self.face_ev else 'neutral', 'chew2' if i % 2 else 'chew1')

    # ------------------------------------------------------------ bake
    def bake(self, on_from=0, idle=True):
        """Layer blinks, lip-sync and breathing over the authored performance, then key faces."""
        end = Ctx.end / Ctx.fps
        rnd = random.Random(self.name)
        ev = sorted(self.face_ev, key=lambda e: e[0]) or [(0, 'neutral', 'neutral')]
        if ev[0][0] > 0:
            ev.insert(0, (0, 'neutral', 'neutral'))
        ey, mo, last = [], [], 'neutral'
        for t, e, m in ev:
            ey.append((t, e)); last = m or last; mo.append((t, last))
        at = lambda seq, t: [v for s, v in seq if s <= t + 1e-6][-1]
        blinks, t = [], rnd.uniform(1, 3)
        while t < end:
            if at(ey, t) not in ('wide', 'awe', 'blink', 'happy', 'narrow', 'suspicious', 'rage', 'angry') and all(abs(t - s) > .25 for s, _ in ey):
                blinks.append(t)
            t += rnd.uniform(2.0, 4.2)
        for t in blinks:
            v = at(ey, t); ey += [(t, 'blink'), (t + .11, v)]
        ey.sort(key=lambda e: e[0])
        for cues in self.speech:                   # [(time, openness 0..1)...] from audio.py
            for t, o in cues:
                base = at(sorted((x for x in mo if x[1][:4] not in ('talk', 'mad_', 'glad')), key=lambda e: e[0]), t)
                fam = {'frown': 'mad', 'grit': 'mad', 'grim': 'mad', 'smile': 'glad', 'grin': 'glad', 'joy': 'glad', 'smirk': 'glad', 'evil': 'glad'}.get(base, 'talk')
                mo.append((t, base if o < .18 else f'{fam}_a' if o < .55 else f'{fam}_b'))
        mo.sort(key=lambda e: e[0])
        for seq, builder, kind in ((ey, faces.eyes, 'eyes'), (mo, faces.mouth, 'mouth')):
            for name in {v for _, v in seq}:
                ob = builder(name, self.facepivot)
                ob.name = f'{self.name} {kind} {name}'
                sw = Switch(ob, False)
                prev = None
                for i, (t, v) in enumerate(seq):
                    if i + 1 < len(seq) and frame(seq[i + 1][0]) == frame(t):
                        continue
                    on = v == name
                    if on != prev:
                        sw.set(t, on); prev = on
                sw.bake()
        if idle:                                    # breathing: tiny independent torso scale
            ph = rnd.uniform(0, 2)
            for i in range(int(end / 1.1) + 2):
                k = 1 + .010 * (1 if i % 2 else -1)
                self.body.scale = (1, 1 + (k - 1) * 1.5, k)
                self.body.keyframe_insert('scale', frame=1 + round((i * 1.1 - ph) * Ctx.fps))


def _ruffle(a, i):
    return 1 + .045 * math.sin(a * 12)


def _pleat(a, i):
    return 1 + (.018 if i > 3 else 0) * math.sin(a * 14)
