# -*- coding: utf-8 -*-
"""
Noi buoc chuan hoa hinh hoc voi KET QUA PHAN LOAI.

Thuat toan 5 neu chi lam hinh hoc thuan tuy thi khong biet cho nao la bien:
no lap ca vung biern nam lot trong ranh gioi, va giu ca nhung dam noi giua
bien. Module nay doc lai chinh anh phan loai (hoac anh xac suat) ma thuat
toan 1/2 sinh ra, suy ra mat bien tu do, roi tra loi hai cau hoi:

  1. Vung nay co bi BIEN BAO QUANH khong -> neu co thi bo di
  2. Lo hong nay co phai MAT BIEN khong  -> neu phai thi dung lap

Mat bien lay tu dau: tu ban 1.2, thuat toan 1 va 2 ghi thang ket qua cua buoc
rang buoc vao anh phan loai duoi dang lop rieng mang gia tri 3 — do la mat
bien ma chinh buoc rang buoc da suy ra bang dac trung ket cau va do sang. Doc
lai gia tri 3 la co ngay mat bien dung, khong phai doan lai.

Anh cu (ban 1.1 tro xuong) khong co gia tri 3 thi dung cach thay the: lay
khoi khong-phai-rung lon nhat cham bien anh. Cach nay gop ca dat lan bien lam
mot nen chi nhan ra duoc vung noi tach roi, khong xet duoc lo hong.
"""

import numpy as np

MA_BIEN = 3      # gia tri lop "mat bien suy ra" trong anh phan loai


