"""Validate rendered PNG frames and gather them from parallel jobs. Standard library only."""
import collections, hashlib, json, os, re, struct, sys, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
REPAIR_MAX = 180          # more invalid frames than this counts as a full render and needs approval
NAME = re.compile(r'frame_(\d{4})\.png$')


def check_png(path, size):
    """'' when every chunk, checksum and pixel row is intact and the size is right, otherwise the reason."""
    b = Path(path).read_bytes()
    if b[:8] != b'\x89PNG\r\n\x1a\n':
        return 'corrupt: not a PNG'
    pos, head, data, end = 8, None, [], False
    while pos + 12 <= len(b):
        n, kind = struct.unpack('>I4s', b[pos:pos + 8])
        body = b[pos + 8:pos + 8 + n]
        if len(body) < n or b[pos + 8 + n:pos + 12 + n] != struct.pack('>I', zlib.crc32(kind + body)):
            return f'corrupt: bad {kind.decode("latin1")} chunk'
        if kind == b'IHDR':
            head = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT':
            data.append(body)
        elif kind == b'IEND':
            end = True
            break
        pos += 12 + n
    if not head or not end:
        return 'corrupt: truncated'
    w, h, bits, colour, _, _, lace = head
    if (w, h) != tuple(size):
        return f'size: {w}x{h}, expected {size[0]}x{size[1]}'
    try:
        raw = len(zlib.decompress(b''.join(data)))
    except zlib.error:
        return 'corrupt: pixel data'
    if not lace and raw != h * (1 + (w * CHANNELS.get(colour, 0) * bits + 7) // 8):
        return 'corrupt: missing pixel rows'
    return ''


def validate(folder, total, size):
    """{frame: reason} for each missing, corrupt, wrongly sized or duplicated frame.

    Cycles noise is seeded per frame, so two byte-identical frames mean a copied file. Which one is wrong is unknown: all are listed.
    """
    paths = {i: Path(folder) / f'frame_{i:04d}.png' for i in range(1, total + 1)}

    def one(i):
        p = paths[i]
        if not p.is_file():
            return i, 'missing', None
        return i, check_png(p, size), hashlib.sha256(p.read_bytes()).hexdigest()

    with ThreadPoolExecutor(os.cpu_count()) as ex:
        rows = list(ex.map(one, paths))
    bad, same = {i: r for i, r, _ in rows if r}, collections.defaultdict(list)
    for i, r, h in rows:
        if not r:
            same[h].append(i)
    for g in same.values():
        if len(g) > 1:
            bad.update({i: f'duplicate: identical to frame {next(k for k in g if k != i)}' for i in g})
    return dict(sorted(bad.items()))


def gone_black(a, b, limit=.02):
    """Do two equally small RGB thumbnails of one frame disagree about what is black? Catches surfaces that lose their shading."""
    n = len(a) // 3
    dark = lambda x, y: x < 25 and y > 90
    return sum(1 for i in range(0, 3 * n, 3) for x, y in [(max(a[i:i + 3]), max(b[i:i + 3]))] if dark(x, y) or dark(y, x)) > limit * n


def collect(source, folder, size):
    """Move frames from any sub-folders of source into one folder. A later folder (sorted by name) only replaces an invalid copy."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    kept, clashes = set(), []
    for p in sorted(Path(source).rglob('frame_*.png')):
        if not NAME.search(p.name):
            continue
        out = folder / p.name
        if out.exists():
            if p.name in kept:
                clashes.append(p.name)
            if not check_png(out, size) or check_png(p, size):
                continue
        os.replace(p, out)
        kept.add(p.name)
    return clashes


def ranges(ids):
    """[1,2,3,7] -> '1-3,7' (the format engine/render.py reads)."""
    out = []
    for i in sorted(ids):
        if out and out[-1][1] == i - 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return ','.join(f'{a}-{b}' if b > a else str(a) for a, b in out)


def expand(text):
    return [i for part in text.split(',') if part for a, _, b in [part.partition('-')] for i in range(int(a), int(b or a) + 1)]


def split(ids, n):
    """Even contiguous parts for parallel jobs."""
    ids = sorted(ids)
    n = min(n, len(ids))
    return [ranges(ids[k * len(ids) // n:(k + 1) * len(ids) // n]) for k in range(n)]


def windows(spec, duration):
    """'0-5,28-33' -> [(0, 5), (28, 33)]: whole seconds, in order, inside the episode, not overlapping."""
    out = [tuple(int(x) for x in w.split('-')) for w in spec.split(',')]
    if any(len(w) != 2 or not 0 <= w[0] < w[1] <= duration for w in out) or any(a[1] > b[0] for a, b in zip(out, out[1:])):
        raise ValueError(f'Bad time windows: {spec}')
    return out


def longest_run(ids):
    best = cur = []
    for i in sorted(ids):
        cur = cur + [i] if cur and cur[-1] == i - 1 else [i]
        best = max(best, cur, key=len)
    return best


if __name__ == '__main__':          # frames.py parts REPORT [--sample]: job list for the recovery workflow
    rep = json.loads(Path(sys.argv[2]).read_text())
    ids = [] if '--sample' in sys.argv else expand(rep['frames'])
    if len(ids) > REPAIR_MAX:
        sys.exit(f'{len(ids)} of {rep["total"]} frames are missing or damaged, above the repair limit of {REPAIR_MAX}. Is the render finished?')
    print('parts=' + json.dumps(split(ids, 8)))
