"""Create a new episode folder from a food or drink name, reusing the engine unchanged.

  python scripts/new_episode.py "popcorn" --food popcorn --place "Chicago" --year 1893
  python scripts/new_episode.py "cola" --food drink --color .16,.05,.02

Produces episodes/<id>/{timeline,scene}.json and SPEC.md: a complete 60 s story in three acts (rejected -> obsessive
remake -> everybody wants it -> modern joke). Dialogue is generic and must be fact-checked and personalised before publishing.
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = {  # food builder -> (plate args, rejected-version args, verb used in the kitchen, crunchy?)
    'chips': ({'n': 26}, {'n': 5, 'r': .16}, 'slicing'), 'fries': ({'n': 24, 'th': .06}, {'n': 6, 'th': .12}, 'cutting'),
    'popcorn': ({'n': 70}, {'n': 12, 'h': .04}, 'popping'), 'cookies': ({'n': 8}, {'n': 1}, 'baking'), 'drink': ({}, {}, 'mixing')}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('name'); p.add_argument('--food', choices=KINDS); p.add_argument('--place', default=''); p.add_argument('--year', default='')
    p.add_argument('--color', help='r,g,b for drinks'); p.add_argument('--brand', default='YUMMO'); p.add_argument('--force', action='store_true')
    a = p.parse_args()
    eid = re.sub(r'\W+', '_', a.name.lower()).strip('_')
    kind = a.food or next((k for k in KINDS if k.rstrip('s') in eid), None) or sys.exit(f'Choose --food from {", ".join(KINDS)} (or add a builder to engine/props.py FOODS)')
    out = ROOT / 'episodes' / eid
    if out.exists() and not a.force:
        sys.exit(f'{out} already exists (use --force to overwrite)')
    good, bad, doing = KINDS[kind]
    good, bad = dict(good), dict(bad)
    if a.color:
        good['color'] = bad['color'] = [float(x) for x in a.color.split(',')]
    src = json.loads((ROOT / 'episodes' / 'potato_chips' / 'scene.json').read_text(encoding='utf-8'))
    N = a.name
    keep = lambda pre: {k: v for k, v in src['props'].items() if k.startswith(pre)}
    dishes = {
        'p1': {'kind': 'plate', 'in': 'tavern', 'at': [0, .2, .705]}, 'f1': {'kind': kind, 'in': 'p1', 'at': [0, 0, .022], 'args': bad},
        'wp': {'kind': 'plate', 'in': 'W.tray', 'on': False}, 'wf': {'kind': kind, 'in': 'W.tray', 'at': [0, 0, .022], 'on': False, 'args': good},
        'p3': {'kind': 'plate', 'in': 'tavern', 'at': [0, -.02, .705], 'on': False}, 'p3f': {'kind': kind, 'in': 'p3', 'at': [0, 0, .022], 'on': False, 'args': good},
        'kp': {'kind': 'plate', 'in': 'kitchen', 'at': [0, -.05, .925], 'on': False}, 'kf': {'kind': kind, 'in': 'kp', 'at': [0, 0, .022], 'on': False, 'args': good},
        'board': src['props']['board'], 'knife': src['props']['knife'], 'pan': src['props']['pan'], 'salt': src['props']['salt'],
        'bag': {'kind': 'bag', 'in': 'T.body', 'at': [0, -.66, .40], 'args': {'w': .78, 'h': 1.02, 't': .19, 'label': a.brand, 'sub': N.upper()[:16]}}}
    for i, (x, y) in enumerate([(-.95, .1), (-.35, -.2), (.35, -.15), (.95, .1)]):
        dishes[f'g{i}'] = {'kind': 'plate', 'in': 'kitchen', 'at': [x, y, .925], 'on': False}
        dishes[f'g{i}f'] = {'kind': kind, 'in': f'g{i}', 'at': [0, 0, .022], 'on': False, 'args': good}
    props = {**keep('t_'), **keep('c_'), **keep('can'), **keep('pl_'), **{k: src['props'][k] for k in ('cloth', 'cutlery')}, **dishes}
    show = lambda t, *n: [[t, x, 'show'] for x in n]
    hide = lambda t, *n: [[t, x, 'hide'] for x in n]
    K, V = {'set': 'kitchen'}, {'set': 'tavern'}
    ev = [
        [0, '@seated', 'pose', 'table', .01], [0, 'C', 'face', 'disgust', 'wavy'], [0, 'C', 'look_at', 0, 18, 0, .01], [0, 'W', 'pose', 'nervous', .01], [0, 'W', 'face', 'worried', 'small'],
        [.2, 'C', 'pose', 'shove', .2], [.28, 'p1', 'move', 0, -.22, .705, .2, .06], [.7, 'C', 'pose', 'slam_up', .32], [1.06, 'C', 'pose', 'slam', .1], [1.06, 'C', 'face', 'rage', 'frown'], [1.14, 'p1', 'hop', .06, .24],
        [2, '@diners', 'face_to', 0, 1, .28, {'stagger': .08}], [2, '@diners', 'face', 'wide', 'o', {'stagger': .08}], [3, 'C', 'pose', 'point', .2], [3, 'C', 'look_at', 38, 2, 0, .2],
        [4.6, 'C', 'look_at', 0, 3, 0, .2], [5, 'C', 'pose', 'jab_back~', .2], [5.3, 'C', 'pose', 'jab~', .13], [6.5, 'C', 'pose', 'crossed', .3], [7, 'W', 'nod', 2],
        [8, 'W', 'warp', 2.12, 1.75, 163], [8, 'W', 'pose', 'carry', .02], *show(8, 'wp'), [8.02, 'W', 'walk', 2.86, 4.35, 1.6, 7, False], *hide(9.9, 'wp', 'p1', 'f1'),
        [10, 'G', 'pose', 'work', .02], [10, 'G', 'look_at', 0, 18, 0, .02], [10, 'W', 'warp', -2.62, 3.5, 24, K], [10.05, 'W', 'walk', -1.42, 1.02, 1.6, 7, True], [12, 'W', 'pose', 'nervous', .3], [12.6, 'G', 'look_at', -30, 4, 0, .3],
        [14, 'G', 'face', 'confused', 'neutral'], [16, 'G', 'face', 'narrow', 'grim'], [16, 'G', 'look_at', 0, 8, 0, .4], [18, 'G', 'face', 'angry', 'evil'], [18, 'G', 'pose', 'hero', .4], [18, 'light:kitchen.fire', 'power', 70, .6],
        *show(20, 'knife'), [20, 'G', 'look_at', 0, 20, 0, .2], [20, 'G', 'chop', 23, 3], [23, 'G', 'chop', 26, 6, .55], *hide(26, 'knife'), *show(26, 'kp', 'kf'), [26, 'kf', 'reveal', 26.2, 28.6], [26, 'G', 'pose', 'sprinkle', .3], [26, 'G', 'face', 'smug', 'grin'],
        [30, 'G', 'pose', 'crossed', .3], [30, 'light:kitchen.fire', 'power', 26, .5],
        [33, 'W', 'warp', 2.86, 4.4, -16, V], [33, 'W', 'pose', 'carry', .02], [33, 'W', 'look_at', 0, 0, 0, .02], *show(33, 'wp', 'wf'), [33.02, 'W', 'walk', 2.05, 1.7, 1.9, 8, False], *hide(35, 'wp', 'wf'), *show(35, 'p3', 'p3f'), [35, 'W', 'warp', 1.2, .55, -58], [35, 'W', 'pose', 'nervous', .02],
        [35, 'C', 'pose', 'table', .02], [35, 'C', 'look_at', 0, 20, 0, .02], [35, 'C', 'face', 'suspicious', 'grim'], [37, 'C', 'pose', 'lean_in', .4], [38.4, 'C', 'pose', 'reach', .25], [39, 'C', 'pose', 'bite', .7, 0], [40, 'C', 'face', 'blink', 'chew1'], [40.2, 'C', 'pose', 'table', .4],
        [40.3, 'C', 'chew', 41.6], [41.6, 'C', 'face', 'awe', 'small'], [41.6, 'C', 'look_at', 0, -4, 0, .2],
        [44, 'C', 'stand', .28], [44, 'C', 'pose', 'joy', .28, .16], [44, 'C', 'face', 'happy', 'joy'], [45, 'C', 'pose', 'joy2', .25], [46, 'C', 'pose', 'joy', .25],
        [47, '@diners', 'stand', .24, {'stagger': .06}], [47, '@diners', 'turn', 0, .3, {'stagger': .06}], [47, '@diners', 'look_at', 0, -4, 0, .25], [47.1, '@diners', 'face', 'happy', 'joy', {'stagger': .06}], [47.2, '@diners', 'pose', 'order', .22, {'stagger': .09}], [48.6, '@diners', 'cheer', 51.9, 2.4, .09], [48.6, 'C', 'cheer', 51.9, 2.4, .09],
        [52, 'G', 'pose', 'shock', .02], [52, 'G', 'face', 'wide', 'gasp'], *show(52, *[f'g{i}{s}' for i in range(4) for s in ('', 'f')]), *hide(52, 'kp', 'kf', 'board', 'salt'), [53.4, 'G', 'pose', 'droop', .4], [53.6, 'G', 'face', 'deadpan', 'neutral'], [53.6, 'G', 'look_at', 0, 2, 0, .2],
        [55.5, 'T', 'pose', 'bag', .01], [55.5, 'T', 'face', 'happy', 'smile'], [57.4, 'T', 'look_at', 0, 22, 0, .3], [58.4, 'T', 'look_at', 0, 1, 0, .25], [58.5, 'T', 'face', 'deadpan', 'neutral']]
    cam = lambda n, t0, t1, s, a0, l0, f0, a1, l1, f1, **k: dict(name=n, t=[t0, t1], set=s, fstop=k.pop('fstop', 3.4), cam=[[t0, a0, l0, f0], [t1, a1, l1, f1]], **k)
    shots = [
        cam('hook', 0, .6, 'tavern', [.24, -1.2, 1.2], [.02, .02, .84], 34, [.2, -1.3, 1.16], [.02, 0, .88], 36), cam('reject', .6, 2, 'tavern', [.12, -1.5, 1.34], [0, .9, 1.35], 45, [.08, -1.62, 1.36], [0, .9, 1.4], 44, shake=[[1.12, .035]]),
        cam('room', 2, 4.6, 'tavern', [.4, -2.8, 1.8], [.5, 1, 1.2], 48, [.52, -3.9, 2.08], [.62, 1, 1.12], 49, fstop=5), cam('rage', 4.6, 8, 'tavern', [-.34, -1.55, 1.42], [-.02, .9, 1.34], 44, [-.16, -1.25, 1.46], [-.04, .9, 1.4], 43),
        cam('exit', 8, 10, 'tavern', [3, 4.95, 1.72], [2.16, 1.9, 1.3], 44, [3.25, 6.2, 1.72], [2.88, 4.2, 1.36], 46, fstop=4), cam('kitchen', 10, 14, 'kitchen', [.75, -3.55, 2.15], [.05, .9, 1.2], 50, [-.3, -2.55, 1.92], [-.52, .9, 1.26], 46, fstop=5.6),
        cam('chef', 14, 18, 'kitchen', [.1, -1.7, 1.64], [0, .9, 1.58], 42, [0, -.7, 1.7], [0, .9, 1.7], 36), cam('vow', 18, 20, 'kitchen', [.2, -1.35, 1.12], [-.18, .9, 1.8], 54, [.12, -1.15, 1.1], [-.2, .9, 1.9], 54),
        cam('work', 20, 23, 'kitchen', [.62, -1.45, 1.8], [-.02, .35, 1.18], 44, [.3, -1.18, 1.68], [-.06, .28, 1.14], 42), cam('work 2', 23, 26, 'kitchen', [-.95, -1.5, 1.6], [0, .5, 1.3], 46, [-.6, -1.4, 1.7], [0, .5, 1.3], 45),
        cam('creation', 26, 30, 'kitchen', [-.3, -1.6, 1.3], [0, .05, 1.2], 42, [.25, -1.35, 1.24], [0, .05, 1.16], 39, fstop=2.6), cam('smug', 30, 33, 'kitchen', [.4, -1.8, 1.5], [0, .85, 1.4], 45, [.2, -1.5, 1.55], [0, .85, 1.5], 43),
        cam('delivery', 33, 35, 'tavern', [2.25, 1.3, 1.72], [2.78, 4.2, 1.35], 46, [1.45, -1.15, 1.76], [1.95, 1.5, 1.3], 46, fstop=4), cam('overhead', 35, 36.6, 'tavern', [0, -.62, 2.45], [0, .02, .8], 38, [0, -.52, 2.02], [0, 0, .82], 36, fstop=4),
        cam('suspicion', 36.6, 39, 'tavern', [.3, -1.55, 1.42], [0, .8, 1.28], 45, [.2, -1.32, 1.44], [-.04, .8, 1.34], 44), cam('bite', 39, 41.4, 'tavern', [.22, -1.05, 1.56], [-.06, .8, 1.52], 42, [.08, -.7, 1.6], [-.02, .8, 1.56], 38, shake=[[40, .014]]),
        cam('awe', 41.4, 44, 'tavern', [0, -.6, 1.62], [0, .95, 1.6], 38, [0, -.25, 1.62], [0, .95, 1.62], 36), cam('joy', 44, 47, 'tavern', [.05, -1.95, 1.22], [0, .95, 1.52], 54, [0, -2.5, 1.2], [0, .95, 1.6], 54, fstop=4.5),
        cam('crowd', 47, 52, 'tavern', [-.1, -2.55, 2.95], [-.1, 2.1, 1.05], 58, [.1, -3.05, 3.45], [.05, 2.1, .95], 58, fstop=9), cam('overwhelmed', 52, 53.6, 'kitchen', [-.35, -2.7, 1.75], [0, .9, 1.35], 52, [.05, -3.4, 2], [0, .9, 1.35], 54, fstop=7),
        cam('regret', 53.6, 55.5, 'kitchen', [.05, -1.65, 1.82], [0, .85, 1.66], 47, [.02, -1.3, 1.84], [0, .85, 1.68], 45), cam('today', 55.5, 58.4, 'store', [0, -1.9, 1.2], [0, -.8, 1.15], 50, [.44, -3.2, 1.71], [0, 0, 1.3], 50, fstop=5),
        cam('punchline', 58.4, 60, 'store', [.14, -2.2, 1.9], [0, 0, 1.7], 44, [.06, -1.8, 1.92], [0, 0, 1.76], 42)]
    fxs = [f for f in src['fx'] if f[0] == 'motes'] + [['burst', {'set': 'tavern', 'at': [0, .9, 1.6], 't': 44.1, 'n': 34, 'speed': 2.2, 'size': .07, 'up': 1.2, 'grav': .9, 'color': [1, .7, .22], 'power': 4, 'd': 1.}],
           ['steam', {'set': 'kitchen', 'at': [1.88, 0, 1.05], 't0': 10, 't1': 33, 'rate': 3}], ['salt', {'set': 'kitchen', 'at': [0, -.05, 1.8], 't0': 26.6, 't1': 29, 'n': 160}], ['burst', {'set': 'tavern', 'at': [-.05, .6, 1.58], 't': 40, 'n': 16, 'speed': 1., 'size': .03, 'up': .9, 'grav': 3, 'color': [1, .62, .1], 'solid': True}]]
    scene = dict(title=f'{N.title()}: The Origin', exposure=0., **{k: src[k] for k in ('sets', 'looks', 'cast', 'groups', 'voices')}, props=props, events=sorted(ev, key=lambda e: e[0]), fx=fxs, shots=shots)
    be = 'are' if N.endswith('s') else 'is'
    say = [(1, 4.4, 'N', f'They say {N} {"were" if be == "are" else "was"} born from one terrible review.'), (4.7, 6.9, 'C', f'You call THIS {N}?!'), (7, 8, 'W', 'Right away, sir!'), (12, 13.9, 'W', 'He hates it, chef.'), (14.2, 15.4, 'G', 'He hates it?'),
           (16, 17.9, 'N', 'So the chef made a promise.'), (18, 19.9, 'G', "I'll make it PERFECT!"), (20.4, 24, 'N', f'All night long, {doing} and tasting, again and again.'), (30, 32.4, 'G', "Let's see him complain now!"), (37, 38.4, 'C', 'What is THIS?'), (42.4, 43.6, 'C', 'Oh. My. God.'),
           (44, 46, 'C', 'THIS IS AMAZING!'), (47.2, 48.4, 'D', 'I want one too!'), (49, 51.6, 'N', 'By morning, the whole town wanted it.'), (53.7, 55.2, 'G', 'What have I done?'), (55.8, 57.9, 'N', f'And today, {N} {be} everywhere.'), (58.5, 59.9, 'T', 'Still a terrible review.')]
    beats = [next(f'{s["name"]}: ' for s in shots if s['t'][0] <= t + .01 < s['t'][1]) + (', '.join(sorted({f'{e[1]} {e[2]}' for e in ev if t <= e[0] < t + 1})) or 'hold and camera move') for t in range(60)]
    tl = dict(id=eid, duration=60, fps=30, timeline=[dict(second=i, action=b) for i, b in enumerate(beats)], dialogue=[dict(start=s, end=e, speaker=w, text=x) for s, e, w, x in say],
              shots=[[*s['t'], s['name']] for s in shots], effects=[[.28, 'scrape'], [1.12, 'slam'], [2, 'gasp'], [5.3, 'whoosh'], *[[8.1 + i * .23, 'step'] for i in range(7)], [10, 'fry', .3], [18, 'hit'], *[[round(20 + (i + .8) / 3, 2), 'chop'] for i in range(9)],
              *[[round(23 + (i + .8) / 6, 2), 'chop', .7] for i in range(18)], [26.6, 'salt'], [35, 'clink'], [40, 'crunch', 1.6], [44, 'cheer', .5], [47.2, 'cheer'], [49.6, 'cheer'], [52, 'gasp'], [55.5, 'whoosh'], [59.7, 'hit']],
              music=[[0, 16, 'comic', .9], [16, 33, 'suspense', 1.], [33, 39.8, 'anticipation', .8], [44, 55.4, 'triumph', 1.], [55.5, 59.6, 'modern', .95]],
              titles=[[2.2, 4.4, 'According to legend' + (f'\\N{a.place}, {a.year}' if a.place and a.year else f'\\N{a.place or a.year}' if a.place or a.year else '')]],
              captions=dict(font='Anton', size=92, margin_v=430, red=['TERRIBLE', 'HATES', 'THIS', 'DONE'], cyan=['PERFECT!', 'AMAZING', *[w.upper() for w in N.split()]]), stills=[.5, 19, 40, 59])
    out.mkdir(parents=True, exist_ok=True)
    (out / 'scene.json').write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'SPEC.md').write_text(f'# EPISODE - {N.upper()}\nGenerated by scripts/new_episode.py (food builder `{kind}`). Read SERIES_STYLE.md first.\n\nSTATUS: first-draft story. Before publishing: research the real origin, replace the generic dialogue, '
                                 f'keep the "According to legend" label unless verified, and review check frames.\n\nEdit timeline.json (dialogue, music, SFX, captions) and scene.json (cast, props, events, cameras); the engine needs no changes.\n', encoding='utf-8')
    print(f'Created {out}\nNext: python scripts/pipeline.py audio --episode {eid}  ->  build  ->  smoke  ->  preview')


if __name__ == '__main__':
    main()
