#!/usr/bin/env python3
"""Make the v0.4.8 image from a finished v0.4.7 image and the original Japanese disc (needed for the untouched pixels of two
picture sheets). This is how the tested v0.4.8 was made. Same scripts and data as build.py: insert_v048.py, specs/135_1.json;
the SELECT rows of 133_1 are what polish/fixes.py and fixes2.py now leave alone.
usage: update_v047_to_v048.py V047.ISO JP.ISO OUT.ISO --workdir W      (instead of JP.ISO: a folder with the bare AFS entries
133.bin and 135.bin of the original X_DATA)"""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
V047_MD5 = 'f8f976d88d56c5e1f8f0ac9f9a7b0fcf'
JP_SHA1 = {133: '375eb88b6d199d4c9d1bc6a3cec1167f7d210e1c', 135: 'f76846efff5f5be5008f47e3bfceeb122cd3b02e'}
T = lambda *p: os.path.join(ROOT, 'tools', *p)
sys.path[:0] = [T('core')]
from update_v046_to_v047 import md5

def get(iso, path, out):
    import pycdlib
    i = pycdlib.PyCdlib(); i.open(iso)
    with open(out, 'wb') as f:
        try: i.get_file_from_iso_fp(f, iso_path=path)
        except Exception: f.seek(0); i.get_file_from_iso_fp(f, iso_path=path + ';1')
    i.close()

def entry(jp, W, i):
    x = W + '/iso/X_DATA_jp.BIN'
    if os.path.isdir(jp): d = open(os.path.join(jp, '%d.bin' % i), 'rb').read()
    else:
        if not os.path.exists(x): get(jp, '/PSP_GAME/USRDIR/X_DATA.BIN', x)
        with open(x, 'rb') as f: f.seek(8 + 8 * i); o, n = struct.unpack('<II', f.read(8)); f.seek(o); d = f.read(n)
    assert hashlib.sha1(d).hexdigest() == JP_SHA1[i], 'entry %d is not from the original disc' % i
    return d

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('src'); ap.add_argument('jp'); ap.add_argument('out')
    ap.add_argument('--workdir', required=True); a = ap.parse_args()
    assert os.path.abspath(a.src) != os.path.abspath(a.out); assert md5(a.src) == V047_MD5, 'not the tested v0.4.7 image'
    W = os.path.abspath(a.workdir); S = W + '/stage'
    for d in (W, S, W + '/iso', W + '/xd_out'): os.makedirs(d, exist_ok=True)
    xd = W + '/iso/X_DATA_v047.BIN'
    get(a.src, '/PSP_GAME/USRDIR/X_DATA.BIN', xd); get(a.src, '/PSP_GAME/SYSDIR/EBOOT.BIN', W + '/iso/EBOOT_v047.BIN')
    os.environ.update(GSEED_WORK=W, GSEED_XDATA=xd)
    subprocess.run([sys.executable, T('eboot', 'insert_v048.py'), W + '/iso/EBOOT_v047.BIN', S + '/EBOOT.BIN'], check=True)
    from gseed import paths; paths.setup()
    sys.path[:0] = [T('images'), T('xdata')]
    import afs, lz, pack, repack, gimcodec, build as images, numpy as np
    jp = entry(a.jp, W, 135)
    un = lambda b, k: (lambda s: lz.decompress(s['raw']) if s['flags'] & 1 else s['raw'])(pack.parse(b)[0][k])
    f, ents, _ = afs.read(xd); f.seek(ents[135][0]); old = f.read(ents[135][1])
    spec = json.load(open(T('images', 'specs', '135_1.json')))
    jpics = gimcodec.decode(un(jp, 1)); _, canvas, err = images.apply_pic(jpics[0], spec['pics']['0'])
    d = un(old, 1); pics = gimcodec.decode(d); pics[0] = jpics[0]                      # the other pictures stay as in v0.4.7
    nd = gimcodec.encode(d, pics); assert len(nd) == len(d) and np.array_equal(gimcodec.decode(nd)[0].idx, pics[0].idx)
    new = repack.rebuild_pack(old, {1: nd}); print('sheet 135_1 pic 0: quantise error %.1f, entry %d -> %d bytes' % (err, len(old), len(new)))
    # 133_1 pic 8: rows 79-81 of "SELECT" (LEVEL SELECT) had been cleared with the help words below it
    f, ents, _ = afs.read(xd); f.seek(ents[133][0]); old = f.read(ents[133][1]); d = un(old, 1); pics = gimcodec.decode(d)
    o = gimcodec.decode(un(entry(a.jp, W, 133), 1))[8]; p = pics[8]; assert np.array_equal(gimcodec.rgba(o)[62:79, :102], gimcodec.rgba(p)[62:79, :102])
    want = gimcodec.rgba(o)[79:82, :102].astype(int); P4 = p.pal.astype(int)          # nearest colours of the present palette
    e = ((want[:, :, None] - P4[None, None]) ** 2).sum(3); e[want[..., 3] == 0] = 1 << 30; clear = int(np.argmin(P4[:, 3])); assert P4[clear, 3] == 0
    p.idx[79:82, :102] = np.where(want[..., 3] == 0, clear, e.argmin(2)); assert np.sqrt(e.min(2)[want[..., 3] > 0]).max() < 24
    nd = gimcodec.encode(d, pics); assert len(nd) == len(d); new133 = repack.rebuild_pack(old, {1: nd}); print('sheet 133_1 pic 8: entry %d -> %d bytes' % (len(old), len(new133)))
    repack.rebuild_afs(xd, {133: new133, 135: new}, S + '/X_DATA.BIN')
    f, ents, _ = afs.read(S + '/X_DATA.BIN'); sh = []
    for o, n in ents: f.seek(o); sh.append(hashlib.sha1(f.read(n)).hexdigest())
    json.dump({'version': 'v0.4.8', 'xdata_md5': md5(S + '/X_DATA.BIN'), 'entry_sha1': sh}, open(S + '/xdata_sha1.json', 'w'))
    shutil.copyfile(a.src, a.out); os.chmod(a.out, 0o644)
    subprocess.run([sys.executable, T('core', 'build_iso.py'), a.src, a.out, S + '/X_DATA.BIN', S + '/EBOOT.BIN'], check=True)
    for n in ('EBOOT.BIN', 'X_DATA.BIN'): print(n, md5(S + '/' + n))
    print(a.out, md5(a.out))

if __name__ == '__main__': main()
