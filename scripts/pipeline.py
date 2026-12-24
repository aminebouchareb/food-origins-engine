"""One entry point: check -> audio -> build -> smoke -> preview -> (approval) -> render -> assemble.

Audio runs before build because lip-sync is baked from the generated speech.
The full render never starts without --allow-full.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FF = os.getenv('FFMPEG', 'ffmpeg')
PY = os.getenv('FO_PYTHON', sys.executable)


def run(cmd, **k):
    return subprocess.run([str(x) for x in cmd], check=True, **k)


def probe(path):
    """Frame count, size, fps, duration and streams using ffmpeg alone (ffprobe not required)."""
    r = subprocess.run([FF, '-hide_banner', '-i', str(path), '-map', '0:v:0', '-c', 'copy', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r)
    v = re.search(r'Video: (\w+).*?(\d{3,4})x(\d{3,4}).*?([\d.]+) fps', r)
    a = re.search(r'Audio: (\w+)', r)
    return dict(duration=round(int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]), 2), codec=v[1], width=int(v[2]), height=int(v[3]),
                fps=float(v[4]), frames=int(re.findall(r'frame=\s*(\d+)', r)[-1]), audio=a[1] if a else None)


def grade(h, captions):
    """Highlight bloom, gentle vignette and grain-free sharpening; then subtitles on top."""
    s = max(3, round(h * .011))
    g = (f'format=gbrp,split[a][b];[b]lutrgb=r=max(val-188\\,0)*2.4:g=max(val-188\\,0)*2.4:b=max(val-188\\,0)*2.4,gblur=sigma={s}:steps=3,format=gbrp[g];'
         f'[a]format=gbrp[a0];[a0][g]blend=all_mode=screen:all_opacity=0.42,format=gbrp,'      # screen in RGB: in YUV it shifts every hue
         f'scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,vignette=PI/9,eq=contrast=1.03:saturation=1.04,unsharp=3:3:0.35')
    if captions:
        g += ',ass=captions.ass:fontsdir=fonts'
    return g + ',format=yuv420p'


def encode(o, frames, out, fps, first, count, captions, crf, height, total):
    fonts = o / 'fonts'
    fonts.mkdir(exist_ok=True)
    for f in (ROOT / 'assets' / 'fonts').glob('*.ttf'):
        shutil.copy2(f, fonts / f.name)
    vf = grade(height, captions and (o / 'captions.ass').exists())
    if first + count - 1 >= total:                 # comic cut to black on the final two frames
        vf += f",drawbox=color=black:t=fill:enable='gte(n,{count - 2})'"
    cmd = [FF, '-v', 'error', '-y', '-framerate', fps, '-start_number', first, '-i', frames.resolve() / 'frame_%04d.png']
    if (o / 'audio.wav').exists():
        cmd += ['-ss', (first - 1) / fps, '-i', 'audio.wav', '-af', 'loudnorm=I=-14:TP=-2:LRA=11,aresample=48000', '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-frames:v', count, '-t', count / fps, '-filter_complex', f'[0:v]{vf}[v]', '-map', '[v]']
    if (o / 'audio.wav').exists():
        cmd += ['-map', '1:a']
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', crf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', out]
    run(cmd, cwd=o)
    info = probe(o / out)
    print('ENCODED', (o / out).resolve(), json.dumps(info))
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stage', choices=['check', 'audio', 'build', 'smoke', 'preview', 'animatic', 'render', 'assemble'])
    p.add_argument('--episode', default='potato_chips'); p.add_argument('--quality', choices=['draft', 'final'], default='draft')
    p.add_argument('--preset', help='override render preset: check, draft, preview, final')
    p.add_argument('--device', default=os.getenv('FO_DEVICE', 'auto'), help='auto or cpu'); p.add_argument('--shard', default='0/1', help='i/n contiguous slice, for parallel runners')
    p.add_argument('--allow-full', action='store_true'); p.add_argument('--no-captions', action='store_true')
    p.add_argument('--blender', default=os.getenv('BLENDER', 'blender'))
    a = p.parse_args()
    ep = ROOT / 'episodes' / a.episode
    d = json.loads((ep / 'timeline.json').read_text(encoding='utf-8'))
    o = ROOT / 'output' / a.episode / a.quality
    o.mkdir(parents=True, exist_ok=True)
    fps, total = d['fps'], round(d['fps'] * d['duration'])
    blend = o / 'episode.blend'

    def render(frames, preset, folder):
        if not blend.exists():
            p.error('Run audio, then build, first.')
        t = time.time()
        run([a.blender, '-b', blend, '--python-exit-code', '1', '--python', ROOT / 'engine' / 'render.py', '--', '--frames', frames, '--out', folder,
             '--preset', preset, '--device', a.device, '--shard', a.shard])
        print(f'{preset} {frames} shard {a.shard}: {time.time() - t:.0f}s')

    if a.stage == 'check':
        for n in (a.blender, FF, 'espeak-ng'):
            print(n, '->', shutil.which(n) or ('OK' if Path(n).exists() else 'MISSING'))
        k = subprocess.run([PY, '-c', 'import importlib.util as u;print(bool(u.find_spec("kokoro")))'], capture_output=True, text=True).stdout.strip()
        print('kokoro voices ->', k, '| CPUs', os.cpu_count(), '| free disk GB', round(shutil.disk_usage(o).free / 1e9, 1))
    elif a.stage == 'audio':
        run([PY, ROOT / 'scripts' / 'audio.py', ep / 'timeline.json', o])
    elif a.stage == 'build':
        run([a.blender, '-b', '--python-exit-code', '1', '--python', ROOT / 'engine' / 'build.py', '--', '--episode', ep, '--out', o])
    elif a.stage == 'smoke':
        ks = [round(t * fps) + 1 for t in d.get('stills', [0, 26, 42, 59])]
        render(','.join(map(str, ks)), a.preset or 'preview', o / 'stills')
    elif a.stage == 'preview':
        render(f'1-{5 * fps}', a.preset or 'preview', o / 'preview_frames')
        encode(o, o / 'preview_frames', 'preview.mp4', fps, 1, 5 * fps, not a.no_captions, 17, 1280, total)
    elif a.stage == 'animatic':
        render(f'1-{total}', a.preset or 'check', o / 'animatic_frames')
        encode(o, o / 'animatic_frames', 'animatic.mp4', fps, 1, total, not a.no_captions, 21, 480, total)
    elif a.stage == 'render':
        if not a.allow_full:
            p.error('The full render needs explicit approval: --allow-full')
        render(f'1-{total}', a.preset or 'final', o / 'frames')
    elif a.stage == 'assemble':
        miss = [i for i in range(1, total + 1) if not (o / 'frames' / f'frame_{i:04d}.png').is_file()]
        if miss:
            p.error(f'Missing {len(miss)} frames; first {miss[:5]}. Run render again to resume.')
        i = encode(o, o / 'frames', 'episode.mp4', fps, 1, total, not a.no_captions, 17, 1920, total)
        assert (i['width'], i['height'], i['frames'], i['audio']) == (1080, 1920, total, 'aac') and abs(i['duration'] - d['duration']) < .1, i


if __name__ == '__main__':
    main()
