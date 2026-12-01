# -*- coding: utf-8 -*-
"""Diem vao cua plugin: dang ky nha cung cap thuat toan voi Processing."""

import os

from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QMessageBox
from qgis.core import QgsApplication

from .provider import RnmSpotProvider

THU_MUC = os.path.dirname(os.path.abspath(__file__))
TEN_MENU = 'RNM SPOT'


class RnmSpotPlugin:

    def __init__(self, iface):
        self.iface = iface
        self.provider = None
        self.action = None

    def tr(self, s):
        return QCoreApplication.translate('RnmSpot', s)

    def initProcessing(self):
        self.provider = RnmSpotProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()
        icon = os.path.join(THU_MUC, 'icon.png')
        self.action = QAction(QIcon(icon) if os.path.exists(icon) else QIcon(),
                              self.tr('Giới thiệu RNM SPOT'),
                              self.iface.mainWindow())
        self.action.triggered.connect(self.gioi_thieu)
        self.iface.addPluginToMenu(TEN_MENU, self.action)

    def unload(self):
        if self.provider is not None:
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None
        if self.action is not None:
            self.iface.removePluginMenu(TEN_MENU, self.action)
            self.action = None

    def gioi_thieu(self):
        from .lib.dac_trung import kiem_tra_thu_vien
        thieu = kiem_tra_thu_vien()
        tt = ('Đầy đủ thư viện.' if not thieu
              else 'THIẾU: %s — chạy lại bộ cài đặt và chọn '
                   '"Cài thư viện còn thiếu".' % ', '.join(thieu))
        QMessageBox.information(
            self.iface.mainWindow(), 'RNM SPOT',
            'Nhận diện ranh giới rừng ngập mặn từ ảnh vệ tinh chỉ có ba kênh '
            'nhìn thấy (không cần kênh cận hồng ngoại).\n\n'
            'Bốn thuật toán nằm trong Processing Toolbox, nhóm '
            '"RNM SPOT → Rung ngap man (SPOT)":\n'
            '  1. Ranh giới rừng ngập mặn (một bước)\n'
            '  2. Phân loại rừng ngập mặn (ảnh nhị phân)\n'
            '  3. Gộp vùng từ ảnh phân loại có sẵn\n'
            '  4. Huấn luyện lại mô hình từ lớp mẫu\n\n'
            'Mô hình kèm theo: Random Forest nhị phân, 16 đặc trưng bất biến '
            'với phép kéo giãn ảnh. Kiểm định khác vị trí và khác thời điểm: '
            'OA 88,3 %, Kappa 0,700, F1 lớp rừng 0,795 ở ngưỡng p = 0,41.\n\n'
            'Thư viện: %s' % tt)
