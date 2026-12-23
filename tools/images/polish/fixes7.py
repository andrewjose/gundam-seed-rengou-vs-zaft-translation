#!/usr/bin/env python3
"""v0.4.7 polish, round 7 -> subs_r7/, afs_out_r7/ (each entry built on the newest of afs_out_r6 .. afs_out / X_DATA_base).

names    the nine pilot-name glyph sheets: every leftover kanji cell and the two voicing marks are cleared; 13 symbols
         (& + / = ( ) : ; @ # % ~ ,) take cells (row 0-3, col 10-13). Keyboard sheets 11_1 pic1 / 130_1 pic0 get the digits
         in row 6, where the other sheets have them (was "ABCD" + the 3-kanji word for "soldier").
soldier  generic pilots: 'Soldier' as one picture. 11: texture (180,72), object sel11_k72; 124: (196,0), selvs01_k72;
         129_1 pic1: same word at (196,0) (no quad uses it).
keyboard sel11_k32 / softkbd_k32: UVs of all 80 keys for the left-to-right layout of keyboard.json; the two grey
         tiles and the cyan voicing tiles of kXX_2d get the letter-key colour / black. Goes with the EBOOT key table
         (tools/eboot/insert_v047.py); both are left out together with --no-keyboard.
buttons  Pause > Buttons rows keyconf00_kc08-kc11: word, +, word, (label) set with even gaps on one baseline.
banner   561_1 pic0 phase banner pieces reworded like 2_15 (round 3).
menu     1609 result02_rm04 'Menu' centred on its button.
delete   138 mission Load/Save menu: DELETE in the face, size and capitals of LOAD / SAVE.
shot     10_1 tutorial heading 'Shoot' -> 'Shot' (the name used in Pause > Buttons).
thanks   1323_1 / 1324_1 ally reply 'Thanks' + a separate '!' far to the right -> 'Thanks!'.
usage: fixes7.py [--no-keyboard]"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import ppaths  # repo tool paths + work folders (see ppaths.py)
import sys, os, json, struct, glob, numpy as np
from PIL import Image
_sys.path.insert(0, os.path.join(ppaths.P.TOOLS, 'glyph', 'pilotname'))
import fixes2 as X
import cells
F = X.F; engine = X.engine; gimcodec = X.gimcodec
import afs, lz, pack, repack
W = ppaths.W; S7 = W + '/subs_r7'; A7 = W + '/afs_out_r7'
os.makedirs(S7, exist_ok=True); os.makedirs(A7, exist_ok=True)
KB = json.load(open(os.path.join(ppaths.P.ROOT, 'translations', 'keyboard.json')))
SYM = {ch: tuple(rc) for ch, rc in KB['symbol_cells'].items()}
LOG = {}; SUBS = {}          # (afs, sub) -> current bytes
_fx = None

def entry(i):
    """newest earlier version of AFS entry i"""
    global _fx
    for r in ('_r6', '_r5', '_r4', '_r3', ''):
        p = '%s/afs_out%s/afs_%d.bin' % (W, r, i)
        if os.path.exists(p): return open(p, 'rb').read(), 'afs_out' + r
    if _fx is None: _fx = afs.read(ppaths.BASE_XDATA)
    f, ents, _ = _fx; f.seek(ents[i][0]); return f.read(ents[i][1]), 'X_DATA_base'

def get(a, s):
    if (a, s) not in SUBS:
        subs, _ = pack.parse(entry(a)[0]); sb = subs[s]
        SUBS[a, s] = lz.decompress(sb['raw']) if sb['flags'] & 1 else sb['raw']
    return SUBS[a, s]

class Tex:
    """edit one picture of a GIM sub-file"""
    def __init__(s, a, sub, k):
        s.key = (a, sub); s.k = k; s.data = get(a, sub); s.pics = gimcodec.decode(s.data)
        s.p = s.pics[k]; s.cv = gimcodec.rgba(s.p).copy(); s.before = s.cv.copy()
    def save(s, note):
        F.commit('r7_%d_%d_%d' % (s.key + (s.k,)), '%d_%d' % s.key, s.data, s.pics, s.k, s.cv, s.before, note)
        new = gimcodec.encode(s.data, s.pics); chk = gimcodec.decode(new)
        for p, q in zip(s.pics, chk): assert np.array_equal(p.idx, q.idx)
        assert len(new) == len(s.data); SUBS[s.key] = new

# ------------------------------------------------------------------ name sheets
#            afs sub pic group y0
COPIES = [(2, 2, 0, 'G1', 0), (134, 1, 5, 'G1', 0), (124, 1, 0, 'G2', 0), (129, 1, 1, 'G2', 0),
          (11, 1, 1, 'G3', 0), (130, 1, 0, 'G3', 0), (135, 1, 3, 'G4', 0), (137, 1, 0, 'G4', 54), (138, 1, 0, 'G4', 54)]

def put_cell(t, x, y, p, glyph):
    t.cv[y:y + p, x:x + p] = glyph

def fix_names():
    for a, s, k, g, y0 in COPIES:
        t = Tex(a, s, k); p = cells.GROUPS[g]['p']
        for r in range(7):
            for c in range(10, 14):
                if r == 5 and c == 13 and g == 'G3': continue        # the return-key arrow lives here on the keyboard sheets
                if r == 5 and c == 12 and g == 'G3': continue
                if r == 6 and g == 'G3': continue                    # 'Back' / 'OK' key labels
                x, y = c * p, y0 + r * p
                x1 = x + p - (1 if g == 'G3' and c == 13 else 0)     # x 251.. belongs to the white bar right of the grid
                t.cv[y:y + p, x:x1] = 0
        for r, c in ((5, 9), (3, 8)): t.cv[y0 + r * p:y0 + r * p + p, c * p:c * p + p] = 0
        if g == 'G2': t.cv[0:14, 196:240] = 0                        # 3-kanji word
        if a == 2: t.cv[0:14, 196:210] = 0                           # one more kanji (col 14)
        for ch, (r, c) in SYM.items():
            G = cells.cell(ch, g)
            if g == 'G3' and c == 13: G = G[:, :p - 1]; t.cv[y0 + r * p:y0 + r * p + p, c * p:c * p + p - 1] = G
            else: put_cell(t, c * p, y0 + r * p, p, G)
        if g == 'G3':
            t.cv[108:126, 0:180] = 0
            for n in range(10): put_cell(t, n * p, 108, p, cells.cell(str(n), g))
        t.save('kanji cells cleared, symbols' + (', digits' if g == 'G3' else ''))

# ------------------------------------------------------------------ 'Soldier'
# pieces: (text, left ink column, baseline row, widest allowed); track = extra letter spacing like the name drawer's
SOLD = {11: dict(sub=1, pic=1, face='semi', cap=14, track=1.0, pieces=[('Sold', 181, 72 + 16, 69), ('ier', 199, 54 + 16, 51)]),
        124: dict(sub=1, pic=0, face='med', cap=9, track=0.5, pieces=[('Soldier', 197, 12, 56)]),
        129: dict(sub=1, pic=1, face='med', cap=9, track=0.0, pieces=[('Soldier', 197, 12, 42)])}

def word(text, fontkey, cap, ss=8, track=0.0):
    """text at cap height `cap` px in one of the name-sheet faces -> alpha array, row of the baseline"""
    f = cells.fnt(fontkey, 100 * 1); hb = f.getbbox('H'); size = int(round(100 * cap * ss / (hb[3] - hb[1])))
    from PIL import ImageDraw
    f = cells.fnt(fontkey, size); adv = [f.getlength(c) + track * ss for c in text]; w = int(sum(adv)) + 8 * ss; asc = cap * ss + 4 * ss
    im = Image.new('L', (-(-w // ss) * ss, asc + 4 * ss), 0); x = ss; dr = ImageDraw.Draw(im)
    for c, v in zip(text, adv): dr.text((round(x), asc), c, font=f, fill=255, anchor='ls'); x += v
    a = np.asarray(im, np.float32).reshape(im.height // ss, ss, im.width // ss, ss).mean((1, 3)) / 255
    xs = np.nonzero(a.max(0) > .02)[0]
    return a[:, xs[0]:xs[-1] + 1], asc // ss

def fix_soldier():
    for a, q in SOLD.items():
        t = Tex(a, q['sub'], q['pic']); q['w'] = []
        for text, x, base, maxw in q['pieces']:
            al, b = word(text, q['face'], q['cap'], track=q['track'])
            h, w = al.shape; assert w <= maxw, (a, text, w)
            y = base - b; reg = t.cv[max(0, y):y + h, x:x + w]; al = al[max(0, -y):]
            assert not reg[..., 3][al > .02].any(), 'space for %s not free (%d)' % (text, a)
            on = al > .02; reg[on] = np.dstack([np.full(al.shape + (3,), 255.), np.clip(al * 255 + .5, 0, 255)])[on].astype(np.uint8)
            q['w'].append(w)
        t.save("'Soldier'")
    # PMF2: the first quad(s) = the word at the old left edge, the rest zero-area
    for a, name, th in ((11, 'sel11_k72', 17), (124, 'selvs01_k72', 13)):
        q = SOLD[a]; d0 = get(a, 0); d = bytearray(d0); ob = X.pmf_objs(d0)[name]
        sx, sy = X.obj_scale(ob, 256, 256)
        L = min(v[2] for v in ob['verts']); T = max(v[3] for v in ob['verts']); Q = []
        gap = 1.0 + q['track'] + (.5 if a == 11 else 0)              # 'd' | 'i' as far apart as the other letters
        for (text, x, base, _), w in zip(q['pieces'], q['w']):
            Q.append(dict(tx=x - 1, ty=base - q['cap'] - (2 if a == 11 else 3), tw=w + 1, th=th, X=L, Yt=T, sx=sx, sy=sy)); L += (w + gap) * sx
        rec = X.set_quads(d, ob, Q, 256, 256)
        X.check_pmf(d0, bytes(d), [name]); SUBS[a, 0] = bytes(d)
        LOG['soldier_%d' % a] = {'old_right': max(v[2] for v in ob['verts']), 'quads': rec[:len(Q)]}

# ------------------------------------------------------------------ keyboard
GRID = "ABCDEFGHIJ" "KLMNOPQRST" "UVWXYZabcd" "efghij*k*l" "mnopqrstuv" "wxyz.-'!?"
CELL = {ch: divmod(i, 10) for i, ch in enumerate(GRID) if ch != '*'}
CELL.update({str(n): (6, n) for n in range(10)}); CELL.update(SYM)

def key_chars():
    """engine order: 12 columns from the RIGHT edge of the letter block, then 4 columns from the right edge of the green
    block; each column top to bottom"""
    main, side = KB['letters'], KB['side']
    assert len(main) == 5 and all(len(r) == 12 for r in main) and len(side) == 5 and all(len(r) == 4 for r in side)
    s = [main[r][11 - c] for c in range(12) for r in range(5)] + [side[r][3 - c] for c in range(4) for r in range(5)]
    assert len(set(s)) == 80
    return s

def fix_keyboard():
    ks = key_chars()
    for a, pre in ((11, 'sel11_'), (130, 'softkbd_')):
        d0 = get(a, 0); d = bytearray(d0); obs = X.pmf_objs(d0); ob = obs[pre + 'k32']; vs = ob['vsize']
        assert ob['vtype'] == 0x102
        quads = [(i, n) for i, n in X.obj_quads(ob)]
        ctr = []
        for i, n in quads:
            vv = ob['verts'][i:i + n]
            ctr.append((min(v[2] for v in vv) + max(v[2] for v in vv), min(v[3] for v in vv) + max(v[3] for v in vv)))
        ys = sorted(set(y for x, y in ctr), reverse=True); ys, low = ys[:5], ys[5:]
        xs = sorted(set(x for x, y in ctr if y in ys), reverse=True); assert len(xs) == 16 and len(low) == 1, (len(xs), low)
        seen = set()
        for (i, n), (cx, cy) in zip(quads, ctr):
            if cy in low: continue                                   # voicing-mark glyphs: their texture cells are empty now
            key = xs.index(cx) * 5 + ys.index(cy); seen.add(key)
            r, c = CELL[ks[key]]; vv = ob['verts'][i:i + n]
            u0 = min(v[0] for v in vv); v0 = min(v[1] for v in vv)
            assert max(v[0] for v in vv) - u0 == 17 * 128 and max(v[1] for v in vv) - v0 == 17 * 128
            for j, v in enumerate(vv):
                struct.pack_into('<HH', d, ob['vaddr'] + vs * (i + j), v[0] - u0 + c * 18 * 128 + 64, v[1] - v0 + r * 18 * 128 + 64)
        assert seen == set(range(80))
        bg = obs[pre + 'k2d']; assert bg['vtype'] == 0x11a; b = bg['vsize']; assert b == 12
        q = X.obj_quads(bg); col = lambda k: bytes(d0[bg['vaddr'] + b * q[k][0] + 4:][:2])
        yellow = col(16); grey = col(14); assert col(15) == grey != yellow
        for k, new in ((14, yellow), (15, yellow), (4, b'\x00\xf0')):
            for j in range(q[k][1]):
                o = bg['vaddr'] + b * (q[k][0] + j) + 4; d[o:o + 2] = new
        X.check_pmf(d0, bytes(d), [pre + 'k32', pre + 'k2d']); SUBS[a, 0] = bytes(d)
        LOG['keyboard_%d' % a] = {'yellow': yellow.hex(), 'grey': grey.hex(), 'cyan': col(4).hex()}

# ------------------------------------------------------------------ Pause > Buttons
def fix_buttons():
    data = get(2, 11); p = gimcodec.decode(data)[0]; A = gimcodec.rgba(p)[..., 3]
    d0 = get(2, 10); d = bytearray(d0); obs = X.pmf_objs(d0); T = 128
    def q_of(ob, k):
        i, n = X.obj_quads(ob)[k]; vv = ob['verts'][i:i + n]
        g = lambda j, f: f(v[j] for v in vv)
        return dict(i=i, n=n, u0=g(0, min) / 256, v0=g(1, min) / 256, u1=g(0, max) / 256, v1=g(1, max) / 256,
                    xL=g(2, min), xR=g(2, max), yB=g(3, min), yT=g(3, max))
    def ink(q):
        a = A[int(q['v0']):int(q['v1']) + 1, int(q['u0']):int(q['u1']) + 1] > 60
        c = np.nonzero(a.any(0))[0]; r = np.nonzero(a.any(1))[0]
        return int(q['u0']) + c[0], int(q['v0']) + r[0], int(q['u0']) + c[-1] + 1, int(q['v0']) + r[-1] + 1
    def cap_bottom(q):                                               # baseline row: bottom of the first letter's ink (no descender)
        x0, y0, x1, y1 = ink(q); a = A[y0:y1, x0:x1] > 128
        if A[y0:y1, x0:x0 + 2].any() and q.get('label'): x0 += 5     # skip '(' which hangs below the line
        c = np.nonzero((A[y0:y1, x0:x0 + 4] > 128).any(1))[0]; return y0 + c[-1] + 1
    rows = {'keyconf00_kc08': ([1, 3, 2, 0, 5], 4), 'keyconf00_kc09': ([1, 3, 2], 0),
            'keyconf00_kc10': ([1, 3, 2], 0), 'keyconf00_kc11': ([1, 3, 2], 0)}
    GAP, LGAP = 4, 7                                                 # texels between ink: around '+', before the label
    for name, (order, lab) in rows.items():
        ob = obs[name]; vs = ob['vsize']; first = q_of(ob, order[0])
        sx = (first['xR'] - first['xL']) / (first['u1'] - first['u0']); sy = (first['yT'] - first['yB']) / (first['v1'] - first['v0'])
        base = first['yT'] - (cap_bottom(first) - first['v0']) * sy  # raw y of the baseline
        capm = None; pen = first['xL'] + (ink(first)[0] - first['u0']) * sx; rec = []
        for n_, k in enumerate(order + [lab]):
            q = q_of(ob, k); q['label'] = k == lab; x0, y0, x1, y1 = ink(q)
            if n_: pen += (LGAP if k == lab else GAP) * sx
            dx = round(pen - (q['xL'] + (x0 - q['u0']) * sx))
            if k in (3, 0) and k != lab:                             # '+': centred on the x-height/cap middle of the words
                mid = base + (cap_bottom(first) - ink(first)[1]) / 2 * sy; dy = round(mid - (q['yT'] - ((y0 + y1) / 2 - q['v0']) * sy))
            else: dy = round(base - (q['yT'] - (cap_bottom(q) - q['v0']) * sy))
            for j in range(q['n']):
                o = ob['vaddr'] + vs * (q['i'] + j) + vs - 6; x, y = struct.unpack_from('<hh', d, o)
                struct.pack_into('<hh', d, o, x + dx, y + dy)
            pen += (x1 - x0) * sx; rec.append((k, dx, dy))
        assert pen < 26000, (name, pen); LOG['buttons_' + name] = dict(moves=rec, right=round(pen))
    X.check_pmf(d0, bytes(d), list(rows)); SUBS[2, 10] = bytes(d)

# ------------------------------------------------------------------ small ones
def fix_banner():
    t = Tex(561, 1, 0)
    R = [((181, 105, 204, 173), 'ENEMIES:', 'right', (181, 104, 204, 175)), ((181, 176, 204, 224), 'SHIPS:', 'right', (181, 175, 204, 224)),
         ((156, 106, 179, 224), 'DESTROY ALL!', 'left', (156, 106, 179, 224)), ((131, 106, 154, 224), 'ENEMY TARGETS:', 'right', (131, 106, 154, 224)),
         ((106, 106, 130, 238), 'WIPE THEM OUT!', 'left', (106, 106, 130, 238)), ((82, 104, 105, 254), 'ENEMY MOBILE SUITS:', 'right', (82, 104, 105, 254))]
    for _, _, _, (x0, y0, x1, y1) in R: t.cv[y0:y1, x0:x1] = 0
    for box, tx, al, _ in R:
        engine.draw_text(t.cv, box, tx, color=(250, 250, 250), fname='rc', size=15, ss=4, rotate=270, align=al, min_squeeze=1.0)
    t.save('phase banner pieces as 2_15')

def fix_menu():
    d0 = get(1609, 0); d = bytearray(d0); ob = X.pmf_objs(d0)['result02_rm04']; vs = ob['vsize']; qs = X.obj_quads(ob)
    b, m = [ob['verts'][i:i + n] for i, n in qs]; assert min(v[0] for v in b) / 256 > 84 and max(v[0] for v in m) / 256 < 86
    allx = [v[2] for v in ob['verts']]; A = gimcodec.rgba(gimcodec.decode(get(1609, 1))[0])[80:96, 38:86, 3]
    c = np.nonzero((A > 60).any(0))[0]; sx = (max(v[2] for v in m) - min(v[2] for v in m)) / 48
    inkc = min(v[2] for v in m) + (38 + (c[0] + c[-1] + 1) / 2 - 37.5) * sx
    dx = round((min(allx) + max(allx)) / 2 - inkc)
    for j in range(qs[1][1]):
        o = ob['vaddr'] + vs * (qs[1][0] + j) + vs - 6; x, = struct.unpack_from('<h', d, o); struct.pack_into('<h', d, o, x + dx)
    f0 = d[ob['vaddr']:ob['vaddr'] + vs]
    for j in range(qs[0][1]): d[ob['vaddr'] + vs * j:ob['vaddr'] + vs * (j + 1)] = f0
    X.check_pmf(d0, bytes(d), ['result02_rm04']); SUBS[1609, 0] = bytes(d); LOG['menu_dx'] = dx

def fix_delete():
    t = Tex(138, 1, 0); t.cv[225:241, 171:208] = 0; al, b = word('DELETE', 'semi', 12); h, w = al.shape
    y = 239 - b; reg = t.cv[y:y + h, 173:173 + w]; assert w <= 62 and not reg[..., 3].any(), w
    reg[..., :3] = 255; reg[..., 3] = np.clip(al * 255 + .5, 0, 255); t.save('DELETE in capitals like LOAD / SAVE')
    d0 = get(138, 0); d = bytearray(d0); ob = X.pmf_objs(d0)['selmi08_mil22']; sx, sy = X.obj_scale(ob, 256, 256)
    T = max(v[3] for v in ob['verts'])
    X.set_quads(d, ob, [dict(tx=171.5, ty=224.5, tw=w + 3, th=16, X=-(w + 3) * sx / 2, Yt=T, sx=sx, sy=sy)], 256, 256)
    X.check_pmf(d0, bytes(d), ['selmi08_mil22']); SUBS[138, 0] = bytes(d)

def fix_shot():
    t = Tex(10, 1, 0); box = (32, 317, 97, 343); t.cv[316:344, 22:111] = 0
    engine.draw_text(t.cv, box, 'Shot', color=(225, 225, 230), fname='sans', size=17, outline=(0, 0, 0), align='center')
    t.save("heading 'Shot'")

def fix_thanks():
    for a in (1323, 1324):
        t = Tex(a, 1, 0); D = json.load(open('%s/%d_1.json' % (ppaths.SPECS, a)))['pics']['0']['defaults']; t.cv[145:162, 3:62] = 0
        engine.draw_text(t.cv, (5, 146, 60, 159), 'Thanks!', color=tuple(D['color']), outline=tuple(D['outline']) if D.get('outline') else None,
                         fname='rc', size=11, ss=4, align='center')
        t.save("'Thanks' + stray '!' -> one piece")

def build():
    rep = {}
    for (a, s), b in SUBS.items(): rep.setdefault(a, {})[s] = b
    rpt = {}
    for i, subs in sorted(rep.items()):
        old, base = entry(i); so, _ = pack.parse(old)
        cur = lambda j: lz.decompress(so[j]['raw']) if so[j]['flags'] & 1 else so[j]['raw']
        subs = {j: b for j, b in subs.items() if b != cur(j)}
        if not subs: continue
        new = repack.rebuild_pack(old, subs); sn, _ = pack.parse(new); assert len(so) == len(sn)
        for j, (x, y) in enumerate(zip(so, sn)):
            if j in subs:
                assert (lz.decompress(y['raw']) if y['flags'] & 1 else y['raw'][:len(subs[j])]) == subs[j] and x['flags'] == y['flags']
                open('%s/%d_%d.bin' % (S7, i, j), 'wb').write(subs[j])
            else: assert x['raw'] == y['raw'] and x['entry'] == y['entry']
        open('%s/afs_%d.bin' % (A7, i), 'wb').write(new)
        rpt[i] = dict(base=base, subs=sorted(subs), old=len(old), new=len(new))
    return rpt

if __name__ == '__main__':
    fix_names(); fix_soldier()
    if '--no-keyboard' not in sys.argv: fix_keyboard()
    fix_buttons(); fix_banner(); fix_menu(); fix_delete(); fix_shot(); fix_thanks()
    LOG['build'] = build(); LOG['quant'] = F.LOG
    json.dump(LOG, open(W + '/r7_report.json', 'w'), indent=1, default=str); print(json.dumps(LOG, default=str))
