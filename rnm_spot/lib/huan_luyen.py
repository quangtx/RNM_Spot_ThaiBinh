# -*- coding: utf-8 -*-
"""
Huan luyen lai mo hinh tu lop mau co giam sat, kem KIEM DINH TRUNG THUC.

Ba phep kiem dinh, tu de den kho:
  1. Chuyen thoi diem : hoc anh nay, do tren anh kia (cung vi tri)
  2. Chuyen vi tri    : GroupKFold theo o mau (cung thoi diem)
  3. Chuyen ca hai    : khac vi tri VA khac thoi diem  <- con so dang tin nhat

Muc 3 moi la con so dung de bao cao. Chia ngau nhien theo pixel se cho ra
nhung con so 99 % vo nghia, vi cac pixel canh nhau trong cung mot o mau gan
nhu giong het nhau: mo hinh chi viec nho lai.

Lop mau la lop polygon co cac truong:
  class_id  (so nguyen, 3 = rung ngap man neu dung bang 5 lop)
  img_id    (chuoi, khop voi ma anh khai bao khi chay)
  note      (tuy chon, chua ma o dang "c011" de gom nhom theo o mau)
"""

import numpy as np

from .dac_trung import FEAT_NAMES, BLOCK, tinh_dac_trung, do_sang_trung_vi
from .tien_ich import chuan_bi_duong_dan


def doc_mau(vector_path, layer_name, rasters, log=print):
    """rasters: {img_id: duong_dan}. Tra ve X, y, g_o, g_anh (moi hang 1 px)."""
    from osgeo import gdal, ogr

    src = ogr.Open(vector_path)
    if src is None:
        raise RuntimeError('Khong mo duoc lop mau: %s' % vector_path)
    lyr = src.GetLayerByName(layer_name) if layer_name else src.GetLayer(0)
    if lyr is None:
        raise RuntimeError('Khong tim thay lop %s' % layer_name)

    hs = {}
    for img_id, path in rasters.items():
        ds = gdal.Open(path)
        if ds is None:
            raise RuntimeError('Khong mo duoc anh: %s' % path)
        hs[img_id] = {'ds': ds, 'gt': ds.GetGeoTransform(),
                      'med': do_sang_trung_vi(ds),
                      'nx': ds.RasterXSize, 'ny': ds.RasterYSize}
        log('  %s: trung vi do sang %.4f' % (img_id, hs[img_id]['med']))

    X, y, go, ga, bo = [], [], [], [], 0
    for feat in lyr:
        k = feat.GetField('class_id')
        img_id = feat.GetField('img_id')
        if k is None or k <= 0 or img_id not in hs:
            bo += 1
            continue
        geom = feat.GetGeometryRef()
        if geom is None or geom.IsEmpty():
            bo += 1
            continue
        xmin, xmax, ymin, ymax = geom.GetEnvelope()
        h = hs[img_id]
        gt = h['gt']
        c0 = int(round((xmin - gt[0]) / gt[1]))
        c1 = int(round((xmax - gt[0]) / gt[1])) - 1
        r0 = int(round((ymax - gt[3]) / gt[5]))
        r1 = int(round((ymin - gt[3]) / gt[5])) - 1
        if c1 < c0 or r1 < r0:
            bo += 1
            continue

        cr, rr = (c0 + c1) // 2, (r0 + r1) // 2
        half = BLOCK // 2
        bc0, br0 = cr - half, rr - half
        if bc0 < 0 or br0 < 0 or bc0 + BLOCK > h['nx'] or br0 + BLOCK > h['ny']:
            bo += 1
            continue
        block = np.stack([h['ds'].GetRasterBand(i).ReadAsArray(
            bc0, br0, BLOCK, BLOCK) for i in (1, 2, 3)], axis=2)
        if (block.sum(axis=2) == 0).all():
            bo += 1
            continue

        F = tinh_dac_trung(block, h['med'])
        iy0, ix0 = r0 - br0, c0 - bc0
        px = F[iy0:iy0 + (r1 - r0 + 1),
               ix0:ix0 + (c1 - c0 + 1)].reshape(-1, len(FEAT_NAMES))

        # Ma o nam trong note dang "o 12 · c011 · nguon"; khong co thi lay
        # toa do pixel lam ma nhom, de GroupKFold van tach duoc theo vi tri.
        parts = [p.strip() for p in (feat.GetField('note') or '').split('·')]
        cell = next((p for p in parts
                     if len(p) > 1 and p[0] == 'c' and p[1:].isdigit()),
                    '%d_%d' % (cr, rr))

        X.append(px)
        y.append(np.full(len(px), k, dtype=np.int16))
        go.append(np.array([cell] * len(px)))
        ga.append(np.array([img_id] * len(px)))

    for h in hs.values():
        h['ds'] = None
    src = None
    if not X:
        raise RuntimeError('Khong doc duoc mau nao!')
    if bo:
        log('  Bo qua %d polygon (nhan 0, ngoai anh, hoac khong hop le)' % bo)
    return (np.vstack(X), np.concatenate(y),
            np.concatenate(go), np.concatenate(ga))


