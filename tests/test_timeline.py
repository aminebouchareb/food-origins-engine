"""Data tests for every episode folder: no Blender needed."""
import ast, json, re, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EPS = [p for p in sorted((ROOT / 'episodes').iterdir()) if (p / 'scene.json').exists()]
load = lambda p, n: json.loads((p / n).read_text(encoding='utf-8'))


def verbs(cls, file):
    tree = ast.parse((ROOT / 'engine' / file).read_text(encoding='utf-8'))
    c = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
    return {f.name for f in c.body if isinstance(f, ast.FunctionDef) and not f.name.startswith('_')}


def table(file, name):
    """Literal keys of a module-level dict, read without importing bpy."""
    tree = ast.parse((ROOT / 'engine' / file).read_text(encoding='utf-8'))
    v = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == name)
    return {k.value for k in v.keys} if isinstance(v, ast.Dict) else {k.arg for k in v.keywords}


class Episodes(unittest.TestCase):
    def each(self):
        for p in EPS:
            with self.subTest(episode=p.name):
                yield load(p, 'timeline.json'), load(p, 'scene.json')

    def test_every_second_has_a_beat(self):
        for d, _ in self.each():
            self.assertEqual([r['second'] for r in d['timeline']], list(range(d['duration'])))
            self.assertTrue(all(r['action'].strip() for r in d['timeline']))

    def test_every_second_has_motion(self):
        """Each timeline second contains an authored event, effect or moving camera."""
        for d, s in self.each():
            for t in range(d['duration']):
                ev = any(t <= e[0] < t + 1 for e in s['events'])
                cam = any(x['t'][0] < t + 1 and x['t'][1] > t and x['cam'][0][1:] != x['cam'][-1][1:] for x in s['shots'])
                self.assertTrue(ev or cam, f'second {t} is static')

    def test_shots_contiguous_and_synced(self):
        for d, s in self.each():
            sh = s['shots']
            self.assertEqual((sh[0]['t'][0], sh[-1]['t'][1]), (0, d['duration']))
            for a, b in zip(sh, sh[1:]):
                self.assertEqual(a['t'][1], b['t'][0], b['name'])
            for x in sh:
                ks = [k[0] for k in x['cam']]
                self.assertEqual(ks, sorted(set(ks)))
                self.assertEqual((ks[0], ks[-1]), tuple(x['t']), x['name'])
                self.assertTrue(all(20 <= k[3] <= 70 for k in x['cam']))
                self.assertIn(x['set'], s['sets'])
            self.assertEqual(d['shots'], [[*x['t'], x['name']] for x in sh], 'timeline.json shots differ from scene.json')

    def test_events_resolve(self):
        A, P = verbs('Actor', 'characters.py'), verbs('Prop', 'director.py')
        poses, eyes, mouths = table('characters.py', 'POSES'), table('faces.py', 'EYES'), table('faces.py', 'MOUTHS')
        for d, s in self.each():
            for e in s['events']:
                t, who, verb = e[:3]
                self.assertTrue(0 <= t <= d['duration'], e)
                if who.startswith('light:'):
                    self.assertIn(verb, ('power', 'color')); self.assertIn(who[6:].split('.')[0], s['sets']); continue
                if '+' in who:                     # several props share one verb
                    self.assertTrue(all(w in s['props'] for w in who.split('+')), e); self.assertIn(verb, P, e); continue
                actor = who[1:] in s['groups'] if who[0] == '@' else who in s['cast']
                self.assertTrue(actor or who in s['props'], e)
                self.assertIn(verb, A if actor else P, e)
                if verb == 'pose': self.assertIn(e[3].rstrip('~'), poses, e)
                if verb == 'face': self.assertIn(e[3], eyes, e); self.assertIn(e[4], mouths, e)

    def test_props_resolve(self):
        kinds = table('director.py', 'BUILD')
        for _, s in self.each():
            seen = set()
            for n, p in s['props'].items():
                self.assertIn(p['kind'], kinds)
                r = p['in']
                self.assertTrue(r in s['sets'] or r in seen or r.split('.')[0] in s['cast'], (n, r)); seen.add(n)

    def test_dialogue(self):
        for d, _ in self.each():
            last = 0
            for q in d['dialogue']:
                self.assertGreaterEqual(q['start'], last); self.assertGreater(q['end'], q['start']); self.assertLessEqual(q['end'], d['duration']); last = q['end']

    def test_sound(self):
        src = (ROOT / 'scripts' / 'sound.py').read_text(encoding='utf-8')
        kinds = set(re.findall(r"kind == '(\w+)'", src))
        for d, _ in self.each():
            for e in d['effects']:
                self.assertTrue(0 <= e[0] < d['duration']); self.assertIn(e[1], kinds)
            for a, b, name, g in d['music']:
                self.assertLess(a, b); self.assertIn(f'def {name}(b, t0, t1, sr)', src)

    def test_legend_label(self):
        d = load(ROOT / 'episodes' / 'potato_chips', 'timeline.json')
        self.assertTrue(any('legend' in t[2].lower() for t in d['titles']))

    def test_full_render_needs_approval(self):
        r = subprocess.run([sys.executable, ROOT / 'scripts' / 'pipeline.py', 'render', '--quality', 'final'], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0); self.assertIn('--allow-full', r.stderr)


