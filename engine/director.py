"""Interprets an episode's scene.json: sets, cast, props, timed events, effects and camera shots."""
import math, random
import bpy
from mathutils import Vector
from .core import Ctx, D, track, Switch, empty, link, frame, bake_tracks, text, mat, cyl
from .characters import Actor
from . import props as P, fx, sets


class Prop:
    def __init__(self, name, obj, on, origin):
        self.name, self.obj, self.o = name, obj, origin
        self.sw = Switch(obj, on)
        self.loc, self.rot = track(obj, 'location'), track(obj, 'rotation_euler')
        self.scl = None

    def show(self, t): self.sw.set(t, True)
    def hide(self, t): self.sw.set(t, False)
    def during(self, t, t1): self.sw.set(t, True); self.sw.set(t1, False)

    def move(self, t, x, y, z=None, d=.3, over=0.): self.loc.to(t, d, (x, y, z), over)
    def put(self, t, x, y, z=None): self.loc.to(t - 1 / Ctx.fps, 1 / Ctx.fps, (x, y, z))
    def spin(self, t, rx, ry, rz, d=.3, over=0.): self.rot.to(t, d, (rx, ry, rz), over)

    def scale(self, t, s, d=.2, over=0.):
        self.scl = self.scl or track(self.obj, 'scale')
        self.scl.to(t, d, (s, s, s), over)

    def hop(self, t, h=.05, d=.22, tilt=6):
        x, y, z = self._at()
        self.loc.to(t, d * .4, (None, None, z + h)); self.loc.to(t + d * .4, d * .6, (None, None, z))
        rx = [None] * 3
        base = self.rot.ev[-1][2] if self.rot.ev else self.rot.rest
        rx = [b if b is not None else r for b, r in zip(base, self.rot.rest)]
        self.rot.to(t, d * .4, (rx[0] + tilt, rx[1] - tilt * .7, None)); self.rot.to(t + d * .4, d * .6, (rx[0], rx[1], None))

    def _at(self):
        """Latest authored position (hops return here, not to the build position)."""
        p = list(self.loc.rest)
        for _, _, tg, _ in self.loc.ev:
            p = [a if b is None else b for a, b in zip(p, tg)]
        return p

    def reveal(self, t, t1, start=0):
        """Pieces pop in one by one between t and t1 (growing piles, plated portions)."""
        ps = sorted((o for o in self.obj.children if 'piece' in o or o.data), key=lambda o: o.location.z)
        for i, o in enumerate(ps):
            if i < start:
                continue
            a = t + (t1 - t) * (i - start) / max(1, len(ps) - start)
            s = o.scale[0]
            tr = track(o, 'scale', (.001,) * 3)
            tr.to(a, .12, (s, s, s), .18)

    def curl(self, t, d=.6):
        self.scale(t, 1.0, d, .1)


BUILD = {
    'fries': P.fries, 'chips': P.chips, 'slices': P.slices, 'potatoes': P.potatoes, 'popcorn': P.popcorn, 'cookies': P.cookies, 'drink': P.drink,
    'plate': P.plate, 'cutlery': P.cutlery, 'candle': P.candle, 'basket': P.basket, 'knife': P.knife, 'pan': P.pan, 'spider': P.spider,
    'saltbowl': P.saltbowl, 'tablecloth': P.tablecloth, 'chair': P.chair, 'table': P.table, 'board': P.board, 'slips': P.slips, 'bag': P.bag, 'group': None, 'one': None,
}


