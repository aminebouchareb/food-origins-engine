"""Render frames of a built .blend with Cycles (CPU baseline, GPU when detected). Resumable and shardable.
blender -b episode.blend --python-exit-code 1 --python engine/render.py -- --frames 1-150 --out DIR --preset draft
"""
import argparse, json, os, sys, time
from pathlib import Path
import bpy

PRESETS = {  # width, height, samples, adaptive noise threshold ('ref': thumbnails that scripts/pipeline.py compares the real frames with)
    'ref': (72, 128, 4, .2),
    'check': (270, 480, 12, .12), 'draft': (360, 640, 24, .06), 'preview': (540, 960, 20, .08), 'final': (1080, 1920, 24, .06)}


def parse_frames(s, total):
    out = []
    for part in s.split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return [f for f in out if 1 <= f <= total]


def device(want):
    sc = bpy.context.scene
    if want != 'cpu':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
            except Exception:
                continue
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                return f'{kind}: {gpus[0].name}'
    sc.cycles.device = 'CPU'
    return f'CPU x{os.cpu_count()}'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--preset', choices=PRESETS, default='draft'); p.add_argument('--device', default=os.getenv('FO_DEVICE', 'auto'))
    p.add_argument('--engine', choices=['cycles', 'eevee'], default='cycles'); p.add_argument('--samples', type=int); p.add_argument('--shard', default='0/1'); p.add_argument('--force', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    sc = bpy.context.scene
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'
    dev = device(a.device)
    r.resolution_x, r.resolution_y, c.samples, c.adaptive_threshold = PRESETS[a.preset]
    c.samples = a.samples or c.samples
    r.resolution_percentage = 100
    r.use_persistent_data = False                  # rebuild every frame: a long run once kept a cloth material black for dozens of frames
    c.use_adaptive_sampling, c.use_denoising, c.denoiser = True, True, 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 2, 2, 3, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 3., 1.
    c.use_animated_seed, c.adaptive_min_samples, c.use_light_tree = True, 6, True
    if a.engine == 'eevee':                        # comparison only: see TEST_REPORT.md
        r.engine, dev = 'BLENDER_EEVEE', 'EEVEE'
        e = sc.eevee
        e.taa_render_samples, e.use_shadows, e.use_raytracing, e.use_fast_gi = a.samples or 64, True, True, True
        e.shadow_ray_count, e.ray_tracing_options.resolution_scale = 2, '1'
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
    a.out.mkdir(parents=True, exist_ok=True)
    i, n = map(int, a.shard.split('/'))
    todo = parse_frames(a.frames, sc.frame_end)
    todo = [f for k, f in enumerate(todo) if k * n // len(todo) == i]      # contiguous chunk
    if a.preset == 'ref':
        todo.reverse()                             # another order than the real frames, so the same fault is unlikely in both
    done = []
    print(f'DEVICE {dev} preset={a.preset} frames={len(todo)}', flush=True)
    for f in todo:
        out = a.out / f'frame_{f:04d}.png'
        if not a.force and out.is_file() and out.stat().st_size > 1000:
            continue
        t = time.time()
        sc.frame_set(f)
        tmp = a.out / f'_part_{f:04d}.png'          # atomic: a killed job never leaves a half frame
        r.filepath = str(tmp.resolve())
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, out)
        done.append(round(time.time() - t, 2))
        print(f'FRAME {f} {done[-1]}s', flush=True)
    if done:
        rep = dict(device=dev, preset=a.preset, frames=len(done), seconds=round(sum(done), 1), median=sorted(done)[len(done) // 2])
        (a.out.parent / f'render_{a.preset}_{i}.json').write_text(json.dumps(rep, indent=1))
        print('RENDERED', json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
