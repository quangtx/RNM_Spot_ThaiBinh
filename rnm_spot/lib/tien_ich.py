# -*- coding: utf-8 -*-
"""Tien ich chung cho duong dan dau ra."""

import os


def chuan_bi_duong_dan(duong_dan):
    """
    Lam sach duong dan dau ra va TAO SAN THU MUC CHA.

    Vi sao can: khi nguoi dung de o "Save to temporary file", QGIS sinh duong
    dan kieu
        ...\\Temp\\processing_YczYCW\\f402b679e72c497f9909530359af90fc\\OUTPUT.gpkg
    nhung thu muc bam do chi duoc tao khi thuat toan ghi qua sink chuan cua
    Processing. Plugin nay ghi thang bang OGR/GDAL nen phai tu tao, khong thi
    GDAL bao "unable to open database file".

    Dong thoi cat phan "|layername=..." neu QGIS gan them vao duoi.
    """
    p = str(duong_dan).split('|')[0].strip().strip('"')
    thu_muc = os.path.dirname(os.path.abspath(p))
    if thu_muc and not os.path.isdir(thu_muc):
        os.makedirs(thu_muc, exist_ok=True)
    return p
