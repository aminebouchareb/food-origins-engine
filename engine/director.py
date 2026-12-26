"""Interprets an episode's scene.json: sets, cast, props, timed events, effects and camera shots."""
import math, random
import bpy
from mathutils import Vector
from .core import Ctx, D, track, Switch, empty, link, frame, bake_tracks, light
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

    def arc(self, t, x, y, z, h=.6, d=.6, turns=0.):
        """Ballistic throw to a point, peaking h above the higher end. Keyed every frame so gravity reads as gravity."""
        a, b = self._at(), (x, y, z)
        top = max(a[2], z) + h
        up, dn = math.sqrt(max(1e-6, top - a[2])), math.sqrt(max(1e-6, top - z))
        n, r0 = max(2, round(d * Ctx.fps)), self._rot()
        for i in range(n):
            k = (i + 1) / n
            q = k * (up + dn) - up
            self.loc.to(t + i / Ctx.fps, 1 / Ctx.fps, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, top - q * q))
        if turns:
            self.rot.to(t, d, (r0[0] + 360 * turns, r0[1] + 90 * turns, r0[2]))

    def _rot(self):
        r = list(self.rot.rest)
        for _, _, tg, _ in self.rot.ev:
            r = [a if b is None else b for a, b in zip(r, tg)]
        return r

    def rattle(self, t, t1, amp=1.6, rate=14):
        """Small nervous tilt around the current rotation."""
        r = self._rot()
        for i in range(int((t1 - t) * rate)):
            s = 1 if i % 2 else -1
            self.rot.to(t + i / rate, 1 / rate, (r[0] + amp * s, r[1] - amp * s * .7, r[2]))
        self.rot.to(t1, .06, r)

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
    'saltbowl': P.saltbowl, 'tablecloth': P.tablecloth, 'chair': P.chair, 'table': P.table, 'board': P.board, 'slips': P.slips, 'bag': P.bag,
    'cloche': P.cloche, 'fork': P.fork, 'door': P.door, 'mountain': P.mountain, 'cog': P.cog, 'group': None, 'one': None,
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
            before = set(Ctx.mats)
            self.sets[n] = dict(sets.SETS[d['type']](o), origin=o)
            self.sets[n]['sky'] = _Glow(n, [m for k, m in Ctx.mats.items() if k not in before and k.startswith(('Sky', 'Shaft'))])
        for n, d in s.get('lights', {}).items():       # episode-specific lamps: 'set.name'
            st, ln = n.split('.')
            o = self.sets[st]['origin']
            w = lambda p: (p[0] + o[0], p[1] + o[1], p[2])
            self.sets[st]['lights'][ln] = light(f'{st} {ln}', d.get('type', 'AREA'), w(d['at']), d.get('power', 0), tuple(d.get('color', (1, 1, 1))),
                                                d.get('size', .8), w(d['to']) if 'to' in d else None, spot=d.get('spot', 60))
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
        if '+' in who:                                 # 'plate+chips+lid': the same verb for each
            for w in who.split('+'):
                self._event([t, w, verb, *args, dict(kw)])
            return
        if who.startswith('light:'):
            st, ln = who[6:].split('.')
            if ln == 'sky':                            # daylight: level multiplies the windows and light shafts
                track(self.sets[st]['sky'], 'level', (1.,)).to(t, args[1] if len(args) > 1 else .4, (args[0],))
                return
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


class _Glow:
    """One animatable level for every glowing window material of a set."""

    def __init__(self, name, mats):
        self.name, self.s = f'Sky level {name}', []
        for m in mats:
            for n in m.node_tree.nodes:
                k = n.inputs['Emission Strength'] if n.type == 'BSDF_PRINCIPLED' else n.inputs[1] if n.type == 'MATH' else None
                if k:
                    self.s.append((k, k.default_value))

    @property
    def level(self): return 1.

    @level.setter
    def level(self, v):
        for k, base in self.s:
            k.default_value = base * v

    def keyframe_insert(self, path, frame):
        for k, _ in self.s:
            k.keyframe_insert('default_value', frame=frame)


class _Dof:
    """Lets dof properties share Track's interface through the camera datablock."""

    def __init__(self, cd):
        object.__setattr__(self, 'cd', cd)
        object.__setattr__(self, 'name', 'Camera dof')

    def __setattr__(self, k, v): setattr(self.cd.dof, k, v)
    def keyframe_insert(self, path, frame): self.cd.keyframe_insert('dof.' + path, frame=frame)
