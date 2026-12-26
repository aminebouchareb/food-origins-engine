"""Scene context, materials, mesh primitives and sparse keyframe tracks (Blender 4.2+)."""
import math, random
import bpy, bmesh
from mathutils import Vector, Euler

D = math.radians


class Ctx:
    """Per-build state shared by all modules."""
    fps = 30
    end = 1800
    mats = {}
    meshes = {}
    tracks = {}
    scene = None


def reset(fps, end):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Ctx.fps, Ctx.end = fps, end
    Ctx.mats, Ctx.meshes, Ctx.tracks = {}, {}, {}
    Ctx.scene = bpy.context.scene
    random.seed(23)
    return Ctx.scene


def frame(t):
    return max(1, min(Ctx.end + 1, round(t * Ctx.fps) + 1))


# ---------------------------------------------------------------- materials
def mat(name, color=(.8, .8, .8), rough=.55, metal=0., kind='plain', **k):
    """Cached material. kind: plain cloth wood planks brick tiles emit glass vcol fade stripes."""
    if name in Ctx.mats:
        return Ctx.mats[name]
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.diffuse_color = (*color, 1)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bs = N.get('Principled BSDF')
    I = bs.inputs
    I['Base Color'].default_value = (*color, 1)
    I['Roughness'].default_value = rough
    I['Metallic'].default_value = metal
    if 'specular' in k:
        I['Specular IOR Level'].default_value = k['specular']
    if k.get('coat'):
        I['Coat Weight'].default_value = k['coat']
        I['Coat Roughness'].default_value = .15

    def new(t, **vals):
        n = N.new(t)
        for a, v in vals.items():
            if a in n.inputs:
                n.inputs[a].default_value = v
            else:
                setattr(n, a, v)
        return n

    def bump(src, strength, dist=.01):
        b = new('ShaderNodeBump', Strength=strength, Distance=dist)
        L.new(src, b.inputs['Height'])
        L.new(b.outputs[0], I['Normal'])

    def coords(axis, scale=1.):
        """2D world-space mapping on the plane 'xy', 'xz' or 'yz'."""
        g = new('ShaderNodeNewGeometry')
        s, c = new('ShaderNodeSeparateXYZ'), new('ShaderNodeCombineXYZ')
        L.new(g.outputs['Position'], s.inputs[0])
        L.new(s.outputs[axis[0].upper()], c.inputs[0])
        L.new(s.outputs[axis[1].upper()], c.inputs[1])
        v = new('ShaderNodeVectorMath', operation='SCALE')
        v.inputs['Scale'].default_value = scale
        L.new(c.outputs[0], v.inputs[0])
        return v.outputs[0]

    c2 = (*k.get('color2', tuple(x * .72 for x in color)), 1)
    if kind == 'cloth':
        t = new('ShaderNodeTexCoord')
        n = new('ShaderNodeTexNoise', Scale=k.get('scale', 90.), Detail=2.)
        L.new(t.outputs['Object'], n.inputs['Vector'])
        bump(n.outputs[0], .25, .004)
        I['Sheen Weight'].default_value = .25
    elif kind == 'wood':
        t = new('ShaderNodeTexCoord')
        mp = new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = k.get('stretch', (1.2, 9, 9))
        n = new('ShaderNodeTexNoise', Scale=2.2, Detail=4., Distortion=.6)
        r = new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = c2, (*color, 1)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .38, .62
        L.new(t.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs['Vector'])
        L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], I['Base Color'])
        bump(n.outputs[0], .2, .006)
    elif kind in ('planks', 'brick', 'tiles'):
        v = coords(k.get('axis', 'xy'))
        p = dict(planks=(1.9, .24, .006), brick=(.46, .17, .014), tiles=(.62, .62, .012))[kind]
        w, h, mortar = k.get('size', p[:2]) + (k.get('mortar', p[2]),)
        b = new('ShaderNodeTexBrick')
        b.offset = 0. if kind == 'tiles' else .5
        for a, val in {'Scale': 1., 'Brick Width': w, 'Row Height': h, 'Mortar Size': mortar,
                       'Mortar Smooth': .25, 'Bias': 0., 'Color1': (*color, 1), 'Color2': c2,
                       'Mortar': (*k.get('grout', tuple(x * .3 for x in color)), 1)}.items():
            b.inputs[a].default_value = val
        L.new(v, b.inputs['Vector'])
        n = new('ShaderNodeTexNoise', Scale=5., Detail=5.)
        st = new('ShaderNodeVectorMath', operation='MULTIPLY')
        st.inputs[1].default_value = (1, 9, 1) if kind == 'planks' else (1, 1, 1)
        L.new(v, st.inputs[0]); L.new(st.outputs[0], n.inputs['Vector'])
        mx = new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        mx.inputs[0].default_value = k.get('dirt', .45)
        L.new(b.outputs['Color'], mx.inputs[6]); L.new(n.outputs[0], mx.inputs[7])
        g = new('ShaderNodeBrightContrast', Bright=.05)
        L.new(mx.outputs[2], g.inputs[0]); L.new(g.outputs[0], I['Base Color'])
        inv = new('ShaderNodeMath', operation='SUBTRACT')
        inv.inputs[0].default_value = 1.
        L.new(b.outputs['Fac'], inv.inputs[1])
        bump(inv.outputs[0], .5, .012)
    elif kind == 'stripes':
        v = coords(k.get('axis', 'xz'))
        w = new('ShaderNodeTexWave', Scale=k.get('scale', 1.1))
        r = new('ShaderNodeValToRGB')
        r.color_ramp.interpolation = 'CONSTANT'
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*color, 1), c2
        r.color_ramp.elements[1].position = .5
        L.new(v, w.inputs['Vector']); L.new(w.outputs[0], r.inputs[0]); L.new(r.outputs[0], I['Base Color'])
    elif kind == 'emit':
        I['Emission Color'].default_value = (*color, 1)
        I['Emission Strength'].default_value = k.get('power', 3.)
    elif kind == 'glass':
        I['Transmission Weight'].default_value = 1.
        I['IOR'].default_value = 1.2
    elif kind == 'vcol':          # food: colour painted per vertex by the food builders
        a = new('ShaderNodeVertexColor', layer_name='Col')
        L.new(a.outputs[0], I['Base Color'])
        n = new('ShaderNodeTexNoise', Scale=k.get('scale', 45.), Detail=3.)
        t = new('ShaderNodeTexCoord')
        L.new(t.outputs['Object'], n.inputs['Vector'])
        bump(n.outputs[0], k.get('bump', .35), .004)
        I['Subsurface Weight'].default_value = k.get('sss', 0.)
        I['Subsurface Radius'].default_value = (.03, .015, .006)
        if k.get('alpha'):
            I['Alpha'].default_value = k['alpha']
        if k.get('glow'):
            L.new(a.outputs[0], I['Emission Color'])
            I['Emission Strength'].default_value = k['glow']
    elif kind == 'fade':          # soft camera-facing puff; object colour alpha drives opacity
        N.remove(bs)
        t = new('ShaderNodeTexCoord')
        ln = new('ShaderNodeVectorMath', operation='LENGTH')
        L.new(t.outputs['Object'], ln.inputs[0])
        r = new('ShaderNodeMapRange')
        for i, val in zip((1, 2, 3, 4), (k.get('inner', 0.), .5, 1., 0.)):
            r.inputs[i].default_value = val
        r.interpolation_type = 'SMOOTHERSTEP'
        L.new(ln.outputs['Value'], r.inputs[0])
        o = new('ShaderNodeObjectInfo')
        mu = new('ShaderNodeMath', operation='MULTIPLY')
        L.new(r.outputs[0], mu.inputs[0]); L.new(o.outputs['Alpha'], mu.inputs[1])
        fac = mu.outputs[0]
        if k.get('noise', True):
            n = new('ShaderNodeTexNoise', Scale=3.5, Detail=3.)
            L.new(t.outputs['Object'], n.inputs['Vector'])
            m2 = new('ShaderNodeMath', operation='MULTIPLY')
            L.new(fac, m2.inputs[0]); L.new(n.outputs[0], m2.inputs[1])
            fac = m2.outputs[0]
        tr = new('ShaderNodeBsdfTransparent')
        em = new('ShaderNodeEmission', Strength=k.get('power', 1.))
        em.inputs[0].default_value = (*color, 1)
        ms = new('ShaderNodeMixShader')
        L.new(fac, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], N.get('Material Output').inputs[0])
    if kind in ('emit', 'fade', 'vcol'):
        m.cycles.emission_sampling = 'NONE'     # area lights do the lighting; avoids thousands of mesh lamps
    Ctx.mats[name] = m
    return m


