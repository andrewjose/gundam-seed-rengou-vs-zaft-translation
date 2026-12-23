#!/usr/bin/env python3
"""Stage 5 of the EBOOT build (v0.4.8), on top of the v0.4.7 EBOOT (MD5 c0331d1f7f5bb7dbc74c8551646f6375):
  strings   memory-stick lines that continue the sentence of the line above now start in lower case
            ("Because sleep mode started, / Saving was canceled." -> "... / saving was canceled.")
  names     the shared system-font renderer 0x088D2330 draws full-width Latin (pilot and player names, 0xFF01-0xFF5E and the
            full-width space) with the ASCII glyphs and their proportional advance. Before, the pilot names on the versus
            loading screen were letter-spaced ("K i r a"). Hook: the `jal` to the character decoder at 0x088D23B0 goes to
            a 16-word stub in the CRI ADXT debug-message cave (file 0x1D3368, after item C).
  list      the same loading screen shrinks a suit name wider than 192 px, but measured it as 6 px per byte; the `jal strlen`
            at 0x088CDFDC now goes to VW_BLEN (item C, 0x089D723C), which returns the byte count of a Japanese string of the
            same width. "Gunner ZAKU Warrior (Lunamaria)" ran into the pilot name before.
Every write is checked against the sha1 of the bytes it replaces (patches/eboot_v048_sha1.json).
usage: insert_v048.py <v047.elf> <out.elf>"""
import os, sys, json, struct, argparse
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from gseed import paths as P
from gseed.hashing import sha1, apply

F = lambda va: va - 0x08804000 + 0x54
DECODER, SITE, STUB = 0x08979B1C, 0x088D23B0, 0x089D7314
LIST_SITE, STRLEN, VW_BLEN = 0x088CDFDC, 0x0880D70C, 0x089D723C
JAL = lambda t: 0x0C000000 | (t >> 2) & 0x3FFFFFF
LOWER = {0x21BC28: 'S', 0x21BCC4: 'D', 0x21BCF0: 'A', 0x21BE64: 'A', 0x21BF3C: 'A', 0x21C0C4: 'A', 0x21C104: 'A', 0x21C224: 'A',
         0x21C304: 'L', 0x21C498: 'S', 0x21BB58: 'S'}
# MIPS32 (Allegrex); registers t0, t1, v1 are free at the call site
CODE = [0x27BDFFF0,                              # addiu sp,sp,-16
        0xAFBF0000,                              # sw    ra,0(sp)         (not in the delay slot: jal has changed ra by then)
        0x0C000000 | (DECODER >> 2) & 0x3FFFFFF, # jal   decoder          -> v0 = UCS-2
        0x00000000,                              # nop
        0x8FBF0000,                              # lw    ra,0(sp)
        0x3403FF01,                              # ori   v1,zero,0xFF01
        0x00431823,                              # subu  v1,v0,v1
        0x2C63005E,                              # sltiu v1,v1,0x5E
        0x10600003,                              # beqz  v1,+3
        0x27BD0010,                              # addiu sp,sp,16
        0x3403FEE0,                              # ori   v1,zero,0xFEE0
        0x00431023,                              # subu  v0,v0,v1         full-width -> ASCII
        0x34090020,                              # ori   t1,zero,0x20
        0x38483000,                              # xori  t0,v0,0x3000
        0x03E00008,                              # jr    ra
        0x0128100A]                              # movz  v0,t1,t0         full-width space -> space

def runs():
    w = lambda *x: b''.join(struct.pack('<I', v) for v in x).hex()
    return [dict(file_off=o, orig_sha1='@L%x' % o, new_hex='%02x' % ord(c.lower())) for o, c in LOWER.items()] + [
        dict(file_off=F(STUB), orig_sha1='@STUB', new_hex=w(*CODE)),
        dict(file_off=F(SITE), orig_sha1='@SITE', new_hex=w(JAL(STUB))),
        dict(file_off=F(LIST_SITE), orig_sha1='@LIST', new_hex=w(JAL(VW_BLEN)))]

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--pin', action='store_true', help='maintainer: (re)write the hash file from the input'); a = ap.parse_args()
    b = bytearray(open(a.inp, 'rb').read()); n0 = len(b); R = runs()
    pin = os.path.join(P.ROOT, 'patches', 'eboot_v048_sha1.json')
    if a.pin:
        for o, c in LOWER.items(): assert b[o] == ord(c), hex(o)
        assert struct.unpack_from('<I', b, F(SITE))[0] == JAL(DECODER) and struct.unpack_from('<I', b, F(LIST_SITE))[0] == JAL(STRLEN)
        json.dump({r['orig_sha1']: sha1(b[r['file_off']:r['file_off'] + len(r['new_hex']) // 2]) for r in R}, open(pin, 'w'), indent=1)
    H = json.load(open(pin))
    for r in R: r['orig_sha1'] = H[r['orig_sha1']]
    assert F(STUB) + 4 * len(CODE) <= 0x1D33A8 and F(STUB) == 0x1D3368
    apply(b, R, 'v0.4.8'); assert len(b) == n0 and b[0x1D25B8:0x1D25BC] == b'AFS\0'
    open(a.out, 'wb').write(b); print('v0.4.8: %d runs -> %s (sha1 %s)' % (len(R), a.out, sha1(b)))