def huan_luyen(vector_path, layer_name, rasters, model_path, nhi_phan=True,
               lop_rung=3, n_trees=300, min_leaf=2, log=print):
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import (accuracy_score, classification_report,
                                 confusion_matrix, cohen_kappa_score)
    from sklearn.model_selection import GroupKFold
    import joblib

    log('Doc mau...')
    X, y5, go, ga = doc_mau(vector_path, layer_name, rasters, log=log)
    if nhi_phan:
        y = np.where(y5 == lop_rung, 1, 2).astype(np.int16)
        lop_rnm = 1
        log('\n  Dua ve NHI PHAN: lop %d -> 1 (rung), con lai -> 2' % lop_rung)
    else:
        y = y5
        lop_rnm = lop_rung
    lop = sorted(np.unique(y).tolist())
    log('  %s pixel mau  |  %s o  |  %d lop: %s'
        % (format(len(y), ','), format(len(np.unique(go)), ','), len(lop), lop))
    for k in lop:
        log('    lop %d: %7s px  (%3d o)'
            % (k, format(int((y == k).sum()), ','),
               len(np.unique(go[y == k]))))
    if len(lop) < 2:
        raise RuntimeError('Lop mau chi co mot lop, khong huan luyen duoc.')

    def rf():
        return RandomForestClassifier(
            n_estimators=n_trees, min_samples_leaf=min_leaf,
            class_weight='balanced_subsample', n_jobs=-1, random_state=42)

    def bao_cao(ten, yt, yp):
        oa, kp = accuracy_score(yt, yp), cohen_kappa_score(yt, yp)
        log('\n[%s]  OA %.1f %%   Kappa %.3f' % (ten, oa * 100, kp))
        labs = sorted(set(yt.tolist()) | set(yp.tolist()))
        log(classification_report(yt, yp, labels=labs, zero_division=0,
                                  digits=3))
        cm = confusion_matrix(yt, yp, labels=labs)
        log('  Ma tran nham lan (hang = thuc te, cot = du doan)')
        log('        ' + ''.join('%9d' % c for c in labs))
        for i, c in enumerate(labs):
            log('  %4d  ' % c + ''.join('%9s' % format(v, ',') for v in cm[i]))
        return oa, kp

    ket_qua = {}
    anh = sorted(np.unique(ga).tolist())
    n_fold = min(5, len(np.unique(go)))

    if len(anh) >= 2:
        for a, b in ((anh[0], anh[1]), (anh[1], anh[0])):
            tr, te = ga == a, ga == b
            if tr.sum() and te.sum() and len(np.unique(y[tr])) > 1:
                m = rf().fit(X[tr], y[tr])
                ket_qua['thoi_diem_%s->%s' % (a, b)] = bao_cao(
                    '1. Chuyen thoi diem: hoc %s -> do %s' % (a, b),
                    y[te], m.predict(X[te]))

    if n_fold >= 2:
        yp = np.empty_like(y)
        for tr, te in GroupKFold(n_splits=n_fold).split(X, y, groups=go):
            yp[te] = rf().fit(X[tr], y[tr]).predict(X[te])
        ket_qua['vi_tri'] = bao_cao(
            '2. Chuyen vi tri: GroupKFold %d lop theo o mau' % n_fold, y, yp)

    if len(anh) >= 2 and n_fold >= 2:
        yt_all, yp_all = [], []
        for tr, te in GroupKFold(n_splits=n_fold).split(X, y, groups=go):
            tr = tr[ga[tr] == anh[0]]
            te = te[ga[te] == anh[1]]
            if not len(tr) or not len(te) or len(np.unique(y[tr])) < 2:
                continue
            yp_all.append(rf().fit(X[tr], y[tr]).predict(X[te]))
            yt_all.append(y[te])
        if yt_all:
            ket_qua['ca_hai'] = bao_cao(
                '3. Chuyen CA HAI: hoc o khac + anh %s -> do anh %s'
                % (anh[0], anh[1]),
                np.concatenate(yt_all), np.concatenate(yp_all))

    log('\nHuan luyen mo hinh cuoi tren toan bo mau...')
    final = rf().fit(X, y)
    log('\n[TAM QUAN TRONG DAC TRUNG]')
    for ten, imp in sorted(zip(FEAT_NAMES, final.feature_importances_),
                           key=lambda t: -t[1]):
        log('  %-13s %.4f  %s' % (ten, imp, '#' * int(imp * 60)))

    model_path = chuan_bi_duong_dan(model_path)
    joblib.dump({
        'model': final, 'features': FEAT_NAMES, 'block': BLOCK,
        'classes': lop, 'lop_rnm': lop_rnm, 'nhi_phan': bool(nhi_phan),
        'n_pixel': int(len(y)), 'n_o': int(len(np.unique(go))),
        'anh_huan_luyen': anh,
        'ket_qua_kiem_dinh': {k: {'OA': float(v[0]), 'Kappa': float(v[1])}
                              for k, v in ket_qua.items()},
    }, model_path, compress=('zlib', 6))
    log('\n[XONG] Mo hinh: %s' % model_path)
    return ket_qua
