# -*- coding: utf-8 -*-
"""
Nap mo hinh .pkl va tinh xac suat rung ngap man cho tung pixel.

Mo hinh keo theo plugin la mo hinh NHI PHAN rung ngap man / khong phai, huan
luyen tren 27.244 pixel cua 278 o mau giai doan tay, hai canh SPOT-6 Thai Binh
2021 va 2024. Con so dang tin nhat la kiem dinh MUC 3 — khac vi tri VA khac
thoi diem: OA 88,3 %, Kappa 0,700. Voi nguong xac suat 0,41 thi F1 lop rung
dat 0,795 va sai lech dien tich uoc luong chi con +0,5 % (so voi -17,7 % o
nguong mac dinh 0,50).
"""

import os
import json
import numpy as np

from .dac_trung import FEAT_NAMES, HALO, tinh_dac_trung, do_sang_trung_vi
from .tien_ich import chuan_bi_duong_dan

THU_MUC_MO_HINH = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), 'mo_hinh')
MO_HINH_MAC_DINH = os.path.join(THU_MUC_MO_HINH, 'rnm_nhiphan_v2.pkl')
NGUONG_MAC_DINH = 0.41
NGUONG_CAO_MAC_DINH = 0.60      # 0 = tat che do tre hai nguong


def duong_dan_mo_hinh(nguoi_dung=None):
    """Duong dan .pkl: nguoi dung chon, de trong thi lay ban keo theo plugin."""
    if nguoi_dung:
        p = nguoi_dung.strip().strip('"')
        if p and os.path.exists(p):
            return p
        if p:
            raise RuntimeError('Khong tim thay file mo hinh: %s' % p)
    if os.path.exists(MO_HINH_MAC_DINH):
        return MO_HINH_MAC_DINH
    # Ban cu van dung duoc: plugin tu cat dung nhung cot ma no da hoc
    cu = sorted(f for f in os.listdir(THU_MUC_MO_HINH)
                if f.lower().endswith('.pkl'))
    if cu:
        return os.path.join(THU_MUC_MO_HINH, cu[-1])
    raise RuntimeError('Thieu mo hinh keo theo plugin: %s' % MO_HINH_MAC_DINH)


def nap_mo_hinh(path, log=print):
    import joblib
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or 'model' not in bundle:
        raise RuntimeError('File .pkl khong dung dinh dang mo hinh cua plugin.')
    # Mo hinh cu (16 dac trung) van dung duoc voi plugin moi (22): chi can cat
    # dung nhung cot ma no da hoc.
    feats = list(bundle.get('features') or FEAT_NAMES)
    thieu = [f for f in feats if f not in FEAT_NAMES]
    if thieu:
        raise RuntimeError(
            'Mo hinh dung dac trung plugin khong tinh duoc: %s\n'
            'Plugin co: %s' % (thieu, FEAT_NAMES))
    bundle['cot'] = [FEAT_NAMES.index(f) for f in feats]
    lop = [int(c) for c in bundle['model'].classes_]
    bundle['lop_rnm'] = int(bundle.get('lop_rnm', 1 if len(lop) == 2 else 3))
    if bundle['lop_rnm'] not in lop:
        raise RuntimeError('Mo hinh khong co lop rung ngap man (ma %d).'
                           % bundle['lop_rnm'])
    meta = os.path.splitext(path)[0] + '.json'
    if os.path.exists(meta):
        try:
            with open(meta, encoding='utf-8') as f:
                bundle['mo_ta'] = json.load(f)
        except Exception:
            pass
    log('  Mo hinh: %s' % os.path.basename(path))
    log('  %d lop %s, lop rung = %d, %d dac trung'
        % (len(lop), lop, bundle['lop_rnm'], len(feats)))
    log('  Hoc tren %s pixel / %s o mau'
        % (format(bundle.get('n_pixel', 0), ','), bundle.get('n_o', 0)))
    kd = (bundle.get('ket_qua_kiem_dinh') or {}).get('ca_hai')
    if kd:
        log('  Kiem dinh muc 3 (khac vi tri + khac thoi diem): '
            'OA %.1f %%, Kappa %.3f' % (kd['OA'] * 100, kd['Kappa']))
    return bundle


def _doc_anh(raster_path):
    from osgeo import gdal
    ds = gdal.Open(raster_path)
    if ds is None:
        raise RuntimeError('Khong mo duoc anh: %s' % raster_path)
    if ds.RasterCount < 3:
        raise RuntimeError('Anh phai co it nhat 3 kenh theo thu tu R, G, B '
                           '(anh nay co %d kenh).' % ds.RasterCount)
    return ds