# ---------------------------------------------------------------- objects
def link(name, data, loc=(0, 0, 0), parent=None, rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, data)
    Ctx.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = [D(r) for r in rot]
    o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    return o


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    return link(name, None, loc, parent, rot)


def mesh(name, verts, faces, material, smooth=True, sharp=40, colors=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    mats = material if isinstance(material, (list, tuple)) else [material]
    for m in mats:
        me.materials.append(m)
    if colors:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(colors):
            a.data[i].color = (*c, 1)
    if smooth:
        me.shade_smooth()
        if sharp:
            me.set_sharp_from_angle(angle=D(sharp))
    me.update()
    return me


def box(name, loc, dim, material, parent=None, bevel=.02, rot=(0, 0, 0), seg=2):
    key = ('box', tuple(round(x, 4) for x in dim), bevel, seg, material.name)
    me = Ctx.meshes.get(key)
    if not me:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((v.co.x * dim[0], v.co.y * dim[1], v.co.z * dim[2]))
        if bevel:
            r = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(dim) * .45),
                                segments=seg, profile=.5, affect='EDGES')
            for f in r['faces']:
                f.smooth = True
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me); bm.free()
        me.materials.append(material)
        Ctx.meshes[key] = me
    return link(name, me, loc, parent, rot)


def lathe(name, profile, material, loc=(0, 0, 0), parent=None, seg=32, rot=(0, 0, 0), wave=None, sharp=40, scale=1., cap=True):
    """Revolve [(radius, z)...] about Z. wave(angle, i) returns a radius multiplier."""
    key = ('lathe', cap, tuple(profile), seg, material.name, id(wave) if wave else 0)
    me = Ctx.meshes.get(key)
    if not me:
        verts, faces = [], []
        for i, (r, z) in enumerate(profile):
            for j in range(seg):
                a = math.tau * j / seg
                rr = r * (wave(a, i) if wave else 1)
                verts.append((rr * math.cos(a), rr * math.sin(a), z))
        n = len(profile)
        for i in range(n - 1):
            for j in range(seg):
                k = (j + 1) % seg
                faces.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
        if cap and profile[0][0] > 1e-4:
            faces.append(tuple(reversed(range(seg))))
        if cap and profile[-1][0] > 1e-4:
            faces.append(tuple(range((n - 1) * seg, n * seg)))
        me = mesh(name, verts, faces, material, sharp=sharp)
        Ctx.meshes[key] = me
    return link(name, me, loc, parent, rot, scale)


