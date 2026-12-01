# -*- coding: utf-8 -*-
"""
Quy trinh day du: anh RGB  ->  lop ranh gioi rung ngap man.

    xac suat RNM tung pixel  (Random Forest, 22 dac trung bat bien)
      -> cat nguong: mot nguong, hoac TRE HAI NGUONG (khuyen dung)
      -> rang buoc mat bien tu suy ra + neo bo  (bo rung "moc giua bien")
      -> gop manh thanh vung, lap lo, lam muot
      -> ghi lop vector ranh gioi + anh phan loai (tuy chon)

TRE HAI NGUONG lam gi: chi giu nhung mang co LOI CHAC CHAN (p >= nguong cao),
roi tu loi do loang ra den nguong thap. Mot vat nuoc duc co xac suat lung
chung quanh 0,45 se bi bo ca mang vi khong co loi nao; trong khi mep rung that,
von dinh vao loi chac chan, lai duoc giu den tan nguong thap nen ranh gioi lien
lac hon. Mot nguong duy nhat khong lam duoc ca hai viec do cung luc.

Ham o day khong phu thuoc gi vao giao dien QGIS nen chay headless duoc.
"""

import os
import numpy as np

from . import mo_hinh as MH
from . import rang_buoc as RB
from . import vung as VG


def tre_hai_nguong(p, hop_le, nguong_cao, nguong_thap):
    """Giu cac manh cua {p >= thap} co it nhat mot pixel {p >= cao}."""
    from scipy.ndimage import label, generate_binary_structure
    st = generate_binary_structure(2, 1)
    yeu = hop_le & (p >= nguong_thap)
    lab, n = label(yeu, structure=st)
    if n == 0:
        return yeu
    giu = np.zeros(n + 1, bool)
    giu[np.unique(lab[hop_le & (p >= nguong_cao)])] = True
    giu[0] = False
    return giu[lab]


def phan_loai_rnm(raster_path, bundle, nguong_p=MH.NGUONG_MAC_DINH,
                  nguong_cao=MH.NGUONG_CAO_MAC_DINH, dung_rang_buoc=True,
                  neo_bo=True, tile=1024, so_vong=4, mo=3,
                  log=print, tien_do=None, huy=None, tien_do_toi=70):
    """Tra ve dict: rnm (mask bool), p, hop_le, gt, proj, px_m, n_bo_bien."""
    kq = MH.xac_suat_rnm(raster_path, bundle, tile=tile,
                         giu_dac_trung=dung_rang_buoc, log=log,
                         tien_do=tien_do, huy=huy, tien_do_toi=tien_do_toi)
    if kq is None:
        return None

    px_m = kq['px_m']
    ha = px_m * px_m / 1e4
    if nguong_cao and nguong_cao > nguong_p:
        rnm = tre_hai_nguong(kq['p'], kq['hop_le'], nguong_cao, nguong_p)
        log('  Tre hai nguong: loi p >= %.2f, loang den p >= %.2f -> %s px '
            '= %.1f ha' % (nguong_cao, nguong_p, format(int(rnm.sum()), ','),
                           rnm.sum() * ha))
    else:
        rnm = (kq['p'] >= nguong_p) & kq['hop_le']
        log('  Nguong xac suat p >= %.2f: %s px = %.1f ha'
            % (nguong_p, format(int(rnm.sum()), ','), rnm.sum() * ha))

    n_bo = 0
    if dung_rang_buoc:
        log('\nAp rang buoc "ngoai bien la nuoc het" (tu suy ra mat bien)...')
        rnm, bien, n_bo = RB.ap_rang_buoc_bien(
            rnm, kq['hop_le'], kq['tex61'], kq['exg'], brel=kq.get('brel'),
            so_vong=so_vong, mo=mo, px_m=px_m, neo=neo_bo, log=log)
        if n_bo:
            log('  -> bo tong cong %s px (%.1f ha) khoi lop rung'
                % (format(n_bo, ','), n_bo * ha))
        kq['bien'] = bien
        kq['tex61'] = kq['exg'] = kq['brel'] = None
    kq['rnm'] = rnm
    kq['n_bo_bien'] = n_bo
    return kq


def ghi_anh_phan_loai(kq, duong_dan, log=print):
    """
    Ghi anh ket qua ba gia tri:
        1 = rung ngap man
        2 = khong phai rung (dat, bai, ao dam, nuoc trong de)
        3 = MAT BIEN do buoc rang buoc suy ra
        0 = ngoai anh

    Gia tri 3 la cho de thuat toan 5 biet dau la bien ma bo nhung vung noi
    giua bien va giu nguyen nhung vung nuoc lot ben trong ranh gioi. Khong
    chay rang buoc thi khong co gia tri 3, anh tro lai dang nhi phan cu.
    """
    arr = np.where(kq['rnm'], 1, np.where(kq['hop_le'], 2, 0)).astype(np.uint8)
    bien = kq.get('bien')
    if bien is not None:
        arr[(arr == 2) & bien] = 3
    MH.ghi_raster(duong_dan, arr, kq['gt'], kq['proj'], nodata=0,
                  mo_ta='RNM nhi phan')
    MH.ghi_qml(duong_dan)
    log('  Anh phan loai: %s' % duong_dan)
    return duong_dan


def ranh_gioi_rnm(raster_path, output_vector, model_path=None,
                  nguong_p=MH.NGUONG_MAC_DINH,
                  nguong_cao=MH.NGUONG_CAO_MAC_DINH, dung_rang_buoc=True,
                  neo_bo=True, tile=1024, khoang_cach_m=30.0, min_manh_ha=0.05,
                  max_lo_ha=0.5, chi_lon_nhat=True, don_gian_m=3.0,
                  output_raster=None, output_prob=None, log=print,
                  tien_do=None, huy=None):
    """Chay tron ven tu anh RGB den lop ranh gioi. Tra ve dict thong ke."""
    duong_dan = MH.duong_dan_mo_hinh(model_path)
    bundle = MH.nap_mo_hinh(duong_dan, log=log)

    log('\nPhan loai anh...')
    kq = phan_loai_rnm(raster_path, bundle, nguong_p=nguong_p,
                       nguong_cao=nguong_cao, dung_rang_buoc=dung_rang_buoc,
                       neo_bo=neo_bo, tile=tile, log=log,
                       tien_do=tien_do, huy=huy, tien_do_toi=70)
    if kq is None:
        return None

    if output_prob:
        MH.ghi_raster(output_prob, kq['p'], kq['gt'], kq['proj'], nodata=None,
                      mo_ta='Xac suat RNM')
        log('  Anh xac suat: %s' % output_prob)
    if output_raster:
        ghi_anh_phan_loai(kq, output_raster, log=log)
    if tien_do:
        tien_do(78)

    log('\nGop manh thanh vung ranh gioi...')
    mask = VG.gop_vung(kq['rnm'], kq['px_m'], khoang_cach_m=khoang_cach_m,
                       min_manh_ha=min_manh_ha, max_lo_ha=max_lo_ha,
                       chi_lon_nhat=chi_lon_nhat, log=log)
    if tien_do:
        tien_do(90)

    log('\nVec-to hoa...')
    tk = VG.xuat_vector(mask, kq['rnm'], kq['gt'], kq['proj'], output_vector,
                        don_gian_m=don_gian_m,
                        thuoc_tinh={'gop_m': khoang_cach_m,
                                    'nguong_p': nguong_p,
                                    'nguon': os.path.basename(raster_path)},
                        log=log)
    if tien_do:
        tien_do(100)
    log('\n[XONG] %s' % output_vector)
    return tk
