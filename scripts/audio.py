"""Speech, lip-sync cues, original music, SFX, mix and word-synced ASS captions. Fully offline and open source.

Voices: Kokoro-82M (Apache-2.0) when importable, otherwise eSpeak NG as a fallback. Set FO_TTS=kokoro|espeak to force.
Writes audio.wav (48 kHz stereo), speech.json (used by engine/build.py), captions.ass and audio_report.json.
"""
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np

SR = 48000
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import sound

DEFAULT_CAST = {   # voice, speaking rate, pitch factor
    'N': ('bm_george', 1.12, 1.0), 'C': ('bm_lewis', 1.05, 1.0), 'W': ('am_puck', 1.12, 1.06),
    'G': ('am_michael', 1.0, .96), 'D': ('af_heart', 1.12, 1.06), 'D2': ('af_bella', 1.12, 1.0), 'T': ('am_fenrir', 1.08, .98)}
ESPEAK = {'N': (165, 50), 'C': (175, 65), 'W': (170, 57), 'G': (160, 35), 'D': (180, 72), 'D2': (180, 60), 'T': (180, 45)}


def resample(x, a, b):
    if a == b:
        return x
    n = int(len(x) * b / a)
    return np.interp(np.arange(n) * a / b, np.arange(len(x)), x)


def trim(x, sr, th=.012):
    i = np.flatnonzero(np.abs(x) > th * np.abs(x).max())
    a, b = max(0, i[0] - int(.012 * sr)), min(len(x), i[-1] + int(.05 * sr))
    return x[a:b], a / sr


class Kokoro:
    name = 'kokoro-82m'

    def __init__(self):
        from kokoro import KModel, KPipeline
        self.P, self.model, self.pipes = KPipeline, KModel(repo_id='hexgrad/Kokoro-82M'), {}

    def say(self, text, voice, speed):
        lang = voice[0]
        if lang not in self.pipes:
            self.pipes[lang] = self.P(lang_code=lang, repo_id='hexgrad/Kokoro-82M', model=self.model)
        chunks, words, off = [], [], 0.
        for r in self.pipes[lang](text, voice=voice, speed=speed):
            for tk in r.tokens or []:
                if tk.start_ts is not None and re.search(r'\w', tk.text):
                    words.append([tk.text, off + tk.start_ts, off + (tk.end_ts or tk.start_ts + .2)])
            chunks.append(np.asarray(r.audio)); off += len(chunks[-1]) / 24000
        return np.concatenate(chunks).astype(float), 24000, words


class Cached:
    """Disk cache of takes, so changing music, timing or captions never re-synthesises speech."""

    def __init__(self, make, name, folder):
        self.make, self.name, self.dir, self.eng = make, name, folder, None
        folder.mkdir(parents=True, exist_ok=True)

    def say(self, text, voice, speed):
        speed = round(speed, 2)
        f = self.dir / (hashlib.sha1(f'{self.name}|{text}|{voice}|{speed}'.encode()).hexdigest()[:16] + '.npz')
        if f.exists():
            z = np.load(f)
            return z['x'].astype(float), int(z['sr']), json.loads(str(z['words']))
        self.eng = self.eng or self.make()
        x, sr, words = self.eng.say(text, voice, speed)
        np.savez_compressed(f, x=x.astype('float32'), sr=sr, words=json.dumps(words, default=float))
        return x, sr, words


class Espeak:
    name = 'espeak-ng'

    def __init__(self):
        self.exe = shutil.which('espeak-ng') or shutil.which('espeak')
        if not self.exe:
            raise RuntimeError('No TTS available: pip install kokoro, or install espeak-ng')

    def say(self, text, spk, speed):
        s, p = ESPEAK.get(spk, (170, 50))
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'a.wav'
            subprocess.run([self.exe, '-v', 'en-us', '-s', str(int(s * speed)), '-p', str(p), '-w', str(f), text], check=True)
            with wave.open(str(f)) as w:
                return np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768., w.getframerate(), []