class Director:
    def __init__(self, spec, speech=None):
        self.s, self.speech = spec, speech or []
        self.sets, self.cast, self.props, self.groups = {}, {}, {}, {}

    # -------------------------------------------------------------- construction
    def build(self):
        s = self.s
        for i, (n, d) in enumerate(s['sets'].items()):
            o = tuple(d.get('origin', (i * 40, 0)))
            self.sets[n] = dict(sets.SETS[d['type']](o), origin=o)
        looks = s.get('looks', {})
        for n, d in s['cast'].items():
            look = dict(looks.get(d.get('look'), {}), **d.get('wear', {}))
            st = self.sets[d['set']]
            a = Actor(n, look, d.get('at', (0, 0)), d.get('yaw', 0), d.get('sit', False), st['origin'])
            self.cast[n] = a
            if d.get('sit') and d.get('chair', True):
                y = D(d.get('yaw', 0))
                P.chair((*d['at'], 0), d.get('yaw', 0), st['root'], look.get('seat', .42) - .2)
        for n, m in s.get('groups', {}).items():
            self.groups[n] = m
        for n, d in s.get('props', {}).items():
            self._prop(n, d)
        for e in s['events']:
            self._event(e)
        self._speech()
        for name, kw in s.get('fx', []):
            kw = dict(kw)
            o = self.sets[kw.pop('set')]['origin']
            if name == 'motes':
                for k in ('box_min', 'box_max'):
                    kw[k] = (kw[k][0] + o[0], kw[k][1] + o[1], kw[k][2])
            else:
                kw['at'] = (kw['at'][0] + o[0], kw['at'][1] + o[1], kw['at'][2])
            fx.FX[name](**kw)
        self._cameras()
        self._set_lights()
        for a in self.cast.values():
            a.bake()
        bake_tracks()
        for p in self.props.values():
            p.sw.bake()

    def _anchor(self, ref):
        """'tavern' | 'C.R' (hand) | 'W.tray' | 'C.body' | another prop."""
        if ref in self.sets:
            return self.sets[ref]['root']
        if '.' in ref:
            a, part = ref.split('.')
            A = self.cast[a]
            return A.hand[part] if part in 'RL' else getattr(A, part)
        return self.props[ref].obj

    def _prop(self, n, d):
        kw = dict(d.get('args', {}))
        parent, at = self._anchor(d['in']), tuple(d.get('at', (0, 0, 0)))
        k = d['kind']
        if k == 'group':
            o = empty(n, at, parent)
        elif k == 'one':
            o = P.one(kw.pop('what'), at, parent, d.get('rot', (0, 0, 0)), kw.pop('size', 1.), n, **kw)
        else:
            o = BUILD[k](loc=at, parent=parent, name=n, **{a: tuple(v) if isinstance(v, list) else v for a, v in kw.items()})
        if 'rot' in d:
            o.rotation_euler = [D(x) for x in d['rot']]
        self.props[n] = Prop(n, o, d.get('on', True), at)

    def _event(self, e):
        t, who, verb, *args = e
        kw = args.pop() if args and isinstance(args[-1], dict) else {}
        if who.startswith('@'):                        # coordinated group with a travelling wave
            lag = kw.pop('stagger', .07)
            for i, m in enumerate(self.groups[who[1:]]):
                self._event([t + i * lag, m, verb, *args, dict(kw)])
            return
        if who.startswith('light:'):
            st, ln = who[6:].split('.')
            L = self.sets[st]['lights'][ln]
            if verb == 'power':
                track(L.data, 'energy', (L.data.energy,)).to(t, args[1] if len(args) > 1 else .4, (args[0],))
            else:
                track(L.data, 'color', tuple(L.data.color)).to(t, args[3] if len(args) > 3 else .4, tuple(args[:3]))
            return
        tgt = self.cast.get(who) or self.props.get(who)
        if tgt is None:
            raise KeyError(f'Unknown target {who!r} in event {e}')
        if verb == 'warp' and 'set' in kw:
            kw['origin'] = self.sets[kw.pop('set')]['origin']
        getattr(tgt, verb)(t, *args, **kw)

    def _speech(self):
        used = {}
        for q in self.speech:
            who = self.s.get('voices', {}).get(q['speaker'], q['speaker'])
            if isinstance(who, list):
                i = used.get(q['speaker'], 0); used[q['speaker']] = i + 1
                who = who[i % len(who)]
            if who in self.cast:
                self.cast[who].speech.append(q['mouth'])

    # -------------------------------------------------------------- camera
    def _cameras(self):
        sc = Ctx.scene
        rig = empty('Camera shake')
        cd = bpy.data.cameras.new('Camera')
        cam = link('Camera', cd, parent=rig)
        tgt = empty('Camera target')
        cd.sensor_fit, cd.sensor_height, cd.clip_end, cd.clip_start = 'VERTICAL', 24, 60, .02
        cd.dof.use_dof = True
        c = cam.constraints.new('TRACK_TO')
        c.target, c.track_axis, c.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
        sc.camera = cam
        for o in fx.CAM_FACING:
            k = o.constraints.new('COPY_ROTATION'); k.target = cam
        T = {k: track(*a) for k, a in dict(loc=(cam, 'location', (0, 0, 0)), at=(tgt, 'location', (0, 1, 0)), lens=(cd, 'lens', (35,)),
                                           foc=(_Dof(cd), 'focus_distance', (3,)), stop=(_Dof(cd), 'aperture_fstop', (4,))).items()}
        one = 1 / Ctx.fps
        rnd = random.Random(5)
        for i, sh in enumerate(self.s['shots']):
            t0, t1 = sh['t']
            o = Vector((*self.sets[sh['set']]['origin'], 0))
            ks = sh['cam']                          # [[time, pos, look, fov], ...]
            for j, (t, pos, look, fov) in enumerate(ks):
                a, d = (t - one, one) if j == 0 else (ks[j - 1][0], t - ks[j - 1][0])
                if j == 0 and i == 0:
                    a = -one
                if j and d <= 0:
                    raise ValueError(f'camera keys out of order in shot {i}')
                p, l = Vector(pos) + o, Vector(look) + o
                T['loc'].to(a, d, p); T['at'].to(a, d, l)
                T['lens'].to(a, d, (12 / math.tan(D(fov) / 2),))
                f = Vector(sh['focus']) + o if 'focus' in sh else l
                T['foc'].to(a, d, ((f - p).length,)); T['stop'].to(a, d, (sh.get('fstop', 2.8) * self.s.get('camera_dof_scale', .35),))
            sc.timeline_markers.new(f"{i:02} {sh.get('name', sh['set'])}", frame=frame(t0))
            for ts, amp in sh.get('shake', []):
                tr = track(rig, 'location', (0, 0, 0))
                for q in range(6):
                    k = amp * (1 - q / 6)
                    tr.to(ts + q * .045, .045, (rnd.uniform(-k, k), 0, rnd.choice((-1, 1)) * k))
                tr.to(ts + .27, .05, (0, 0, 0))

    def _set_lights(self):
        """Only the active set's lights exist per shot: less noise and faster sampling."""
        for n, st in self.sets.items():
            for L in st['lights'].values():
                sw = Switch(L, False)
                for sh in self.s['shots']:
                    sw.set(sh['t'][0], sh['set'] == n)
                sw.bake()


class _Dof:
    """Lets dof properties share Track's interface through the camera datablock."""

    def __init__(self, cd):
        object.__setattr__(self, 'cd', cd)
        object.__setattr__(self, 'name', 'Camera dof')

    def __setattr__(self, k, v): setattr(self.cd.dof, k, v)
    def keyframe_insert(self, path, frame): self.cd.keyframe_insert('dof.' + path, frame=frame)
