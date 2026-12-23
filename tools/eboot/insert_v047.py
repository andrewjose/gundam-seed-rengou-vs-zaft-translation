#!/usr/bin/env python3
"""Stage 4 of the EBOOT build (v0.4.7), on top of the v0.4.6 EBOOT (MD5 d8de64db99dae4ad07e8cae7bbf56bd2):
  strings   the four comments that are a lone full-width ellipsis (drawn as a stray "c" by the ASCII-only VWF drawer) -> "...";
            tutorial "Shoot" -> "Shot"
  keyboard  pilot-name keyboard (translations/keyboard.json): 80-key code table (12 letter columns from the right, then 4 side
            columns from the right, each top to bottom), 13 symbols in the glyph look-up page and the three width tables,
            cursor starts on A (top left), the two hard-coded dead keys are live, kana voicing look-up blanked
            (the two voicing keys can then never be reached). Goes with fixes7.py; leave both out with --no-keyboard.
Every write is checked against the sha1 of the bytes it replaces.
usage: insert_v047.py <v046.elf> <out.elf> [--no-keyboard]"""
import os, sys, json, struct, argparse
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from gseed import paths as P
from gseed.hashing import sha1, apply
GRID = "ABCDEFGHIJ" "KLMNOPQRST" "UVWXYZabcd" "efghij*k*l" "mnopqrstuv" "wxyz.-'!?"
SJ = {'.': 0x8144, '-': 0x817C, "'": 0x8166, '!': 0x8149, '?': 0x8148, ',': 0x8143, '&': 0x8195, '+': 0x817B, '/': 0x815E,
      '=': 0x8181, '(': 0x8169, ')': 0x816A, ':': 0x8146, ';': 0x8147, '@': 0x8197, '#': 0x8194, '%': 0x8193, '~': 0x8160}

def sj(ch):
    if ch.isdigit(): v = 0x824F + int(ch)
    elif ch.isupper(): v = 0x8260 + ord(ch) - 65
    elif ch.islower(): v = 0x8281 + ord(ch) - 97
    else: v = SJ[ch]
    return struct.pack('>H', v)

def text(off, n, s, h):
    e = s.encode('ascii'); assert len(e) < n
    return dict(file_off=off, orig_sha1=h, new_hex=(e + b'\0' * (n - len(e))).hex())

def strings():
    return [text(0x2A18DC, 4, '...', '@S0'), text(0x2A4950, 20, 'Press Shot to fire!', '@S1'),
            text(0x29F79C, 42, 'Press Shot+Melee+Jump together to Awaken!', '@S2')]

def keyboard():
    kb = json.load(open(os.path.join(P.ROOT, 'translations', 'keyboard.json'))); L, S = kb['letters'], kb['side']
    keys = [L[r][11 - c] for c in range(12) for r in range(5)] + [S[r][3 - c] for c in range(4) for r in range(5)]
    assert len(set(keys)) == 80
    runs = [dict(file_off=0x2A6B90, orig_sha1='@K0', new_hex=b''.join(map(sj, keys)).hex()),
            dict(file_off=0x2A6B30, orig_sha1='@K1', new_hex='ff' * 94)]            # voiceable-kana list -> matches nothing
    idx = {ch: r * 15 + c for ch, (r, c) in kb['symbol_cells'].items()}
    for ch, i in idx.items(): runs.append(dict(file_off=0x2AD2E8 + 2 * i, orig_sha1='@P%d' % i, new_hex=sj(ch).hex()))
    for g, t in (('G1', 0x1D2C10), ('G2', 0x1D2C78), ('T18', 0x1D2CE0)):
        for ch, i in idx.items(): runs.append(dict(file_off=t + i, orig_sha1='@W%s%d' % (g, i), new_hex='%02x' % kb['width_units'][g][ch]))
    f = lambda va: va - 0x08804000 + 0x54; w = lambda x: struct.pack('<I', x).hex()
    runs += [dict(file_off=f(0x0898AECC), orig_sha1='@C0', new_hex=w(0x2406000B)),   # move a2,zero -> li a2,11 (start column = left)
             dict(file_off=f(0x0898AF30), orig_sha1='@C1', new_hex=w(0x2406000B)),
             dict(file_off=f(0x0898CC38), orig_sha1='@C2', new_hex=w(0x1000000B))]   # bne v1,v0 -> b: keys (7,1) and (7,3) selectable
    return runs

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--no-keyboard', action='store_true')
    ap.add_argument('--pin', action='store_true', help='maintainer: (re)write patches/eboot_v047_sha1.json from the input'); a = ap.parse_args()
    b = bytearray(open(a.inp, 'rb').read()); n0 = len(b); runs = strings() + ([] if a.no_keyboard else keyboard())
    pin = os.path.join(P.ROOT, 'patches', 'eboot_v047_sha1.json')
    if a.pin: json.dump({r['orig_sha1']: sha1(b[r['file_off']:r['file_off'] + len(r['new_hex']) // 2]) for r in strings() + keyboard()}, open(pin, 'w'), indent=1)
    H = json.load(open(pin))
    for r in runs: r['orig_sha1'] = H[r['orig_sha1']]
    apply(b, runs, 'v0.4.7'); assert len(b) == n0 and b[0x1D25B8:0x1D25BC] == b'AFS\0'
    open(a.out, 'wb').write(b); print('v0.4.7: %d runs -> %s (sha1 %s)' % (len(runs), a.out, sha1(b)))
