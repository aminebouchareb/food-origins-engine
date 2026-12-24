"""Tile rendered frames into a contact sheet: contact.py FRAMEDIR OUT.jpg [cols] [height] [frames...]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
d, out = Path(sys.argv[1]), sys.argv[2]
cols, h = int(sys.argv[3]) if len(sys.argv) > 3 else 6, int(sys.argv[4]) if len(sys.argv) > 4 else 480
fs = [d / f'frame_{int(x):04d}.png' for x in sys.argv[5:]] or sorted(d.glob('frame_*.png'))
ims = [(f, Image.open(f).convert('RGB')) for f in fs]
w = round(ims[0][1].width * h / ims[0][1].height)
sheet = Image.new('RGB', (cols * w, -(-len(ims) // cols) * h))
for i, (f, im) in enumerate(ims):
    im = im.resize((w, h)); n = int(f.stem[-4:])
    ImageDraw.Draw(im).text((4, 2), f'{(n - 1) / 30:.1f}s', fill='yellow', stroke_width=2, stroke_fill='black')
    sheet.paste(im, (i % cols * w, i // cols * h))
sheet.save(out, quality=88)