def xac_suat_rnm(raster_path, bundle, tile=1024, giu_dac_trung=True,
                 log=print, tien_do=None, huy=None, tien_do_toi=80):
    """
    Tinh XAC SUAT la rung ngap man cho tung pixel, xu ly theo o co vien
    chong lan HALO px de cua so 61 px khong bi cat o mep o.

    Tra ve dict: p, hop_le, tex61, exg, gt, proj, nx, ny, px_m.
    """
    ds = _doc_anh(raster_path)
    nx, ny = ds.RasterXSize, ds.RasterYSize
    gt, proj = ds.GetGeoTransform(), ds.GetProjection()
    px_m = abs(gt[1])

    med = do_sang_trung_vi(ds)
    log('  Anh %d x %d px, %.2f m/px' % (nx, ny, px_m))
    log('  Trung vi do sang cua chinh anh nay: %.4f' % med)

    model = bundle['model']
    cls = [int(c) for c in model.classes_]
    j_rnm = cls.index(int(bundle['lop_rnm']))
    cot = bundle.get('cot') or list(range(len(FEAT_NAMES)))

    p_full = np.zeros((ny, nx), np.float32)
    hop_le = np.zeros((ny, nx), bool)
    i_tex = FEAT_NAMES.index('tex61')
    i_exg = FEAT_NAMES.index('ExG')
    i_brel = FEAT_NAMES.index('bright_rel')
    tex_full = np.zeros((ny, nx), np.float32) if giu_dac_trung else None
    exg_full = np.zeros((ny, nx), np.float32) if giu_dac_trung else None
    brel_full = np.zeros((ny, nx), np.float32) if giu_dac_trung else None

    n_tile = ((nx + tile - 1) // tile) * ((ny + tile - 1) // tile)
    done = 0
    for y0 in range(0, ny, tile):
        for x0 in range(0, nx, tile):
            if huy and huy():
                ds = None
                return None
            w, h = min(tile, nx - x0), min(tile, ny - y0)
            rx0, ry0 = max(0, x0 - HALO), max(0, y0 - HALO)
            rx1, ry1 = min(nx, x0 + w + HALO), min(ny, y0 + h + HALO)

            block = np.stack([ds.GetRasterBand(i).ReadAsArray(
                rx0, ry0, rx1 - rx0, ry1 - ry0) for i in (1, 2, 3)], axis=2)
            F = tinh_dac_trung(block, med)
            sy, sx = y0 - ry0, x0 - rx0
            F = F[sy:sy + h, sx:sx + w]
            core = block[sy:sy + h, sx:sx + w]

            valid = ~((core[:, :, 0] == 0) & (core[:, :, 1] == 0)
                      & (core[:, :, 2] == 0))
            hop_le[y0:y0 + h, x0:x0 + w] = valid
            if valid.any():
                P = model.predict_proba(
                    F.reshape(-1, len(FEAT_NAMES))[valid.ravel()][:, cot])
                o = p_full[y0:y0 + h, x0:x0 + w]
                o[valid] = P[:, j_rnm].astype(np.float32)
            if giu_dac_trung:
                tex_full[y0:y0 + h, x0:x0 + w] = F[:, :, i_tex]
                exg_full[y0:y0 + h, x0:x0 + w] = F[:, :, i_exg]
                brel_full[y0:y0 + h, x0:x0 + w] = F[:, :, i_brel]

            done += 1
            if tien_do:
                tien_do(int(done / n_tile * tien_do_toi))
    ds = None
    return {'p': p_full, 'hop_le': hop_le, 'tex61': tex_full, 'exg': exg_full,
            'brel': brel_full, 'gt': gt, 'proj': proj, 'nx': nx, 'ny': ny,
            'px_m': px_m}


def ghi_raster(duong_dan, arr, gt, proj, nodata=0, mo_ta='RNM'):
    from osgeo import gdal
    duong_dan = chuan_bi_duong_dan(duong_dan)
    drv = gdal.GetDriverByName('GTiff')
    ny, nx = arr.shape
    kieu = gdal.GDT_Byte if arr.dtype == np.uint8 else gdal.GDT_Float32
    out = drv.Create(duong_dan, nx, ny, 1, kieu,
                     options=['COMPRESS=LZW', 'TILED=YES'])
    if out is None:
        raise RuntimeError(
            'Khong tao duoc anh ket qua:\n  %s\n'
            'Kiem tra thu muc co ton tai va co quyen ghi khong.' % duong_dan)
    out.SetGeoTransform(gt)
    out.SetProjection(proj)
    b = out.GetRasterBand(1)
    if nodata is not None:
        b.SetNoDataValue(float(nodata))
    b.WriteArray(arr)
    b.SetDescription(mo_ta)
    out.FlushCache()
    out = None
    return duong_dan


QML_NHIPHAN = (
    "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n"
    '<qgis version="3.0" styleCategories="AllStyleCategories">\n'
    ' <pipe>\n'
    '  <rasterrenderer band="1" opacity="1" type="paletted">\n'
    '   <colorPalette>\n'
    '    <paletteEntry alpha="0" value="0" color="#000000" label="Ngoài ảnh"/>\n'
    '    <paletteEntry alpha="255" value="1" color="#1a9641" label="Rừng ngập mặn"/>\n'
    '    <paletteEntry alpha="255" value="2" color="#d9d9d9" label="Không phải RNM"/>\n'
    '    <paletteEntry alpha="255" value="3" color="#a6cee3" label="Mặt biển suy ra"/>\n'
    '   </colorPalette>\n'
    '  </rasterrenderer>\n'
    '  <brightnesscontrast brightness="0" contrast="0" gamma="1"/>\n'
    ' </pipe>\n'
    ' <blendMode>0</blendMode>\n'
    '</qgis>')


def ghi_qml(duong_dan_raster, noi_dung=QML_NHIPHAN):
    p = os.path.splitext(duong_dan_raster)[0] + '.qml'
    try:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(noi_dung)
        return p
    except Exception:
        return None
