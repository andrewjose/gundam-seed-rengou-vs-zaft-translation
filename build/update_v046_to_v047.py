#!/usr/bin/env python3
"""Make the v0.4.7 image from a finished v0.4.6 image (for when only the English build is at hand, not the original disc).
This is how the tested v0.4.7 was made. Same scripts and data as build.py: insert_v047.py, fixes7.py, missions.json, pic0.py.
usage: update_v046_to_v047.py V046.ISO OUT.ISO --workdir W [--no-keyboard]"""
import argparse, hashlib, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
V046_MD5 = '2b35a01807a17774bdc305d65b79a61c'
T = lambda *p: os.path.join(ROOT, 'tools', *p)

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(8 << 20), b''): h.update(c)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--workdir', required=True)
    ap.add_argument('--no-keyboard', action='store_true'); a = ap.parse_args(); nk = ['--no-keyboard'] if a.no_keyboard else []
    assert os.path.abspath(a.src) != os.path.abspath(a.out); assert md5(a.src) == V046_MD5, 'not the tested v0.4.6 image'
    W = os.path.abspath(a.workdir); S = W + '/stage'; pol = W + '/polish7'
    for d in (W, S, W + '/iso'): os.makedirs(d, exist_ok=True)
    shutil.rmtree(pol, ignore_errors=True)
    import pycdlib
    iso = pycdlib.PyCdlib(); iso.open(a.src)
    for p, n in (('/PSP_GAME/USRDIR/X_DATA.BIN', 'X_DATA_v046.BIN'), ('/PSP_GAME/SYSDIR/EBOOT.BIN', 'EBOOT_v046.BIN')):
        with open(W + '/iso/' + n, 'wb') as f:
            try: iso.get_file_from_iso_fp(f, iso_path=p)
            except Exception: f.seek(0); iso.get_file_from_iso_fp(f, iso_path=p + ';1')
    iso.close(); xd = W + '/iso/X_DATA_v046.BIN'
    env = dict(os.environ, GSEED_WORK=W, GSEED_XDATA=xd, GSEED_POLISH_DIR=pol, GSEED_POLISH_BASE=xd)
    run = lambda *c: subprocess.run([sys.executable] + list(c), check=True, env=env, stdout=None if 'fixes7.py' not in c[0] else subprocess.DEVNULL)
    run(T('eboot', 'insert_v047.py'), W + '/iso/EBOOT_v046.BIN', S + '/EBOOT.BIN', *nk)
    run(T('images', 'polish', 'fixes7.py'), *nk)
    os.environ.update(env)
    from gseed import paths; paths.setup()
    import afs, repack; sys.path.insert(0, T('text')); import insert_text
    f, ents, _ = afs.read(xd); rows = json.load(open(ROOT + '/translations/missions.json'))['entries']; rep = {}
    for k, row in rows.items():                                      # missions whose text changed since v0.4.6
        i = int(k); f.seek(ents[i][0]); old = f.read(ents[i][1]); r = []
        new = insert_text.build_mission(old, row, r); assert new is not None, (i, r)
        if new != old: rep[i] = new
    print('missions changed:', sorted(rep))
    for fn in os.listdir(pol + '/afs_out_r7'): rep[int(fn[4:-4])] = open(pol + '/afs_out_r7/' + fn, 'rb').read()
    repack.rebuild_afs(xd, rep, S + '/X_DATA.BIN'); print('entries replaced:', sorted(rep))
    f, ents, _ = afs.read(S + '/X_DATA.BIN'); sh = []
    for o, n in ents: f.seek(o); sh.append(hashlib.sha1(f.read(n)).hexdigest())
    json.dump({'version': 'v0.4.7', 'xdata_md5': md5(S + '/X_DATA.BIN'), 'entry_sha1': sh}, open(S + '/xdata_sha1.json', 'w'))
    shutil.copyfile(a.src, a.out); os.chmod(a.out, 0o644)
    run(T('core', 'build_iso.py'), a.src, a.out, S + '/X_DATA.BIN', S + '/EBOOT.BIN')
    run(T('psp', 'pic0.py'), 'make', S + '/PIC0.PNG'); run(T('psp', 'pic0.py'), 'install', a.out, S + '/PIC0.PNG')
    for n in ('EBOOT.BIN', 'X_DATA.BIN', 'PIC0.PNG'): print(n, md5(S + '/' + n))
    print(a.out, md5(a.out))

if __name__ == '__main__': main()
