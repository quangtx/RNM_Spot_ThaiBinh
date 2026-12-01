# -*- coding: utf-8 -*-
"""
Gop cac manh rung ngap man gan nhau thanh VUNG RANH GIOI roi vec-to hoa.

Trinh tu:
  1. Bo cac manh nho hon nguong dien tich  -> khu nhieu muoi tieu
  2. GOP: dong hinh thai ban kinh d/2, noi lien cac manh cach nhau duoi d met
  3. Lap lo hong nho ben trong vung
  4. Giu vung lien thong lon nhat (tuy chon)
  5. Vec-to hoa, lam muot bien, ghi file

Phep dong dung bien doi khoang cach Euclid chu khong lap dilation/erosion, nen
thoi gian chay khong phu thuoc ban kinh gop:
    close_r(X) = { x : EDT({ y : EDT(~X)(y) <= r })(x) > r }

Hai con so dien tich duoc ghi rieng va chung KHONG bang nhau:
  AREA_HA : dien tich VUNG, ke ca khoang trong da bi gop vao ben trong
  RNM_HA  : dien tich TAN THAT, chi dem pixel dung lop rung nam trong vung
  TY_LE   : RNM_HA / AREA_HA, cho biet vung do dac hay thua
Bao cao dien tich rung phai dung RNM_HA; AREA_HA la ranh gioi phan bo.
"""

import os
import datetime
import numpy as np

from .tien_ich import chuan_bi_duong_dan

MAU_RNM = '#1a9641'


def _loc_manh_nho(mask, px_m, min_ha, log):
    from scipy.ndimage import label
    if min_ha <= 0:
        return mask
    lab, n = label(mask)
    if n == 0:
        return mask
    dem = np.bincount(lab.ravel())
    dem[0] = 0
    giu = dem >= min_ha * 10000.0 / (px_m ** 2)
    bo = int((~giu[1:]).sum())
    log('  Bo %s/%s manh nho hon %g ha' % (format(bo, ','), format(n, ','), min_ha))
    return giu[lab]


def _dong(mask, px_m, khoang_cach_m):
    from scipy.ndimage import distance_transform_edt
    if khoang_cach_m <= 0:
        return mask
    r = khoang_cach_m / 2.0
    gian = distance_transform_edt(~mask, sampling=px_m) <= r
    return distance_transform_edt(gian, sampling=px_m) > r


def _lap_lo(mask, px_m, max_lo_ha, log):
    from scipy.ndimage import binary_fill_holes, label
    if max_lo_ha is None or max_lo_ha < 0:
        return mask
    day = binary_fill_holes(mask)
    lo = day & ~mask
    if not lo.any():
        return mask
    if max_lo_ha == 0:
        log('  Lap toan bo lo hong: %.2f ha' % (int(lo.sum()) * px_m ** 2 / 1e4))
        return day
    lab, n = label(lo)
    dem = np.bincount(lab.ravel())
    dem[0] = 0
    nho = dem <= max_lo_ha * 10000.0 / (px_m ** 2)
    them = nho[lab] & lo
    log('  Lap %s/%s lo nho hon %g ha (%.2f ha)'
        % (format(int(nho[1:].sum()), ','), format(n, ','), max_lo_ha,
           int(them.sum()) * px_m ** 2 / 1e4))
    return mask | them


def _lon_nhat(mask, px_m, log):
    from scipy.ndimage import label
    lab, n = label(mask)
    if n <= 1:
        return mask
    dem = np.bincount(lab.ravel())
    dem[0] = 0
    k = int(dem.argmax())
    log('  %s vung sau khi gop -> giu vung lon nhat (%.2f ha), bo %s vung con lai'
        % (format(n, ','), dem[k] * px_m ** 2 / 1e4, format(n - 1, ',')))
    return lab == k


