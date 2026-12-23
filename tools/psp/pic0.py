#!/usr/bin/env python3
"""English PSP_GAME/PIC0.PNG (the blurb the PSP home screen shows over the background picture) and its installation.
Drawn from scratch: 310x180 RGBA, white letters with a soft black edge like the original, transparent elsewhere.
usage: pic0.py make OUT.PNG
       pic0.py install IMAGE.ISO PIC0.PNG    (writes into the file's own sectors and updates the size in the directory record)"""
import os, sys, struct
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'core')))
from gseed import fonts
LINES = [(26, 'Charge through countless battlefields'), (45, 'with your comrades, Gundam!'),
         (75, 'Feel the high-speed, dynamic action'), (94, 'of a whole new dimension of battle!'),
         (113, 'Link up for team battles of up to 4!'), (132, 'Mission Mode is packed with solo play!')]
SLOT = 32768

def make(out):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    S = 4; W, H = 310, 180; f = ImageFont.truetype(fonts.path('rc700'), 17 * S)
    fill = Image.new('L', (W * S, H * S), 0); edge = Image.new('L', (W * S, H * S), 0)
    for y, t in LINES:
        x0, _, x1, _ = f.getbbox(t, anchor='ls'); assert x1 - x0 <= 288 * S, (t, (x1 - x0) / S)
        ImageDraw.Draw(fill).text((12 * S, (y + 14) * S), t, font=f, fill=255, anchor='ls')
        ImageDraw.Draw(edge).text((12 * S, (y + 14) * S), t, font=f, fill=255, anchor='ls', stroke_width=S + 2, stroke_fill=255)
    F = np.asarray(fill.resize((W, H), Image.BOX), np.float32) / 255; E = np.asarray(edge.resize((W, H), Image.BOX), np.float32) / 255
    a = np.maximum(F, E); c = np.where(a > 0, F / np.maximum(a, 1e-6), 0) * 255
    im = np.dstack([c, c, c, a * 255]).round().astype(np.uint8); im[im[..., 3] == 0] = 0
    Image.fromarray(im, 'RGBA').save(out, optimize=True); n = os.path.getsize(out); assert n <= SLOT; print(out, n, 'bytes')

def install(iso, png):
    import isoreloc
    d = open(png, 'rb').read(); assert d[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', d[16:24]) == (310, 180)
    r = isoreloc.find_records(iso, '/PSP_GAME'); off, ext, size = r['PIC0.PNG']
    nxt = min([e for n, (_, e, s) in r.items() if e > ext] + [ext + SLOT // 2048]); room = (nxt - ext) * 2048
    assert len(d) <= room, (len(d), room)
    with open(iso, 'r+b') as f:
        f.seek(ext * 2048); assert f.read(4) == b'\x89PNG', 'PIC0.PNG not where the directory says'
        f.seek(ext * 2048); f.write(d + b'\0' * (max(size, len(d)) - len(d)))
    isoreloc.set_record(iso, off, ext, len(d)); print('PIC0.PNG: %d bytes at sector %d (was %d)' % (len(d), ext, size))

if __name__ == '__main__':
    if sys.argv[1] == 'make': make(sys.argv[2])
    else: install(sys.argv[2], sys.argv[3])