class ForbiddenCrunch(unittest.TestCase):
    """Story rules of the approved screenplay that a later edit must not break by accident."""
    def setUp(self):
        self.t, self.s = load(ROOT / 'episodes/potato_chips_v2', 'timeline.json'), load(ROOT / 'episodes/potato_chips_v2', 'scene.json')

    def test_dialogue_is_verbatim(self):
        want = ["Whatever happens, don't let him eat with his fingers.", 'Why?', 'Is this a potato or a piece of furniture?', 'Thinner.', 'Or find yourself another job.',
                'As you wish.', "That's practically paper!", 'Perfect.', 'Oh no...', 'EVERYBODY!', 'PUT YOUR FORKS DOWN!', 'I WANT FIFTY MORE!', 'What have I created?',
                'He tried to make a potato impossible to eat.', 'Instead, he made it almost impossible to stop.']
        self.assertEqual([q['text'] for q in self.t['dialogue']], want)

    def test_cuts_are_on_whole_frames(self):       # otherwise the next shot overwrites the last camera key and the camera flies off
        for a, b, n in self.t['shots']:
            self.assertAlmostEqual(b * 30, round(b * 30), places=1, msg=n)

    def test_silences_stay_silent(self):
        for a, b in self.t['silences']:
            for m in self.t['music']:
                self.assertFalse(m[0] < b and m[1] > a, (a, b, m))
            for q in self.t['dialogue']:
                self.assertFalse(q['start'] < b and q['end'] > a, (a, b, q))
            for x in self.t['effects']:
                self.assertFalse(a <= x[0] < b, (a, b, x))

    def test_finished_chips_stay_secret(self):
        for e in self.s['events']:
            if e[2] == 'show' and e[0] < self.t['reveal'] - .01:
                for w in e[1].split('+'):
                    p = self.s['props'][w]
                    self.assertFalse(p['kind'] == 'chips' or (p.get('args') or {}).get('what') in ('chip', 'half', 'bitten', 'hero_chip'), e)
        for n, p in self.s['props'].items():
            if p['kind'] == 'chips':
                self.assertIs(p.get('on'), False, n)

    def test_no_music_no_text(self):              # the owner's decision: voices and sound effects only, clean picture
        self.assertEqual((self.t['music'], self.t['titles'], self.t['captions']), ([], [], {'show': False}))

    def test_blackouts(self):
        self.assertEqual([b for _, b in self.t['blackouts']], [4.0, 60.0])


if __name__ == '__main__':
    unittest.main()