def gop_vung(goc, px_m, khoang_cach_m=30.0, min_manh_ha=0.05, max_lo_ha=0.5,
             chi_lon_nhat=True, log=print):
    """goc: mask bool cua lop rung  ->  mask bool cua VUNG ranh gioi."""
    if not goc.any():
        raise RuntimeError('Khong co pixel nao thuoc lop rung ngap man!')
    log('[VAO] Lop rung: %s px = %.2f ha'
        % (format(int(goc.sum()), ','), int(goc.sum()) * px_m ** 2 / 1e4))
    mask = _loc_manh_nho(goc, px_m, min_manh_ha, log)
    mask = _dong(mask, px_m, khoang_cach_m)
    log('  Gop cac manh cach nhau duoi %g m' % khoang_cach_m)
    mask = _lap_lo(mask, px_m, max_lo_ha, log)
    if chi_lon_nhat:
        mask = _lon_nhat(mask, px_m, log)
    if not mask.any():
        raise RuntimeError('Khong con vung nao sau khi loc!')
    return mask


# ── Vec-to hoa ────────────────────────────────────────────────────────────
def _he_toa_do(proj, log):
    """Do nguoc WKT khong ten ra ma EPSG de file .prj duoc nhan dung he toa do."""
    from osgeo import osr
    srs = osr.SpatialReference()
    srs.ImportFromWkt(proj)
    try:
        if srs.AutoIdentifyEPSG() != 0:
            for cand, do_tin in (srs.FindMatches() or []):
                if do_tin >= 70 and cand.GetAuthorityCode(None):
                    srs = cand
                    break
        ma = srs.GetAuthorityCode(None)
        if ma:
            s2 = osr.SpatialReference()
            if s2.ImportFromEPSG(int(ma)) == 0:
                srs = s2
                log('  He toa do: EPSG:%s — %s' % (ma, srs.GetName()))
    except Exception:
        pass
    return srs


