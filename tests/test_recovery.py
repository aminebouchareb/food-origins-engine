"""Frame validation, gathering, repair lists and the ffprobe check, on tiny generated frames."""
import math, shutil, struct, sys, tempfile, unittest, wave, zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import frames as fr, pipeline as pl

SIZE = (32, 64)


def png(path, seed, size=SIZE):
    w, h = size
    raw = b''.join(b'\0' + bytes((seed * 7 + x + y * 3) % 256 for x in range(w * 3)) for y in range(h))
    chunk = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


class Frames(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def frame(self, i, sub='frames'):
        return self.d / sub / f'frame_{i:04d}.png'

    def test_finds_every_kind_of_bad_frame(self):
        for i in range(1, 11):
            png(self.frame(i), i)
        self.assertEqual(fr.validate(self.d / 'frames', 10, SIZE), {})
        self.frame(2).unlink()
        self.frame(3).write_bytes(self.frame(3).read_bytes()[:-30])                       # truncated
        b = bytearray(self.frame(4).read_bytes()); b[60] ^= 255; self.frame(4).write_bytes(b)   # flipped byte
        png(self.frame(5), 5, (16, 64))
        shutil.copy(self.frame(7), self.frame(8))
        self.frame(9).write_bytes(b'')
        bad = fr.validate(self.d / 'frames', 10, SIZE)
        self.assertEqual({i: r.split(':')[0] for i, r in bad.items()},
                         {2: 'missing', 3: 'corrupt', 4: 'corrupt', 5: 'size', 7: 'duplicate', 8: 'duplicate', 9: 'corrupt'})
        self.assertEqual(fr.ranges(bad), '2-5,7-9')

    def test_gathering_prefers_a_valid_copy(self):
        png(self.frame(1, 'in/a'), 1)
        self.frame(2, 'in/a').write_bytes(b'broken')
        png(self.frame(2, 'in/b'), 2)
        self.frame(1, 'in/b').write_bytes(b'broken')
        self.assertEqual(len(fr.collect(self.d / 'in', self.d / 'frames', SIZE)), 2)
        self.assertEqual(fr.validate(self.d / 'frames', 2, SIZE), {})

    def test_spots_surfaces_that_went_black(self):
        good = bytes([200, 180, 140]) * 1000
        self.assertFalse(fr.gone_black(good, bytes([190, 185, 150]) * 1000))
        self.assertFalse(fr.gone_black(bytes(30) + good[30:], good))                       # 1 %: noise
        self.assertTrue(fr.gone_black(bytes(150) + good[150:], good))                      # 5 %
        self.assertTrue(fr.gone_black(good, bytes(150) + good[150:]))

    def test_black_frames_are_rendered_again_or_removed(self):
        """Fake Blender: frame 3 is black once, frame 5 always."""
        good, black, calls = bytes([200, 180, 140]) * 1000, bytes(3000), {}

        def run(cmd, **k):
            ids, out = fr.expand(cmd[cmd.index('--frames') + 1]), Path(cmd[cmd.index('--out') + 1])
            out.mkdir(parents=True, exist_ok=True)
            for i in ids:
                calls[out.name, i] = c = calls.get((out.name, i), 0) + 1
                (out / f'frame_{i:04d}.png').write_bytes(black if out.name == 'frames' and (i == 5 or i == 3 and c == 1) else good)
        thumbs = lambda folder, ids: {i: (folder / f'frame_{i:04d}.png').read_bytes() for i in ids}
        ep = self.d / 'episodes' / 'x'; ep.mkdir(parents=True)
        (ep / 'timeline.json').write_text('{"fps": 1, "duration": 6}')
        (self.d / 'output/x/final').mkdir(parents=True); (self.d / 'output/x/final/episode.blend').touch()
        argv = ['p', 'render', '--episode', 'x', '--quality', 'final', '--allow-full']
        with mock.patch.multiple(pl, ROOT=self.d, run=run, thumbs=thumbs), mock.patch.object(sys, 'argv', argv):
            with self.assertRaisesRegex(RuntimeError, 'Frames 5 '):
                pl.main()
        self.assertEqual({p.name[6:10] for p in (self.d / 'output/x/final/frames').iterdir()}, {'0001', '0002', '0003', '0004', '0006'})
        self.assertEqual([calls['frames', i] for i in range(1, 7)], [1, 1, 2, 1, 3, 1])

    def test_repair_lists(self):
        self.assertEqual(fr.split([5, 6, 7, 20], 2), ['5-6', '7,20'])
        self.assertEqual(fr.split([], 8), [])
        self.assertEqual(fr.longest_run([1, 2, 5, 6, 7, 9]), [5, 6, 7])

    @unittest.skipUnless(shutil.which(pl.FF) and shutil.which(pl.FP), 'needs ffmpeg and ffprobe')
    def test_encode_is_checked_with_ffprobe(self):
        for i in range(1, 13):
            png(self.frame(i), i, (90, 160))
        with wave.open(str(self.d / 'audio.wav'), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b''.join(struct.pack('<hh', *[int(9000 * math.sin(k * .06))] * 2) for k in range(48000)))
        i = pl.encode(self.d, self.d / 'frames', 'x.mp4', 30, 4, 9, False, 20, 160, 99)
        pl.expect(i, (90, 160), 9, 30)
        for wrong in (((90, 162), 9, 30), ((90, 160), 10, 30), ((90, 160), 9, 25)):
            with self.assertRaises(RuntimeError):
                pl.expect(i, *wrong)
        cut = self.d / 'cut.mp4'
        cut.write_bytes((self.d / 'x.mp4').read_bytes()[:1500])
        with self.assertRaises(Exception):
            pl.probe(cut)


if __name__ == '__main__':
    unittest.main()