def rounded_profile(r, h, b, n=5):
    """Lathe profile of a cylinder centred on z=0 with bevel radius b."""
    p = [(.0001, -h / 2)]
    p += [(r - b + b * math.sin(math.pi / 2 * i / n), -h / 2 + b - b * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    p += [(r - b + b * math.cos(math.pi / 2 * i / n), h / 2 - b + b * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    return p + [(.0001, h / 2)]


def cyl(name, loc, r, h, material, parent=None, bevel=.012, seg=28, rot=(0, 0, 0)):
    b = min(bevel, r * .45, h * .45)
    return lathe(name, [(round(a, 5), round(z, 5)) for a, z in rounded_profile(r, h, b, 2)], material, loc, parent, seg, rot)


def ball(name, loc, scale, material, parent=None, rot=(0, 0, 0)):
    p = [(max(.0001, math.sin(math.pi * i / 10)), -math.cos(math.pi * i / 10)) for i in range(11)]
    o = lathe(name, [(round(a, 5), round(z, 5)) for a, z in p], material, loc, parent, 18, rot, sharp=0)
    o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    return o


def poly(name, pts, depth, material, loc=(0, 0, 0), parent=None, rot=(0, 0, 0), bevel=0):
    """Extrude a 2D (x, z) outline toward -Y; used for lapels, vests, aprons, signs."""
    n = len(pts)
    verts = [(x, -depth, z) for x, z in pts] + [(x, 0, z) for x, z in pts]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = mesh(name, verts, faces, material, smooth=False)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return link(name, me, loc, parent, rot)


def tube(name, pts, r, material, loc=(0, 0, 0), parent=None, rot=(0, 0, 0), cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = r, 2, 6
    s = cu.splines.new('BEZIER')
    s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts):
        b.co = p
        b.handle_left_type = b.handle_right_type = 'AUTO'
    s.use_cyclic_u = cyclic
    cu.materials.append(material)
    return link(name, cu, loc, parent, rot)


def text(name, body, size, material, loc, parent=None, rot=(90, 0, 0), extrude=.006):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.extrude = body, size, extrude
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.offset = size * .018      # fake bold with Blender's bundled font
    cu.materials.append(material)
    return link(name, cu, loc, parent, rot)


def light(name, kind, loc, power, color=(1, 1, 1), size=1., target=None, parent=None, spot=60, size_y=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = power, color
    if kind == 'AREA':
        d.shape = 'RECTANGLE' if size_y else 'DISK'
        d.size = size
        if size_y:
            d.size_y = size_y
    elif kind == 'SUN':
        d.angle = D(size)
    else:
        d.shadow_soft_size = size
    if kind == 'SPOT':
        d.spot_size, d.spot_blend = D(spot), .7
    o = link(name, d, loc, parent)
    if target:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


# ---------------------------------------------------------------- animation
class Track:
    """One animated vector channel. Collects targets, then writes sparse editable Bezier keys."""

    def __init__(self, obj, path, value):
        self.obj, self.path = obj, path
        self.rest = tuple(value)
        self.ev = []

    def to(self, t, d, target, over=0.):
        """Ease to target over [t, t+d]. None components keep their previous value. over = overshoot."""
        self.ev.append((t, d, tuple(target), over))

    def bake(self):
        if not self.ev:
            self._set(self.rest)
            return
        self.ev.sort(key=lambda e: e[0])
        cur, keys = self.rest, {}
        for i, (t, d, tg, over) in enumerate(self.ev):
            nxt = self.ev[i + 1][0] if i + 1 < len(self.ev) else 1e9
            tg = tuple(c if v is None else v for v, c in zip(tg, cur))
            if t + d <= 1e-6:                  # initial state
                cur = tg
                keys = {1: tg}
                continue
            d = min(d, max(1 / Ctx.fps, nxt - t))
            f0, f1 = frame(t), max(frame(t) + 1, frame(t + d))
            keys[f0] = cur
            if over and f1 - f0 >= 4:
                keys[f0 + round((f1 - f0) * .62)] = tuple(b + (b - a) * over for a, b in zip(cur, tg))
            keys[f1] = tg
            cur = tg
        if min(keys) > 1:
            keys[1] = self.rest
        for f in sorted(keys):
            self._set(keys[f])
            self.obj.keyframe_insert(self.path, frame=f)

    def _set(self, v):
        if self.path.startswith('rotation'):
            v = [D(x) for x in v]
        setattr(self.obj, self.path, v if len(v) > 1 else v[0])


def track(obj, path, value=None):
    key = (obj.name, path)
    if key not in Ctx.tracks:
        if value is None:
            value = getattr(obj, path)
            value = [math.degrees(x) for x in value] if path.startswith('rotation') else list(value)
        Ctx.tracks[key] = Track(obj, path, value)
    return Ctx.tracks[key]


class Switch:
    """Constant visibility windows for an object hierarchy (deterministic prop states)."""

    def __init__(self, root, on=False):
        self.root, self.start, self.ev = root, on, []

    def set(self, t, on):
        self.ev.append((t, on))

    def bake(self):
        objs = [o for o in [self.root, *self.root.children_recursive]]
        state = {1: self.start}
        for t, on in sorted(self.ev, key=lambda e: e[0]):
            state[frame(t)] = on
        for o in objs:
            if o.data is None:
                continue
            for f, on in sorted(state.items()):
                o.hide_render = o.hide_viewport = not on
                o.keyframe_insert('hide_render', frame=f)
                o.keyframe_insert('hide_viewport', frame=f)


def bake_tracks():
    for tr in Ctx.tracks.values():
        tr.bake()
