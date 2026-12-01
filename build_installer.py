# -*- coding: utf-8 -*-
"""
Dong goi bo cai dat: tao icon .ico, nen plugin thanh .zip, roi build .exe
bang PyInstaller.

Chay bang Python co PyInstaller (KHONG phai python cua QGIS):
    python build_installer.py
"""

import os
import shutil
import subprocess
import sys
import zipfile

GOC = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(GOC, 'rnm_spot')
DIST = os.path.join(GOC, 'dist')
TAM = os.path.join(GOC, 'build')
TEN_EXE = 'CaiDat_RNM_SPOT_1.2.3'


def don_pycache(goc):
    for thu_muc, con, _ in os.walk(goc):
        for c in list(con):
            if c == '__pycache__':
                shutil.rmtree(os.path.join(thu_muc, c), ignore_errors=True)
                con.remove(c)


def lam_ico():
    from PIL import Image
    png = os.path.join(PLUGIN, 'icon.png')
    ico = os.path.join(TAM, 'icon.ico')
    os.makedirs(TAM, exist_ok=True)
    Image.open(png).convert('RGBA').save(
        ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                    (96, 96)])
    return ico


def lam_zip():
    """Ban .zip de cai bang 'Install from ZIP' cua QGIS."""
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, 'rnm_spot.zip')
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for thu_muc, _, files in os.walk(PLUGIN):
            for f in files:
                if f.endswith('.pyc'):
                    continue
                p = os.path.join(thu_muc, f)
                z.write(p, os.path.join(
                    'rnm_spot', os.path.relpath(p, PLUGIN)))
    return out


def lam_exe(ico):
    lenh = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
            '--onefile', '--windowed', '--name', TEN_EXE,
            '--icon', ico,
            '--add-data', '%s%s%s' % (PLUGIN, os.pathsep, 'rnm_spot'),
            '--distpath', DIST, '--workpath', os.path.join(TAM, 'work'),
            '--specpath', TAM,
            os.path.join(GOC, 'installer', 'cai_dat.py')]
    print(' '.join(lenh))
    r = subprocess.run(lenh)
    if r.returncode != 0:
        raise SystemExit('PyInstaller loi, ma %d' % r.returncode)
    return os.path.join(DIST, TEN_EXE + '.exe')


if __name__ == '__main__':
    don_pycache(PLUGIN)
    z = lam_zip()
    print('ZIP :', z, '%.1f MB' % (os.path.getsize(z) / 1e6))
    e = lam_exe(lam_ico())
    print('EXE :', e, '%.1f MB' % (os.path.getsize(e) / 1e6))
    huong = os.path.join(PLUGIN, 'HUONG_DAN.txt')
    shutil.copy(huong, os.path.join(DIST, 'HUONG_DAN_SU_DUNG.txt'))
    print('XONG. Thu muc giao hang:', DIST)
