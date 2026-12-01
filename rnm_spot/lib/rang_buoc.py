# -*- coding: utf-8 -*-
"""
Rang buoc dia ly: "ngoai bien la nuoc het" va "rung ngap man phai bam bo".

Mo hinh theo pixel khong mang tri thuc rang rung ngap man chi ton tai trong
doi trieu bam bo, nen no to xanh ca nhung vat nuoc duc giua bien co pho gan
giong tan rung. Dua tri thuc nay vao bang mot nguong khoang cach co dinh
(vi du "cach bo duoi 1500 m") thi khong chuyen giao duoc: be rong dai rung
khac nhau giua cac khu vuc, va con so met la tri thuc ve CANH NAY chu khong
phai ve bai toan.

Hai buoc, deu tu suy ra tu chinh canh anh:

  1. SUY RA MAT BIEN. Bien la the nuoc lien thong lon duy nhat tiep xuc bien
     anh. Nguong phan biet sinh tu chinh VUNG MAM (phan vi 99 cua tex61 va
     ExG tren vung mam) nen moi canh tu co nguong rieng; qua trinh loang tu
     dung o mep rung, noi ket cau tang dot ngot. Pixel nam trong mat bien
     khong duoc mang lop rung.

  2. NEO BO. Sau buoc 1, xet cac manh "khong phai bien". Manh nao chi gom
     rung, khong dinh vao mot manh dat hay bai nao du lon, thi do la dam rung
     TROI NOI giua bien — dau hieu nham lan chu khong phai rung that, vi rung
     ngap man moc tren bai trieu bam bo. Dam troi noi nho hon nguong dien
     tich bi bo; dao lon van duoc giu vi co the la con bai that.
"""

import numpy as np

Q_MAM = 0.25        # lay 25 % be mat TRON NHAT trong so pixel khong phai rung
Q_NGUONG = 0.99     # nguong loang = phan vi 99 cua vung mam
TOI_THIEU = 0.02    # vung mam phai chiem it nhat 2 % anh moi duoc tin
TOI_DA = 0.95       # neu "bien" phu gan het anh thi chac chan sai, bo qua
NEO_TOI_DA_HA = 100.0   # dam rung troi noi lon hon muc nay thi giu lai
NEO_DAT_HA = 0.5        # can it nhat bay nhieu dat/bai de coi la co neo


