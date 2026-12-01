# -*- coding: utf-8 -*-
"""Nha cung cap thuat toan cho hop cong cu Processing."""

import os

from qgis.PyQt.QtGui import QIcon
from qgis.core import QgsProcessingProvider

from .alg.alg_ranh_gioi import RanhGioiRNM
from .alg.alg_phan_loai import PhanLoaiRNM
from .alg.alg_gop_vung import GopVungRNM
from .alg.alg_huan_luyen import HuanLuyenRNM
from .alg.alg_ghep_ranh_gioi import GhepRanhGioi

THU_MUC = os.path.dirname(os.path.abspath(__file__))


class RnmSpotProvider(QgsProcessingProvider):

    def loadAlgorithms(self):
        for lop in (RanhGioiRNM, PhanLoaiRNM, GopVungRNM, HuanLuyenRNM,
                    GhepRanhGioi):
            self.addAlgorithm(lop())

    def id(self):
        return 'rnm_spot'

    def name(self):
        return 'RNM SPOT'

    def longName(self):
        return 'RNM SPOT — ranh gioi rung ngap man tu anh ve tinh 3 kenh'

    def icon(self):
        p = os.path.join(THU_MUC, 'icon.png')
        return QIcon(p) if os.path.exists(p) else QgsProcessingProvider.icon(self)
