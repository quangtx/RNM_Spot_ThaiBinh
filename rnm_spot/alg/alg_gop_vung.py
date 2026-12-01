# -*- coding: utf-8 -*-
"""3. Gop vung tu anh phan loai co san — khong chay lai mo hinh."""

import os

from qgis.core import (QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterVectorDestination,
                       QgsProcessingException, QgsProcessing)

from .co_ban import ThuatToanNen


class GopVungRNM(ThuatToanNen):

    INPUT = 'INPUT'
    MA_LOP = 'MA_LOP'
    GOP = 'GOP'
    MIN_MANH = 'MIN_MANH'
    MAX_LO = 'MAX_LO'
    LON_NHAT = 'LON_NHAT'
    DON_GIAN = 'DON_GIAN'
    OUTPUT = 'OUTPUT'

    def createInstance(self):
        return GopVungRNM()

    def name(self):
        return 'rnm_gop_vung'

    def displayName(self):
        return self.tr('3. Gộp vùng từ ảnh phân loại có sẵn')

    def shortHelpString(self):
        return self.tr(
            'Gop cac manh gan nhau cua MOT LOP trong anh phan loai bat ky '
            'thanh vung ranh gioi dang vector.\n\n'
            'Dung khi da co anh phan loai roi va chi muon chinh lai tham so '
            'gop, hoac khi anh phan loai den tu nguon khac (vi du ban do 5 lop '
            'thi dat MA LOP = 3).\n\n'
            'MA LOP   : gia tri pixel can gop (anh nhi phan cua plugin: 1)\n'
            'GOP      : hai manh cach nhau duoi muc nay se duoc noi lien (m)\n'
            'MIN_MANH : bo manh nho hon muc nay TRUOC khi gop (ha)\n'
            'MAX_LO   : lap lo hong nho hon muc nay, 0 = lap het\n\n'
            'Phep dong hinh thai dung bien doi khoang cach Euclid nen thoi '
            'gian chay khong phu thuoc ban kinh gop.')

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT, self.tr('Ảnh phân loại')))
        self.addParameter(QgsProcessingParameterNumber(
            self.MA_LOP, self.tr('Mã lớp cần gộp (ảnh nhị phân: 1)'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=1, minValue=1, maxValue=255))
        self.addParameter(QgsProcessingParameterNumber(
            self.GOP, self.tr('Khoảng cách gộp — nối các mảnh cách nhau dưới (m)'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=30.0, minValue=0.0, maxValue=5000.0))
        self.addParameter(QgsProcessingParameterNumber(
            self.MIN_MANH, self.tr('Bỏ mảnh nhỏ hơn (ha) trước khi gộp'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=0.05, minValue=0.0, maxValue=10000.0))
        self.addParameter(QgsProcessingParameterNumber(
            self.MAX_LO, self.tr('Lấp lỗ hổng nhỏ hơn (ha) | 0 = lấp hết'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=0.5, minValue=0.0, maxValue=10000.0))
        self.addParameter(QgsProcessingParameterBoolean(
            self.LON_NHAT, self.tr('Chỉ giữ vùng lớn nhất'),
            defaultValue=False))
        self.addParameter(QgsProcessingParameterNumber(
            self.DON_GIAN, self.tr('Đơn giản hoá đường biên (m)'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=3.0, minValue=0.0, maxValue=500.0))
        self.addParameter(QgsProcessingParameterVectorDestination(
            self.OUTPUT, self.tr('Lớp ranh giới rừng ngập mặn'),
            type=QgsProcessing.TypeVectorPolygon))

    def processAlgorithm(self, parameters, context, feedback):
        self.kiem_tra_thu_vien()
        from osgeo import gdal
        from ..lib import vung as VG

        rl = self.parameterAsRasterLayer(parameters, self.INPUT, context)
        if rl is None:
            raise QgsProcessingException('Thieu anh phan loai dau vao!')
        ma = self.parameterAsInt(parameters, self.MA_LOP, context)
        gop = self.parameterAsDouble(parameters, self.GOP, context)
        out = self.parameterAsOutputLayer(parameters, self.OUTPUT, context)
        log = self._log(feedback)

        try:
            ds = gdal.Open(rl.source())
            if ds is None:
                raise RuntimeError('Khong mo duoc anh: %s' % rl.source())
            gt, proj = ds.GetGeoTransform(), ds.GetProjection()
            arr = ds.GetRasterBand(1).ReadAsArray()
            ds = None
            goc = arr == ma
            if not goc.any():
                raise RuntimeError('Khong co pixel nao mang gia tri %d!' % ma)
            feedback.setProgress(20)
            mask = VG.gop_vung(
                goc, abs(gt[1]), khoang_cach_m=gop,
                min_manh_ha=self.parameterAsDouble(parameters, self.MIN_MANH,
                                                   context),
                max_lo_ha=self.parameterAsDouble(parameters, self.MAX_LO,
                                                 context),
                chi_lon_nhat=self.parameterAsBoolean(parameters, self.LON_NHAT,
                                                     context),
                log=log)
            feedback.setProgress(70)
            VG.xuat_vector(
                mask, goc, gt, proj, out,
                don_gian_m=self.parameterAsDouble(parameters, self.DON_GIAN,
                                                  context),
                thuoc_tinh={'gop_m': gop,
                            'nguon': os.path.basename(rl.source())},
                log=log)
            log('\n[XONG] %s' % out)
        except Exception as e:
            raise QgsProcessingException(str(e))
        feedback.setProgress(100)
        return {self.OUTPUT: out}
