#!/usr/bin/env python3
"""Apply a VCDIFF/xdelta3 patch made with `xdelta3 -S none` (no secondary compression). Pure Python, resumable:
run again until it prints DONE.   usage: vcdiff_apply.py SOURCE PATCH OUT [--budget SECONDS]"""
import os, sys, time
def table():
    T = [('R', 0, 0, None)] + [('A', s, 0, None) for s in range(18)]
    for m in range(9): T += [('C', 0, m, None)] + [('C', s, m, None) for s in range(4, 19)]
    for m in range(6): T += [('A', a, 0, ('C', c, m)) for a in range(1, 5) for c in range(4, 7)]
    for m in range(6, 9): T += [('A', a, 0, ('C', 4, m)) for a in range(1, 5)]
    T += [('C', 4, m, ('A', 1, 0)) for m in range(9)]; assert len(T) == 256; return T
T = table()
class R:
    def __init__(s, b, p=0): s.b = b; s.p = p
    def i(s):
        v = 0
        while True:
            c = s.b[s.p]; s.p += 1; v = v << 7 | c & 127
            if c < 128: return v
    def t(s, n): s.p += n; return s.b[s.p - n:s.p]
def main():
    src, pat, out = sys.argv[1:4]; bud = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9; t0 = time.time()
    P = R(open(pat, 'rb').read()); assert P.t(4) == b'\xd6\xc3\xc4\x00'; h = P.t(1)[0]; assert not h & 3, 'secondary compression / code table'
    if h & 4: P.t(P.i())
    st = out + '.state'; done = int(open(st).read()) if os.path.exists(st) and open(st).read().strip() else 0
    S = open(src, 'rb'); O = open(out, 'r+b' if done else 'wb'); pos = 0; n = 0
    while P.p < len(P.b):
        w = P.t(1)[0]; sl = so = 0; assert not w & 2
        if w & 1: sl = P.i(); so = P.i()
        ln = P.i(); end = P.p + ln; tl = P.i(); assert P.t(1)[0] == 0; dl, il, al = P.i(), P.i(), P.i()
        if w & 4: P.t(4)
        if n >= done:
            D = R(P.b[P.p:P.p + dl]); I = R(P.b[P.p + dl:P.p + dl + il]); A = R(P.b[P.p + dl + il:P.p + dl + il + al])
            near = [0] * 4; nx = 0; same = [0] * 768; o = bytearray()
            def do(op, size, mode):
                nonlocal nx
                if op == 'A': o.extend(D.t(size)); return
                if op == 'R': o.extend(D.t(1) * size); return
                here = sl + len(o)
                if mode == 0: a = A.i()
                elif mode == 1: a = here - A.i()
                elif mode < 6: a = near[mode - 2] + A.i()
                else: a = same[(mode - 6) * 256 + A.t(1)[0]]
                near[nx] = a; nx = (nx + 1) % 4; same[a % 768] = a
                if a < sl:
                    k = min(size, sl - a); S.seek(so + a); o.extend(S.read(k)); size -= k; a += k
                a -= sl
                while size > 0: k = min(size, len(o) - a); o.extend(o[a:a + k]); a += k; size -= k
            while I.p < il:
                op, size, mode, two = T[I.t(1)[0]]
                if size == 0 : size = I.i()
                do(op, size, mode)
                if two: do(two[0], two[1], two[2])
            assert len(o) == tl; O.seek(pos); O.write(o); O.flush(); open(st, 'w').write(str(n + 1))
        P.p = end; pos += tl; n += 1
        if time.time() - t0 > bud and P.p < len(P.b): print('at window', n, '- run again'); return
    O.close(); print('DONE', pos)
main()
