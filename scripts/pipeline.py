"""One entry point: check -> audio -> build -> smoke -> preview -> (approval) -> render -> assemble.

Audio runs before build because lip-sync is baked from the generated speech.
The full render never starts without --allow-full.
"""
import argparse, json, os, shutil, subprocess, sys, time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import frames as fr

FF, FP = os.getenv('FFMPEG', 'ffmpeg'), os.getenv('FFPROBE', 'ffprobe')
FULL = (1080, 1920)
PY = os.getenv('FO_PYTHON', sys.executable)


def run(cmd, **k):
    return subprocess.run([str(x) for x in cmd], check=True, **k)


def probe(path):
    """Size, fps, duration and streams from ffprobe JSON. Frames are decoded and counted, so a damaged file cannot pass."""
    r = subprocess.run([FP, '-v', 'error', '-count_frames', '-show_format', '-show_streams', '-of', 'json', str(path)],
                       capture_output=True, text=True, encoding='utf-8', check=True)
    if r.stderr.strip():
        raise RuntimeError(f'{path} has decoding errors: {r.stderr.strip()[:500]}')
    d = json.loads(r.stdout)
    v = next(x for x in d['streams'] if x['codec_type'] == 'video')
    a = next((x for x in d['streams'] if x['codec_type'] == 'audio'), {})
    return dict(duration=round(float(d['format']['duration']), 2), codec=v['codec_name'], width=v['width'], height=v['height'],
                fps=float(Fraction(v['avg_frame_rate'])), frames=int(v['nb_read_frames']), audio=a.get('codec_name'))


def expect(info, size, frames, fps):
    """Stop unless the finished video is exactly what was asked for."""
    want = dict(width=size[0], height=size[1], frames=frames, fps=float(fps), audio='aac')
    wrong = {k: (info[k], v) for k, v in want.items() if info[k] != v}
    if wrong or abs(info['duration'] - frames / fps) > .1:
        raise RuntimeError(f'Video check failed (got, expected): {wrong}, {info}')


def thumbs(folder, ids, size=(72, 128)):
    """{frame: small RGB picture as bytes}"""
    out, n = {}, size[0] * size[1] * 3
    for k in range(0, len(ids), 30):
        part = ids[k:k + 30]
        raw = subprocess.run([FF, '-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-i', '-', '-vf', f'scale={size[0]}:{size[1]}:flags=area',
                              '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True,
                             input=b''.join((folder / f'frame_{i:04d}.png').read_bytes() for i in part)).stdout
        if len(raw) != n * len(part):
            raise RuntimeError(f'Cannot read frames {fr.ranges(part)} in {folder}')
        out.update({i: raw[j * n:(j + 1) * n] for j, i in enumerate(part)})
    return out


def grade(h, captions):
    """Highlight bloom, gentle vignette and grain-free sharpening; then subtitles on top."""
    s = max(3, round(h * .011))
    g = (f'format=gbrp,split[a][b];[b]lutrgb=r=max(val-188\\,0)*2.4:g=max(val-188\\,0)*2.4:b=max(val-188\\,0)*2.4,gblur=sigma={s}:steps=3,format=gbrp[g];'
         f'[a]format=gbrp[a0];[a0][g]blend=all_mode=screen:all_opacity=0.42,format=gbrp,'      # screen in RGB: in YUV it shifts every hue
         f'scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,vignette=PI/9,eq=contrast=1.03:saturation=1.04,unsharp=3:3:0.35')
    if captions:
        g += ',ass=captions.ass:fontsdir=fonts'
    return g + ',format=yuv420p'


def static_gain(wav, target=-14., ceiling=-3.5):
    """One fixed gain for the whole mix. Dynamic loudness would lift the written silences back up."""
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', str(wav), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', check=True)
    i = float(r.stderr.rsplit('I:', 1)[1].split('LUFS')[0])
    return f'volume={target - i:.2f}dB,aresample=192000,alimiter=limit={10 ** (ceiling / 20):.3f}:attack=1:release=60:level=false,aresample=48000'   # oversampled: crunches peak between samples