def engine(cache):
    want = os.getenv('FO_TTS', '')
    if want != 'espeak' and importlib.util.find_spec('kokoro'):
        return Cached(Kokoro, Kokoro.name, cache)
    if want == 'kokoro':
        raise RuntimeError('FO_TTS=kokoro but the kokoro package is not installed')
    print('Kokoro not installed: using eSpeak NG fallback voices')
    return Cached(Espeak, Espeak.name, cache)


def mouth_cues(x, sr, start, fps=15):
    """Openness envelope at 15 Hz: snappy cartoon lip-flap that follows the actual audio."""
    n = int(sr / fps)
    e = np.array([np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x), n)])
    e = e / (np.percentile(e, 92) + 1e-9)
    out, prev = [], None
    for i, v in enumerate(e):
        o = 0. if v < .16 else .4 if v < .62 else 1.
        if o == prev == 1. and i % 3 == 2:
            o = .4                       # avoid a frozen open mouth on long vowels
        if o != prev:
            out.append([round(start + i / fps, 3), o]); prev = o
    out.append([round(start + len(x) / sr, 3), 0.])
    return out


def ts(t):
    c = max(0, round(t * 100))
    return f'{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}'


def captions(lines, d, path):
    st = d.get('captions', {})
    font, size, mv = st.get('font', 'Anton'), st.get('size', 128), st.get('margin_v', 430)
    red, cyan = {w.upper() for w in st.get('red', [])}, {w.upper() for w in st.get('cyan', [])}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,10,4,2,80,80,{mv},1