def doc_anh_lop(raster_path, ma_rung=1, nguong_xs=0.41, log=print):
    """
    Doc anh phan loai hoac anh xac suat -> mat na bien.

    Tra ve dict: bien, hop_le, rung, gt, proj, nx, ny, px_m
    """
    from osgeo import gdal
    from scipy.ndimage import label, generate_binary_structure

    ds = gdal.Open(raster_path)
    if ds is None:
        raise RuntimeError('Khong mo duoc anh phan loai: %s' % raster_path)
    nhieu_kenh = ds.RasterCount >= 3
    ds = None if nhieu_kenh else ds
    if nhieu_kenh:
        return None      # de ben goi chuyen sang duong doc_anh_goc()

    b = ds.GetRasterBand(1)
    arr = b.ReadAsArray()
    gt, proj = ds.GetGeoTransform(), ds.GetProjection()
    nx, ny = ds.RasterXSize, ds.RasterYSize
    nodata = b.GetNoDataValue()
    ds = None

    la_xac_suat = (arr.dtype.kind == 'f' and float(np.nanmax(arr)) <= 1.001)
    if la_xac_suat:
        hop_le = np.isfinite(arr)
        if nodata is not None:
            hop_le &= arr != nodata
        rung = hop_le & (arr >= nguong_xs)
        log('  Anh xac suat, coi p >= %.2f la rung' % nguong_xs)
    else:
        hop_le = arr != (0 if nodata is None else nodata)
        rung = hop_le & (arr == ma_rung)
        log('  Anh phan loai, ma lop rung = %d' % ma_rung)
    if not hop_le.any():
        raise RuntimeError('Anh phan loai rong.')

    # Duong tot nhat: anh do thuat toan 1/2 ban 1.2 tro len ghi san lop
    # "mat bien suy ra" o gia tri 3, tinh bang ca dac trung anh nen dung han.
    co_lop_bien = (not la_xac_suat) and bool((arr == MA_BIEN).any())
    st = generate_binary_structure(2, 1)
    if co_lop_bien:
        bien = hop_le & (arr == MA_BIEN)
        log('  Doc thang lop "mat bien" (gia tri %d) co san trong anh: '
            '%.1f %% dien tich anh'
            % (MA_BIEN, bien.sum() / max(hop_le.sum(), 1) * 100))
    else:
        # Anh cu hoac anh chay khong bat rang buoc: khong biet dau la bien.
        # Cach thay the — lay khoi khong-phai-rung lon nhat cham bien anh —
        # gop ca dat lan bien lam mot, nen chi dung de nhan ra nhung vung
        # NOI TACH ROI, khong dung de xet lo hong.
        nen = hop_le & ~rung
        lab, n = label(nen, structure=st)
        bien = np.zeros_like(nen)
        if n:
            dem = np.bincount(lab.ravel())
            dem[0] = 0
            vien = set(np.unique(np.concatenate(
                [lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
            vien.discard(0)
            ung_vien = [i for i in range(1, len(dem)) if i in vien]
            if ung_vien:
                k = max(ung_vien, key=lambda i: dem[i])
                bien = lab == k
        log('  Anh nay KHONG co lop mat bien rieng (gia tri %d), nen chi dung '
            'duoc cach thay the: coi khoi khong-phai-rung lon nhat cham bien '
            'anh la "ben ngoai". Cach nay nhan ra duoc vung noi tach roi nhung '
            'khong phan biet duoc dat voi bien.' % MA_BIEN)
        log('  Muon chinh xac hon: chay lai thuat toan 1 hoac 2 ban 1.2 tro '
            'len, bat rang buoc mat bien, va lay anh phan loai moi.')
    px_m = abs(gt[1])
    return {'bien': bien, 'hop_le': hop_le, 'rung': rung, 'gt': gt,
            'proj': proj, 'nx': nx, 'ny': ny, 'px_m': px_m,
            'co_lop_bien': co_lop_bien}


def _burn(parts_wkt, thong_tin):
    """Ve cac vung vao luoi pixel cua anh phan loai, gia tri = so thu tu."""
    from osgeo import gdal, ogr, osr
    srs = osr.SpatialReference()
    srs.ImportFromWkt(thong_tin['proj'])
    src = ogr.GetDriverByName('Memory').CreateDataSource('m')
    lyr = src.CreateLayer('p', srs=srs, geom_type=ogr.wkbPolygon)
    lyr.CreateField(ogr.FieldDefn('ma', ogr.OFTInteger))
    for i, wkt in enumerate(parts_wkt, start=1):
        g = ogr.CreateGeometryFromWkt(wkt)
        if g is None:
            continue
        f = ogr.Feature(lyr.GetLayerDefn())
        f.SetGeometry(g)
        f.SetField('ma', i)
        lyr.CreateFeature(f)
    mem = gdal.GetDriverByName('MEM').Create(
        '', thong_tin['nx'], thong_tin['ny'], 1, gdal.GDT_Int32)
    mem.SetGeoTransform(thong_tin['gt'])
    mem.SetProjection(thong_tin['proj'])
    gdal.RasterizeLayer(mem, [1], lyr, options=['ATTRIBUTE=ma'])
    arr = mem.GetRasterBand(1).ReadAsArray()
    mem = None
    src = None
    return arr


def vung_bi_bien_bao_quanh(parts_wkt, thong_tin, dat_toi_thieu_ha=0.5,
                           log=print):
    """
    Tra ve tap so thu tu (bat dau tu 1) cua nhung vung bi BIEN BAO QUANH.

    Cach xet: bo mat bien ra, phan con lai vo thanh tung khoi lien thong. Mot
    vung dinh vao khoi nao thi nhin khoi do — neu ngoai chinh vung ay ra, khoi
    khong con lay noi `dat_toi_thieu_ha` dat hay bai nao khac, tuc chung quanh
    toan bien, thi vung do bi bo.

    Dai rung chinh vi the luon duoc giu: phia trong no dinh vao ca vung dat
    trong de, khoi lien thong rong hang nghin ha.
    """
    from scipy.ndimage import label, generate_binary_structure
    st = generate_binary_structure(2, 1)

    lab_poly = _burn(parts_wkt, thong_tin)
    co_ve = lab_poly > 0
    if not co_ve.any():
        log('  [BIEN] Khong ve duoc vung nao len luoi anh, bo qua buoc nay.')
        return set()

    dat = thong_tin['hop_le'] & ~thong_tin['bien']
    lb, n = label(dat, structure=st)
    if n == 0:
        return set()

    px_ha = thong_tin['px_m'] ** 2 / 1e4
    nguong_px = dat_toi_thieu_ha / px_ha

    # Dat khong thuoc vung nao, dem theo tung khoi lien thong
    m_dat_khac = (lb > 0) & (lab_poly == 0)
    dem_dat = np.bincount(lb[m_dat_khac].ravel(), minlength=n + 1)

    # Moi vung dinh vao khoi nao: lay khoi chiem nhieu pixel nhat
    npart = int(lab_poly.max())
    m = co_ve & (lb > 0)
    if not m.any():
        return set()
    key = lb[m].astype(np.int64) * (npart + 1) + lab_poly[m].astype(np.int64)
    u, c = np.unique(key, return_counts=True)
    tot = {}
    for k, so in zip(u, c):
        khoi, vung = int(k // (npart + 1)), int(k % (npart + 1))
        if vung and so > tot.get(vung, (0, 0))[1]:
            tot[vung] = (khoi, so)

    bo = set()
    for vung, (khoi, _) in tot.items():
        if dem_dat[khoi] < nguong_px:
            bo.add(vung)
    if bo:
        log('  [BIEN] %d vung bi bien bao quanh (chung quanh khong co noi '
            '%.2f ha dat hay bai) -> bo' % (len(bo), dat_toi_thieu_ha))
    else:
        log('  [BIEN] Khong vung nao bi bien bao quanh.')
    return bo


def ty_le_bien(geom, thong_tin, so_diem=28):
    """Ti le dien tich mat bien ben trong mot hinh, lay mau tren luoi diem."""
    from qgis.core import QgsPointXY
    bb = geom.boundingBox()
    gt = thong_tin['gt']
    bien, nx, ny = thong_tin['bien'], thong_tin['nx'], thong_tin['ny']
    xs = np.linspace(bb.xMinimum(), bb.xMaximum(), so_diem)
    ys = np.linspace(bb.yMinimum(), bb.yMaximum(), so_diem)
    trong, la_bien = 0, 0
    for x in xs:
        for y in ys:
            if not geom.contains(QgsPointXY(float(x), float(y))):
                continue
            c = int((x - gt[0]) / gt[1])
            r = int((y - gt[3]) / gt[5])
            if 0 <= r < ny and 0 <= c < nx:
                trong += 1
                if bien[r, c]:
                    la_bien += 1
    if trong < 4:
        return 0.0
    return la_bien / float(trong)


def _diem_anh(x, y, gt):
    return int((y - gt[3]) / gt[5]), int((x - gt[0]) / gt[1])


def vung_bi_bien_ngan(geoms, thong_tin, chinh=0, nguong_m=50.0, log=print):
    """
    Bo nhung vung ma duong noi toi DAI RUNG CHINH phai cat qua bien.

    Vi sao can them luat nay: mot dam rung nam han ben kia vung bien van co the
    "khong bi bien bao quanh" theo nghia lien thong, vi no noi vong ra ngoai
    qua dai nuoc duc ma mo hinh xep vao lop 2. Nhung nhin ban do thi ai cung
    thay no o ngoai bien. Phep do o day don gian: keo doan thang ngan nhat tu
    vung do toi dai rung chinh, di doc doan ay va dem xem no di qua bao nhieu
    met mat bien. Qua nguong thi bo.

    geoms: danh sach QgsGeometry DA CHUYEN ve he toa do cua anh phan loai.
    chinh: chi so cua dai rung chinh trong danh sach (thuong la 0 — vung lon
    nhat). Tra ve tap so thu tu 1-based can bo.
    """
    if nguong_m <= 0 or len(geoms) < 2:
        return set()
    bien, gt = thong_tin['bien'], thong_tin['gt']
    ny, nx = bien.shape
    px_m = thong_tin['px_m']
    goc = geoms[chinh]
    bo, xa_nhat = set(), 0.0
    for i, g in enumerate(geoms):
        if i == chinh:
            continue
        duong = g.shortestLine(goc)
        if duong is None or duong.isEmpty():
            continue
        dd = duong.asPolyline()
        if len(dd) < 2:
            continue
        p0, p1 = dd[0], dd[-1]
        dai = ((p1.x() - p0.x()) ** 2 + (p1.y() - p0.y()) ** 2) ** 0.5
        if dai <= 0:
            continue
        n = max(int(dai / (px_m * 0.5)), 1)
        dem = 0
        for k in range(n + 1):
            t = k / float(n)
            r, c = _diem_anh(p0.x() + (p1.x() - p0.x()) * t,
                             p0.y() + (p1.y() - p0.y()) * t, gt)
            if 0 <= r < ny and 0 <= c < nx and bien[r, c]:
                dem += 1
        met_bien = dem * dai / (n + 1)
        xa_nhat = max(xa_nhat, met_bien)
        if met_bien > nguong_m:
            bo.add(i + 1)
    if bo:
        log('  [BIEN] %d vung bi bien ngan cach voi dai rung chinh qua %.0f m '
            '-> bo (xa nhat %.0f m bien)' % (len(bo), nguong_m, xa_nhat))
    else:
        log('  [BIEN] Khong vung nao bi bien ngan cach qua %.0f m '
            '(nhieu nhat %.0f m).' % (nguong_m, xa_nhat))
    return bo


def dem_rung_trong_vung(parts_wkt, thong_tin):
    """
    Dem dien tich TAN THAT (ha) cua tung vung: so pixel dung lop rung nam
    trong vung do, lay tu chinh anh phan loai.

    Nho vay lop ket qua cua thuat toan 5 van co truong RNM_HA de bao cao dien
    tich rung, khong phai quay lai lop cua thuat toan 1.
    """
    lab = _burn(parts_wkt, thong_tin)
    n = len(parts_wkt)
    m = (lab > 0) & thong_tin['rung']
    dem = np.bincount(lab[m].ravel(), minlength=n + 1)
    ha = thong_tin['px_m'] ** 2 / 1e4
    return [float(dem[i] * ha) if i < len(dem) else 0.0
            for i in range(1, n + 1)]


def doc_anh_goc(raster_path, tile=1024, log=print):
    """
    Duong thu hai: nguoi dung dua thang ANH VE TINH GOC (3 kenh) vao.

    Khi do khong co san lop mat bien, nhung van suy ra duoc: mat bien chi can
    ba dac trung cua chinh anh — ket cau cua so 61 px, chi so xanh du va do
    sang tuong doi — chu khong can den mo hinh. Tinh ba thu ay mat vai chuc
    giay, khong phai bon phut nhu chay lai ca mo hinh.

    Tra ve dict giong doc_anh_lop nhung chua co 'bien': phai goi tiep
    suy_bien_tu_anh_goc() sau khi da ve cac vung len luoi.
    """
    from osgeo import gdal
    from scipy.ndimage import uniform_filter
    from .dac_trung import HALO, EPS, _local_std, do_sang_trung_vi

    ds = gdal.Open(raster_path)
    if ds is None:
        raise RuntimeError('Khong mo duoc anh: %s' % raster_path)
    nx, ny = ds.RasterXSize, ds.RasterYSize
    gt, proj = ds.GetGeoTransform(), ds.GetProjection()
    med = do_sang_trung_vi(ds)
    log('  Anh ve tinh goc %d x %d px, trung vi do sang %.4f' % (nx, ny, med))
    log('  Tu tinh ba dac trung de suy ra mat bien (khong chay lai mo hinh)...')

    tex = np.zeros((ny, nx), np.float32)
    exg = np.zeros((ny, nx), np.float32)
    brel = np.zeros((ny, nx), np.float32)
    hop_le = np.zeros((ny, nx), bool)
    for y0 in range(0, ny, tile):
        for x0 in range(0, nx, tile):
            w, h = min(tile, nx - x0), min(tile, ny - y0)
            rx0, ry0 = max(0, x0 - HALO), max(0, y0 - HALO)
            rx1, ry1 = min(nx, x0 + w + HALO), min(ny, y0 + h + HALO)
            blk = np.stack([ds.GetRasterBand(i).ReadAsArray(
                rx0, ry0, rx1 - rx0, ry1 - ry0) for i in (1, 2, 3)],
                axis=2).astype(np.float32)
            tot = blk.sum(axis=2) + EPS
            r, g, b = blk[:, :, 0] / tot, blk[:, :, 1] / tot, blk[:, :, 2] / tot
            e = 2.0 * g - r - b
            br = (tot / 3.0 / 255.0) / max(med, EPS)
            t = _local_std(g, 61)
            sy, sx = y0 - ry0, x0 - rx0
            tex[y0:y0 + h, x0:x0 + w] = t[sy:sy + h, sx:sx + w]
            exg[y0:y0 + h, x0:x0 + w] = e[sy:sy + h, sx:sx + w]
            brel[y0:y0 + h, x0:x0 + w] = br[sy:sy + h, sx:sx + w]
            core = blk[sy:sy + h, sx:sx + w]
            hop_le[y0:y0 + h, x0:x0 + w] = ~(
                (core[:, :, 0] == 0) & (core[:, :, 1] == 0)
                & (core[:, :, 2] == 0))
    ds = None
    return {'tex61': tex, 'exg': exg, 'brel': brel, 'hop_le': hop_le,
            'gt': gt, 'proj': proj, 'nx': nx, 'ny': ny, 'px_m': abs(gt[1]),
            'bien': None, 'rung': None, 'co_lop_bien': True,
            'tu_anh_goc': True}


def suy_bien_tu_anh_goc(thong_tin, parts_wkt, so_vong=4, mo=3, log=print):
    """
    Suy ra mat bien tu anh goc, lay chinh cac VUNG RANH GIOI lam "phan rung".

    Dung dung thuat toan cua buoc rang buoc trong thuat toan 1: vung mam la
    phan tron nhat cua be mat khong phai rung co cham bien anh, nguong lay tu
    phan vi cua chinh vung mam, roi loang ra.
    """
    from . import rang_buoc as RB
    lab = _burn(parts_wkt, thong_tin)
    rnm = lab > 0
    hop_le = thong_tin['hop_le']
    bien = None
    for v in range(so_vong):
        b, _ = RB.suy_ra_mat_bien(rnm, hop_le, thong_tin['tex61'],
                                  thong_tin['exg'], brel=thong_tin['brel'],
                                  mo=mo, log=(log if v == 0 else lambda *a: None))
        if b is None:
            break
        bien = b
        doi = b & rnm
        if not doi.any():
            break
        rnm = rnm & ~doi
    if bien is None:
        log('  [BIEN] Khong suy duoc mat bien tu anh nay.')
        bien = np.zeros_like(hop_le)
    else:
        log('  [BIEN] Mat bien suy ra tu anh goc: %.1f %% dien tich anh'
            % (bien.sum() / max(hop_le.sum(), 1) * 100))
    thong_tin['bien'] = bien
    thong_tin['rung'] = None
    return bien