def encode(o, frames, out, fps, first, count, captions, crf, height, total, ep={}):
    fonts = o / 'fonts'
    fonts.mkdir(exist_ok=True)
    for f in (ROOT / 'assets' / 'fonts').glob('*.ttf'):
        shutil.copy2(f, fonts / f.name)
    vf = grade(height, captions and (o / 'captions.ass').exists())
    if first > 1:                                  # captions are timed from the start of the episode
        vf = f'setpts=PTS+{(first - 1) / fps}/TB,{vf},setpts=PTS-STARTPTS'
    for x, y in ep.get('blackouts', []):           # authored cuts to black, in seconds
        i, j = max(0, round(x * fps) + 1 - first), round(y * fps) - first
        if j >= 0 and i < count:
            vf += f",drawbox=color=black:t=fill:enable='between(n,{i},{j})'"
    if 'blackouts' not in ep and first + count - 1 >= total:                 # comic cut to black on the final two frames
        vf += f",drawbox=color=black:t=fill:enable='gte(n,{count - 2})'"
    cmd = [FF, '-v', 'error', '-y', '-framerate', fps, '-start_number', first, '-i', frames.resolve() / 'frame_%04d.png']
    if (o / 'audio.wav').exists():
        cmd += ['-ss', (first - 1) / fps, '-i', 'audio.wav', '-af', static_gain(o / 'audio.wav') if ep.get('loudness') == 'static' else 'loudnorm=I=-14:TP=-2:LRA=11,aresample=48000', '-c:a', 'aac', '-b:a', '320k' if ep.get('loudness') == 'static' else '192k']   # crunches overshoot 0 dB at 192k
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
    p.add_argument('stage', choices=['check', 'audio', 'build', 'smoke', 'preview', 'clips', 'animatic', 'render', 'verify', 'repair', 'assemble', 'sample'])
    p.add_argument('--episode', default='potato_chips'); p.add_argument('--quality', choices=['draft', 'final', 'review'], default='draft')
    p.add_argument('--preset', help='override render preset: check, draft, preview, final')
    p.add_argument('--device', default=os.getenv('FO_DEVICE', 'auto'), help='auto or cpu'); p.add_argument('--shard', default='0/1', help='i/n contiguous slice, for parallel runners')
    p.add_argument('--allow-full', action='store_true'); p.add_argument('--no-captions', action='store_true')
    p.add_argument('--collect', type=Path, help='verify/assemble/sample: first gather frames from the sub-folders of this folder')
    p.add_argument('--clips', default='0-5', help='clips: time windows in seconds, e.g. 0-5,28-33')
    p.add_argument('--frames', help='repair: only these frames, e.g. 12,40-45')
    p.add_argument('--blender', default=os.getenv('BLENDER', 'blender'))
    a = p.parse_args()
    ep = ROOT / 'episodes' / a.episode
    d = json.loads((ep / 'timeline.json').read_text(encoding='utf-8'))
    o = ROOT / 'output' / a.episode / a.quality
    o.mkdir(parents=True, exist_ok=True)
    fps, total = d['fps'], round(d['fps'] * d['duration'])
    blend = o / 'episode.blend'

    def render(frames, preset, folder, *extra):
        if not blend.exists():
            p.error('Run audio, then build, first.')
        t = time.time()
        ids = [i for i in fr.expand(frames) if i <= total]
        k, n = map(int, a.shard.split('/'))
        ids = [f for j, f in enumerate(ids) if j * n // len(ids) == k]
        new = [i for i in ids if '--force' in extra or not (folder / f'frame_{i:04d}.png').is_file()]

        def blender(which, preset, folder, *extra):
            run([a.blender, '-b', blend, '--python-exit-code', '1', '--python', ROOT / 'engine' / 'render.py', '--', '--frames', fr.ranges(which),
                 '--out', folder, '--preset', preset, '--device', a.device, *extra])

        if new:
            blender(new, preset, folder, *extra)
        for attempt in range(3):                   # compare with thumbnails from a second run of Blender; render odd frames again
            if not new:
                break
            blender(new, 'ref', o / 'ref_frames', '--force')
            real, ref = thumbs(folder, new), thumbs(o / 'ref_frames', new)
            new = [i for i in new if fr.gone_black(real[i], ref[i])]
            print('LOOK', f'black areas differ in frames {fr.ranges(new)}' if new else 'ok', flush=True)
            if new and attempt < 2:
                blender(new, preset, folder, '--force')
        for i in new:                              # never deliver them: a missing frame is repaired on another machine
            (folder / f'frame_{i:04d}.png').unlink()
        if new:
            raise RuntimeError(f'Frames {fr.ranges(new)} came out with black areas three times and were removed')
        print(f'{preset} {frames} shard {a.shard}: {time.time() - t:.0f}s')

    if a.stage == 'check':
        for n in (a.blender, FF, FP, 'espeak-ng'):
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
        encode(o, o / 'preview_frames', 'preview.mp4', fps, 1, 5 * fps, not a.no_captions, 17, 1280, total, d)
    elif a.stage == 'clips':                       # short review windows, without touching the rest of the episode
        wins = fr.windows(a.clips, d['duration'])
        if sum(y - x for x, y in wins) > d['duration'] / 2 and not a.allow_full:
            p.error('Clips cover more than half of the episode: --allow-full')
        render(','.join(f'{x * fps + 1}-{y * fps}' for x, y in wins), a.preset or 'preview', o / 'clip_frames')
        if a.shard == '0/1':
            for x, y in wins:
                n = (y - x) * fps
                i = encode(o, o / 'clip_frames', f'clip_{x:02}-{y:02}.mp4', fps, x * fps + 1, n, not a.no_captions, 17, 960, total, d)
                expect(i, (i['width'], i['height']), n, fps)
    elif a.stage == 'animatic':
        render(f'1-{total}', a.preset or 'check', o / 'animatic_frames')
        if a.shard == '0/1':                       # parallel jobs only render; the last call finds every frame and encodes
            i = encode(o, o / 'animatic_frames', 'animatic.mp4', fps, 1, total, not a.no_captions, 21, 480, total, d)
            expect(i, (i['width'], i['height']), total, fps)
    elif a.stage == 'render':
        if not a.allow_full:
            p.error('The full render needs explicit approval: --allow-full')
        render(f'1-{total}', a.preset or 'final', o / 'frames')
    elif a.stage in ('verify', 'repair', 'assemble', 'sample'):
        if a.collect:
            clash = fr.collect(a.collect, o / 'frames', FULL)
            if clash:
                print(f'{len(clash)} frames were delivered twice; kept one valid copy of each')
        if a.stage == 'repair' and a.frames:
            return render(a.frames, 'final', o / 'frames', '--force')
        bad = fr.validate(o / 'frames', total, FULL)
        kinds = {}
        for r in bad.values():
            kinds[r.split(':')[0]] = kinds.get(r.split(':')[0], 0) + 1
        rep = dict(total=total, valid=total - len(bad), invalid=kinds, frames=fr.ranges(bad), reasons={i: r for i, r in bad.items() if r != 'missing'})
        (o / 'frames_report.json').write_text(json.dumps(rep, indent=1))
        print('FRAMES', json.dumps({k: v for k, v in rep.items() if k != 'reasons'}), *list(rep['reasons'].items())[:20])
        if a.stage == 'repair' and bad:
            if len(bad) > fr.REPAIR_MAX and not a.allow_full:
                p.error(f'{len(bad)} frames need rendering, above the repair limit of {fr.REPAIR_MAX}: --allow-full')
            render(fr.ranges(bad), 'final', o / 'frames', '--force')
            bad = fr.validate(o / 'frames', total, FULL)
        if a.stage == 'sample':                    # proves the recovery path on whatever part of a render exists
            part = fr.longest_run(set(range(1, total + 1)) - set(bad))[:5 * fps]
            if not part:
                p.error('No valid frame yet')
            expect(encode(o, o / 'frames', 'sample.mp4', fps, part[0], len(part), not a.no_captions, 17, FULL[1], total, d), FULL, len(part), fps)
        elif bad and a.stage != 'verify':
            p.error(f'{len(bad)} invalid frames: {fr.ranges(bad)}. Run the repair stage.')
        elif a.stage == 'assemble':
            expect(encode(o, o / 'frames', 'episode.mp4', fps, 1, total, not a.no_captions, 17, FULL[1], total, d), FULL, total, fps)


if __name__ == '__main__':
    main()