Style: Legend,{font},{st.get('title_size', 56)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,{5 if st.get('title_size', 56) < 70 else 8},2,8,80,80,{st.get('title_v', 150)},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for q in lines if st.get('show', True) else []:      # captions: {"show": false} leaves the picture clean
        ws, groups, cur = q['words'], [], []
        for w in ws:
            cur.append(w)
            if len(cur) == 3 or re.search(r'[.!?,]$', w[0]) or sum(len(x[0]) for x in cur) > 13:
                groups.append(cur); cur = []
        if cur:
            groups.append(cur)
        if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) <= 2 and not re.search(r'[.!?]$', groups[-2][-1][0]):
            tail = groups.pop()
            groups[-1] += tail
        for i, g in enumerate(groups):
            end = groups[i + 1][0][1] if i + 1 < len(groups) else min(g[-1][2] + .18, q['next'])
            t = []
            for w in g:
                k = re.sub(r"[^\w']", '', w[0].upper())
                c = '&H003C3CFF&' if k in red else '&H00FFE63C&' if k in cyan else ''
                t.append((r'{\c' + c + '}' if c else '') + w[0].upper() + (r'{\c&H00FFFFFF&}' if c else ''))
            pop = r'{\fscx82\fscy82\t(0,90,\fscx104\fscy104)\t(90,150,\fscx100\fscy100)}'
            ev.append(f"Dialogue: 1,{ts(g[0][1])},{ts(end)},Word,,0,0,0,,{pop}{' '.join(t)}")
    for a, b, text in d.get('titles', []):
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Legend,,0,0,0,,{{\\fad(180,180)}}{text.upper()}")
    path.write_text(head + '\n'.join(ev) + '\n', encoding='utf-8')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('timeline', type=Path); p.add_argument('out', type=Path)
    a = p.parse_args()
    d = json.loads(a.timeline.read_text(encoding='utf-8'))
    a.out.mkdir(parents=True, exist_ok=True)
    cast = {**DEFAULT_CAST, **{k: tuple(v) for k, v in d.get('voices', {}).items()}}
    tts, N = engine(ROOT / 'output' / 'tts_cache'), int(d['duration'] * SR)
    vo, lines, rep = np.zeros((N, 2)), [], []
    dl = d['dialogue']
    for i, q in enumerate(dl):
        voice, speed, pitch = cast[q.get('voice', q['speaker'])]
        speed = q.get('speed', speed)
        slot = q['end'] - q['start']
        say = q.get('say', q['text']).replace('’', "'")
        for _ in range(4):                 # re-speak faster (never time-stretch) until the line fits its slot
            x, sr, words = tts.say(say, voice if tts.name[0] == 'k' else q['speaker'], speed)
            x, cut = trim(x, sr)
            dur = len(x) / sr / pitch
            if dur <= slot or speed > 1.5:
                break
            speed *= max(1.05, dur / slot * 1.02)
        x = resample(x, sr * pitch, SR)
        full = len(x)
        x = x[:int(slot * SR) + int(.02 * SR)]
        fade = min(len(x), int(.012 * SR)); x[-fade:] *= np.linspace(1, 0, fade)
        x = x / (np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)) + 1e-9) * .105 * q.get('gain', 1.)
        x = np.tanh(x * 1.6) / 1.6
        s = int(q['start'] * SR); e = min(N, s + len(x))
        room = .10 if q['speaker'] != 'N' else .0
        w = sound.reverb(x, room) if room else np.stack([x, x], 1)
        n = min(len(w), N - s); vo[s:s + n] += w[:n]
        txt = q['text'].replace('’', "'").split()
        L = len(x) / SR
        if len(words) == len(txt):
            ww = [[t, q['start'] + max(0, b - cut) / pitch, q['start'] + min(L, (c - cut) / pitch)] for t, (_, b, c) in zip(txt, words)]
        else:                              # estimate by syllable-ish length
            k = np.cumsum([0] + [len(t) + 2 for t in txt]) / sum(len(t) + 2 for t in txt) * L
            ww = [[t, q['start'] + k[j], q['start'] + k[j + 1]] for j, t in enumerate(txt)]
        nxt = dl[i + 1]['start'] if i + 1 < len(dl) else d['duration']
        lines.append(dict(speaker=q['speaker'], start=q['start'], end=round(q['start'] + L, 3), words=ww, next=nxt, mouth=mouth_cues(x, SR, q['start'])))
        rep.append(dict(speaker=q['speaker'], start=q['start'], slot=round(slot, 2), spoken_s=round(L, 2), rate=round(speed, 2), words_per_s=round(len(q['text'].split()) / L, 2), truncated=full > slot * SR + .05 * SR, word_timing='model' if len(words) == len(txt) else 'estimated'))
    music = sound.score(d.get('music', []), d['duration'], SR)
    sfx = sound.effects(d['effects'], d['duration'], SR)
    env = np.convolve(np.abs(vo[:, 0]), np.ones(SR // 8) / (SR // 8), 'same')
    duck = 1 - .62 * np.clip(env / .03, 0, 1)
    duck = np.convolve(duck, np.ones(SR // 6) / (SR // 6), 'same')[:, None]
    mix = vo * 1.0 + music * duck * d.get('music_gain', .55) + sfx * .8
    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    mix = mix / np.abs(mix).max() * .89
    with wave.open(str(a.out / 'audio.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
    (a.out / 'speech.json').write_text(json.dumps(lines), encoding='utf-8')
    captions(lines, d, a.out / 'captions.ass')
    (a.out / 'audio_report.json').write_text(json.dumps(dict(tts=tts.name, music='original, synthesised in scripts/sound.py', duration=d['duration'], lines=rep), indent=1))
    bad = [r for r in rep if r['truncated']]
    rushed = [x for x in rep if x['rate'] > d.get('max_rate', 99)]
    if rushed:
        raise SystemExit(f'Speech too fast for its slot: {rushed}')
    print(f"AUDIO {tts.name}: {len(rep)} lines, {len(bad)} truncated, max rate {max(r['rate'] for r in rep)}, {d['duration']}s")
    if bad:
        print('TRUNCATED', bad)


if __name__ == '__main__':
    main()