def xuat_vector(mask, goc, gt, proj, output, don_gian_m=3.0, thuoc_tinh=None,
                log=print):
    """
    Vec-to hoa mask: MOI VUNG LIEN THONG thanh mot doi tuong rieng, kem dien
    tich vung, dien tich tan that va ty le lap day cua chinh vung do.
    """
    from osgeo import gdal, ogr
    from scipy.ndimage import label

    output = chuan_bi_duong_dan(output)
    px_m = abs(gt[1])
    ny, nx = mask.shape
    lab, n = label(mask)
    if n == 0:
        raise RuntimeError('Khong co vung nao de ghi ra file!')
    dt_vung = np.bincount(lab.ravel(), minlength=n + 1) * px_m ** 2 / 1e4
    dt_tan = np.bincount(lab[goc & mask].ravel(), minlength=n + 1) * px_m ** 2 / 1e4

    mem = gdal.GetDriverByName('MEM').Create('', nx, ny, 1, gdal.GDT_Int32)
    mem.SetGeoTransform(gt)
    mem.SetProjection(proj)
    b = mem.GetRasterBand(1)
    b.WriteArray(lab.astype(np.int32))
    b.SetNoDataValue(0)

    srs = _he_toa_do(proj, log)
    tmp_ds = ogr.GetDriverByName('Memory').CreateDataSource('t')
    tmp = tmp_ds.CreateLayer('t', srs=srs, geom_type=ogr.wkbPolygon)
    tmp.CreateField(ogr.FieldDefn('val', ogr.OFTInteger))
    gdal.Polygonize(b, b.GetMaskBand(), tmp, 0, [], callback=None)
    mem = None

    vung = []
    for f in tmp:
        k = f.GetField('val')
        if not k:
            continue
        g = f.GetGeometryRef()
        if g is None or g.IsEmpty():
            continue
        vung.append((int(k), g.Clone() if g.IsValid() else g.Buffer(0)))
    tmp_ds = None
    if not vung:
        raise RuntimeError('Vec-to hoa khong tra ve hinh hoc nao!')
    vung.sort(key=lambda t: -dt_vung[t[0]])

    ext = output.lower()
    drv_ten = ('GPKG' if ext.endswith('.gpkg') else
               'GeoJSON' if ext.endswith('.geojson') else 'ESRI Shapefile')
    drv = ogr.GetDriverByName(drv_ten)
    if drv is None:
        raise RuntimeError('GDAL khong co trinh ghi %s tren may nay.' % drv_ten)
    if os.path.exists(output):
        try:
            drv.DeleteDataSource(output)
        except Exception:
            os.remove(output)
    out = drv.CreateDataSource(output)
    if out is None:
        raise RuntimeError(
            'Khong tao duoc file ket qua:\n  %s\n'
            'Kiem tra thu muc co ton tai va co quyen ghi khong, hoac chon mot '
            'duong dan khac cho lop dau ra.' % output)
    lyr = out.CreateLayer('ranh_gioi_rnm', srs=srs, geom_type=ogr.wkbPolygon)
    truong = (('MA_VUNG', ogr.OFTInteger, 0), ('LOP', ogr.OFTString, 40),
              ('AREA_HA', ogr.OFTReal, 0), ('RNM_HA', ogr.OFTReal, 0),
              ('TY_LE', ogr.OFTReal, 0), ('CHU_VI_M', ogr.OFTReal, 0),
              ('GOP_M', ogr.OFTReal, 0), ('NGUONG_P', ogr.OFTReal, 0),
              ('NGUON', ogr.OFTString, 80), ('NGAY', ogr.OFTString, 20))
    for ten, typ, w in truong:
        fd = ogr.FieldDefn(ten, typ)
        if w:
            fd.SetWidth(w)
        lyr.CreateField(fd)

    tt = dict(thuoc_tinh or {})
    ngay = datetime.date.today().isoformat()
    tong_v = tong_t = 0.0
    for i, (k, g) in enumerate(vung, start=1):
        if don_gian_m > 0:
            g2 = g.Simplify(don_gian_m)
            if g2 is not None and not g2.IsEmpty():
                g = g2
        bien = g.Boundary()
        ty_le = dt_tan[k] / dt_vung[k] * 100 if dt_vung[k] else 0.0
        f = ogr.Feature(lyr.GetLayerDefn())
        f.SetGeometry(g)
        f.SetField('MA_VUNG', i)
        f.SetField('LOP', 'Rung ngap man')
        f.SetField('AREA_HA', round(float(dt_vung[k]), 4))
        f.SetField('RNM_HA', round(float(dt_tan[k]), 4))
        f.SetField('TY_LE', round(float(ty_le), 2))
        f.SetField('CHU_VI_M', round(bien.Length() if bien else 0.0, 2))
        f.SetField('GOP_M', float(tt.get('gop_m', 0)))
        f.SetField('NGUONG_P', float(tt.get('nguong_p', 0)))
        f.SetField('NGUON', str(tt.get('nguon', ''))[:80])
        f.SetField('NGAY', ngay)
        lyr.CreateFeature(f)
        tong_v += float(dt_vung[k])
        tong_t += float(dt_tan[k])
    out.FlushCache()
    out = None

    log('[RA ] %d vung  |  Dien tich vung %.2f ha  |  Tan that %.2f ha  |  '
        'Ty le lap day %.1f %%'
        % (len(vung), tong_v, tong_t, tong_t / tong_v * 100 if tong_v else 0))
    ghi_qml_vector(output)
    return {'so_vung': len(vung), 'AREA_HA': tong_v, 'RNM_HA': tong_t,
            'TY_LE': tong_t / tong_v * 100 if tong_v else 0.0}


QML_VUNG = (
    "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n"
    '<qgis version="3.0" styleCategories="AllStyleCategories">\n'
    ' <renderer-v2 type="singleSymbol">\n'
    '  <symbols>\n'
    '   <symbol name="0" type="fill" alpha="0.55">\n'
    '    <layer class="SimpleFill">\n'
    '     <Option type="Map">\n'
    '      <Option name="color" type="QString" value="%s"/>\n'
    '      <Option name="style" type="QString" value="solid"/>\n'
    '      <Option name="outline_color" type="QString" value="%s"/>\n'
    '      <Option name="outline_width" type="QString" value="0.8"/>\n'
    '      <Option name="outline_style" type="QString" value="solid"/>\n'
    '     </Option>\n'
    '    </layer>\n'
    '   </symbol>\n'
    '  </symbols>\n'
    ' </renderer-v2>\n'
    '</qgis>') % (MAU_RNM, MAU_RNM)


def ghi_qml_vector(output):
    try:
        with open(os.path.splitext(output)[0] + '.qml', 'w',
                  encoding='utf-8') as f:
            f.write(QML_VUNG)
    except Exception:
        pass