def _thanh_phan_cham_bien(mask, log):
    """Thanh phan lien thong lon nhat CO GIAO voi bien anh."""
    from scipy.ndimage import label, generate_binary_structure
    st = generate_binary_structure(2, 1)
    lab, n = label(mask, structure=st)
    if n == 0:
        return None
    dem = np.bincount(lab.ravel())
    dem[0] = 0
    vien = set(np.unique(np.concatenate(
        [lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    vien.discard(0)
    ung_vien = [i for i in range(1, len(dem)) if i in vien]
    if not ung_vien:
        log('  [BIEN] Khong co vung nuoc nao cham bien anh.')
        return None
    k = max(ung_vien, key=lambda i: dem[i])
    return lab == k


HE_TEX_SANG = 1.5   # noi long nguong ket cau khi loang theo do sang


def suy_ra_mat_bien(rnm, hop_le, tex61, exg, brel=None, he_tex=None, mo=3,
                    log=print):
    """
    Mot vong suy ra mat bien. Tra ve (mat_bien, vung_mam) hoac (None, None).

    rnm    : mask bool, True = dang duoc phan la rung ngap man
    hop_le : mask bool, pixel nam trong anh (khac vien den)
    tex61  : ket cau cua so 61 px      exg: chi so xanh du, tinh tu toa do mau
    brel   : do sang tuong doi; co thi loang theo "sang va tron" thay vi
             "xanh nhat va tron" — hop hon khi canh co mu bien
    he_tex : he so noi long nguong ket cau khi loang theo do sang
    """
    from scipy.ndimage import (label, binary_opening, binary_dilation,
                               generate_binary_structure)
    st = generate_binary_structure(2, 1)
    n_hople = int(hop_le.sum())
    if n_hople == 0:
        return None, None

    nen = hop_le & ~rnm
    if nen.sum() < n_hople * 0.02:
        log('  [BIEN] Gan nhu ca anh la rung, khong suy ra duoc mat bien.')
        return None, None

    t0 = float(np.quantile(tex61[nen], Q_MAM))
    mam = _thanh_phan_cham_bien(nen & (tex61 <= t0), log)
    if mam is None:
        return None, None
    log('  [BIEN] Vung mam: %s px (%.1f %% anh), tex61 <= %.4f'
        % (format(int(mam.sum()), ','), mam.sum() / n_hople * 100, t0))
    if mam.sum() < n_hople * TOI_THIEU:
        log('  [BIEN] Vung mam qua nho (< %.0f %% anh) -> khong ap rang buoc.'
            % (TOI_THIEU * 100))
        return None, None

    if he_tex is None:
        he_tex = HE_TEX_SANG if brel is not None else 1.0
    t_tex = float(np.quantile(tex61[mam], Q_NGUONG)) * he_tex
    if brel is None:
        t_exg = float(np.quantile(exg[mam], Q_NGUONG))
        log('  [BIEN] Nguong tu vung mam: tex61 <= %.4f, ExG <= %.4f'
            % (t_tex, t_exg))
        giong_bien = hop_le & (tex61 <= t_tex) & (exg <= t_exg)
    else:
        t_sang = float(np.quantile(brel[mam], 0.02))
        log('  [BIEN] Nguong tu vung mam: tex61 <= %.4f, do sang >= %.3f'
            % (t_tex, t_sang))
        giong_bien = hop_le & (tex61 <= t_tex) & (brel >= t_sang)

    if mo > 0:
        # Mo hinh thai cat cac lach nho noi bien voi ao trong de, tranh loang
        # nham vao vung nuoc nhan tao phia trong
        giong_bien = binary_opening(giong_bien, structure=st, iterations=mo)
        giong_bien |= mam

    lab2, _ = label(giong_bien, structure=st)
    ids = np.unique(lab2[mam])
    ids = ids[ids > 0]
    bien = np.isin(lab2, ids)
    if mo > 0:
        bien = binary_dilation(bien, structure=st, iterations=mo) & hop_le

    ty_le = bien.sum() / n_hople
    log('  [BIEN] Mat bien suy ra: %s px (%.1f %% anh)'
        % (format(int(bien.sum()), ','), ty_le * 100))
    if ty_le > TOI_DA:
        log('  [BIEN] Mat bien phu > %.0f %% anh -> ket qua vo ly, bo qua.'
            % (TOI_DA * 100))
        return None, None
    return bien, mam


def neo_bo(rnm, bien, hop_le, px_m, toi_da_ha=NEO_TOI_DA_HA,
           dat_toi_thieu_ha=NEO_DAT_HA, log=print):
    """Bo cac dam rung troi noi giua bien (khong dinh vao dat hay bai nao)."""
    from scipy.ndimage import label, generate_binary_structure
    st = generate_binary_structure(2, 1)
    ha = px_m * px_m / 1e4
    khong_bien = hop_le & ~bien
    lab, n = label(khong_bien, structure=st)
    if n == 0:
        return rnm, 0
    dt = np.bincount(lab.ravel(), minlength=n + 1) * ha
    dt_dat = np.bincount(lab[khong_bien & ~rnm].ravel(), minlength=n + 1) * ha
    troi = (dt_dat < dat_toi_thieu_ha) & (dt <= toi_da_ha)
    troi[0] = False
    bo = rnm & troi[lab]
    k = int(bo.sum())
    if k:
        log('  [NEO ] Bo %s dam rung troi noi giua bien: %s px (%.1f ha)'
            % (format(int(troi.sum()), ','), format(k, ','), k * ha))
    return rnm & ~bo, k


def ap_rang_buoc_bien(rnm, hop_le, tex61, exg, brel=None, so_vong=4, mo=3,
                      he_tex=None, px_m=1.5, neo=True,
                      neo_toi_da_ha=NEO_TOI_DA_HA, log=print):
    """
    Lap thuat toan suy ra mat bien so_vong lan, moi vong bo phan rung nam
    trong bien, roi bo not cac dam rung troi noi.

    Tra ve (rnm_moi, mat_bien, so_px_bi_bo).
    """
    rnm = rnm.copy()
    bien_cuoi = None
    tong = 0
    for vong in range(so_vong):
        bien, _ = suy_ra_mat_bien(rnm, hop_le, tex61, exg, brel=brel,
                                  he_tex=he_tex, mo=mo,
                                  log=(log if vong == 0 else lambda *_: None))
        if bien is None:
            break
        bien_cuoi = bien
        doi = bien & rnm
        k = int(doi.sum())
        if k:
            log('  [BIEN] Vong %d: bo %s px khoi lop rung'
                % (vong + 1, format(k, ',')))
        rnm[doi] = False
        tong += k
        if k == 0:
            break
    if neo and bien_cuoi is not None:
        rnm, k = neo_bo(rnm, bien_cuoi, hop_le, px_m,
                        toi_da_ha=neo_toi_da_ha, log=log)
        tong += k
    return rnm, bien_cuoi, tong
