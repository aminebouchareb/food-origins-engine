"""Build an editable .blend from episodes/<id>/{timeline,scene}.json. Run inside Blender 4.2+.
blender -b --python-exit-code 1 --python engine/build.py -- --episode DIR --out DIR
"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy
from engine import core, fx
from engine.director import Director


def fcurves(action):
    if hasattr(action, 'fcurves'):
        return list(action.fcurves)
    return [f for l in action.layers for s in l.strips for b in s.channelbags for f in b.fcurves]


def style_keys():
    """Authored motion eases in and out; particle motion stays linear."""
    particle = {o.name for o in bpy.data.objects if o.name.split('.')[0] in ('steam', 'mote', 'bubble', 'salt', 'drop', 'burst', 'crumb', 'wipe', 'fling')}
    users = {o.animation_data.action.name for o in bpy.data.objects if o.name in particle and o.animation_data and o.animation_data.action}
    n = 0
    for a in bpy.data.actions:
        mode = 'LINEAR' if a.name in users else 'SINE'
        for f in fcurves(a):
            if 'hide_' in f.data_path:
                continue
            for k in f.keyframe_points:
                k.interpolation = mode
                k.easing = 'EASE_IN_OUT'
                n += 1
    return n


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--episode', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--quality', default='draft')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    t0 = time.time()
    a.out.mkdir(parents=True, exist_ok=True)
    data = json.loads((a.episode / 'timeline.json').read_text(encoding='utf-8'))
    spec = json.loads((a.episode / 'scene.json').read_text(encoding='utf-8'))
    sp = a.out / 'speech.json'
    speech = json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else []
    if not speech:
        print('NOTE: no speech.json yet - run the audio stage first for lip-sync')
    fps, end = data['fps'], round(data['duration'] * data['fps'])
    sc = core.reset(fps, end)
    fx.CAM_FACING.clear()
    sc.render.fps, sc.frame_start, sc.frame_end = fps, 1, end
    w = bpy.data.worlds.new('World'); sc.world = w
    if not w.node_tree:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.36, .36, .48, 1), .14
    # PBR Neutral keeps toy-like saturated colour; AgX turns golden food pink
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = spec.get('exposure', 0.)
    Director(spec, speech).build()
    n = style_keys()
    sc.render.engine = 'CYCLES'
    sc.frame_set(1)
    f = a.out / 'episode.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(f.resolve()), compress=True)
    print(f'BUILT {f} objects={len(bpy.data.objects)} meshes={len(bpy.data.meshes)} keys={n} seconds={time.time() - t0:.1f}')


if __name__ == '__main__':
    main()
