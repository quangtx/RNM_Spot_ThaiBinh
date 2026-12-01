# -*- coding: utf-8 -*-
"""
Bo 22 dac trung BAT BIEN voi phep keo gian anh.

Vi sao phai bat bien: anh SPOT-6 giao cho san xuat ban do la san pham RGB 8-bit
da keo gian rieng tung canh. Gia tri DN tuyet doi vi the troi giua cac canh
(do tren hai canh Thai Binh: VARI trung binh lech ~31 %). Moi dac trung o day
tinh tu TOA DO MAU (r, g, b da chia cho tong) hoac tu TY SO giua cac dai luong
cung don vi, nen khong doi khi anh bi nhan voi mot he so; do sang chi tham gia
duoi dang TY LE so voi trung vi cua chinh canh do.

  Nhom 1 (16 dac trung, ban 1.0)
    toa do mau r, g, b; NGRDI, ExG, ExR, blue_exc; do sang tuong doi; ket cau
    tren kenh chromatic o ba thang 5 / 15 / 61 px; bien Sobel; trung binh cuc
    bo cua g va cua do sang o 15 va 61 px.

  Nhom 2 (6 dac trung, them o ban 1.1) — TACH NHIEU ANH KHOI TAN CAY
    Ban 1.0 goi nhung vat nuoc duc SAM MAU ngoai bien la rung ngap man. Ly do:
    ket cau o nhom 1 deu tinh tren toa do mau g = G/(R+G+B). Voi pixel toi,
    mau so nho nen phuong sai cua ty so phinh to — nhieu cam bien bi khuech dai
    thanh "ket cau" khong khac gi tan rung.

    tpr5, tpr15, tpr61  do tuong phan tuong doi cua DO SANG:
        std(do sang) / trung binh(do sang) trong cua so s px.
        Tan rung co bong tan xen ke ke ho nen tuong phan cao; mat nuoc, ke ca
        nuoc duc sam mau, van phang.
    dbk15, dbk61  do dong bien ba kenh:
        std(R+G+B) / (std R + std G + std B).
        Nhieu doc lap giua ba kenh cho ty so ~0,577; cau truc that (bong tan)
        lam ca ba kenh cung len cung xuong nen ty so tien toi 1.
    ctn15  cau truc con lai sau khi triet nhieu:
        std cua g DA LAM MUOT 3x3 chia cho std cua g chua lam muot.

    Do tren kiem dinh muc 3 (khac o mau VA khac canh), them nhom nay nang F1
    lop rung tu 0,795 len 0,835 theo chieu 2021->2024 va tu 0,650 len 0,718
    theo chieu 2024->2021, chu yeu nho precision (0,793 -> 0,847).
"""

import numpy as np

FEAT_GOC = ['r_frac', 'g_frac', 'b_frac', 'NGRDI', 'ExG', 'ExR', 'blue_exc',
            'bright_rel', 'tex5', 'tex15', 'edge', 'g_mean15', 'bright_rel15',
            'tex61', 'g_mean61', 'bright_rel61']
FEAT_NHIEU = ['tpr5', 'tpr15', 'tpr61', 'dbk15', 'dbk61', 'ctn15']
FEAT_NAMES = FEAT_GOC + FEAT_NHIEU

BLOCK = 91      # o doc quanh moi mau khi huan luyen, du vien cho cua so 61x61
HALO = 48       # vien chong lan khi xu ly theo o, phai > 61//2
EPS = 1e-6


def _mean_std(a, size):
    """Trung binh va do lech chuan cuc bo, tinh mot lan cho ca hai."""
    from scipy.ndimage import uniform_filter
    m = uniform_filter(a, size=size, mode='nearest')
    v = uniform_filter(a * a, size=size, mode='nearest') - m * m
    return m, np.sqrt(np.maximum(v, 0))


def _local_std(a, size):
    return _mean_std(a, size)[1]


def _sobel(a):
    p = np.pad(a, 1, mode='edge')
    gx = (-p[:-2, :-2] + p[:-2, 2:] - 2 * p[1:-1, :-2] + 2 * p[1:-1, 2:]
          - p[2:, :-2] + p[2:, 2:])
    gy = (-p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]
          + p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:])
    return np.sqrt(gx * gx + gy * gy)


def tinh_dac_trung(block, med_bright):
    """block: (H, W, 3) uint8 theo thu tu R, G, B  ->  (H, W, 22) float32."""
    from scipy.ndimage import uniform_filter
    a = block.astype(np.float32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    tot = R + G + B + EPS
    r, g, b = R / tot, G / tot, B / tot
    sang = tot / 3.0                       # do sang tho, don vi DN
    bright = tot / 3.0 / 255.0
    brel = bright / max(med_bright, EPS)

    goc = [
        r, g, b,
        (g - r) / (g + r + EPS),           # NGRDI
        2.0 * g - r - b,                   # ExG
        1.4 * r - g,                       # ExR
        b - r,                             # blue_exc
        brel,
        _local_std(g, 5),
        _local_std(g, 15),
        _sobel(g),
        uniform_filter(g, size=15, mode='nearest'),
        uniform_filter(brel, size=15, mode='nearest'),
        _local_std(g, 61),
        uniform_filter(g, size=61, mode='nearest'),
        uniform_filter(brel, size=61, mode='nearest'),
    ]

    # ── Nhom tach nhieu khoi cau truc ────────────────────────────────
    m5, s5 = _mean_std(sang, 5)
    m15, s15 = _mean_std(sang, 15)
    m61, s61 = _mean_std(sang, 61)
    sr15 = _local_std(R, 15) + _local_std(G, 15) + _local_std(B, 15)
    sr61 = _local_std(R, 61) + _local_std(G, 61) + _local_std(B, 61)
    nhieu = [
        s5 / (m5 + EPS),
        s15 / (m15 + EPS),
        s61 / (m61 + EPS),
        3.0 * s15 / (sr15 + EPS),          # std(R+G+B) = 3*std(do sang)
        3.0 * s61 / (sr61 + EPS),
        _local_std(uniform_filter(g, size=3, mode='nearest'), 15)
        / (_local_std(g, 15) + EPS),
    ]
    return np.stack(goc + nhieu, axis=2).astype(np.float32)


def do_sang_trung_vi(ds):
    """Trung vi do sang cua ca canh, doc tren luoi thua 1/8 cho nhanh.

    Day la cho THAY THE cho viec hieu chinh buc xa ma du lieu 8-bit da keo
    gian khong cho phep: moi anh tu chuan hoa theo chinh no.
    """
    a = np.stack([ds.GetRasterBand(i).ReadAsArray(
        buf_xsize=max(ds.RasterXSize // 8, 1),
        buf_ysize=max(ds.RasterYSize // 8, 1)) for i in (1, 2, 3)],
        axis=2).astype(np.float32)
    v = ~((a[:, :, 0] == 0) & (a[:, :, 1] == 0) & (a[:, :, 2] == 0))
    return float(np.median(a[v].sum(axis=1) / 3.0 / 255.0)) if v.any() else 0.5


def kiem_tra_thu_vien():
    """Tra ve danh sach thu vien con thieu, rong neu du."""
    thieu = []
    for ten in ('numpy', 'scipy', 'sklearn', 'joblib'):
        try:
            __import__(ten)
        except Exception:
            thieu.append('scikit-learn' if ten == 'sklearn' else ten)
    return thieu
