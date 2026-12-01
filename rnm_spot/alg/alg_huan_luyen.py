# -*- coding: utf-8 -*-
"""4. Huan luyen lai mo hinh tu lop mau cua chinh nguoi dung."""

from qgis.core import (QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterVectorLayer,
                       QgsProcessingParameterString,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterFileDestination,
                       QgsProcessingException, QgsProcessing)

from .co_ban import ThuatToanNen


class HuanLuyenRNM(ThuatToanNen):

    MAU = 'MAU'
    LAYER = 'LAYER'
    RASTER_A = 'RASTER_A'
    IMG_A = 'IMG_A'
    RASTER_B = 'RASTER_B'
    IMG_B = 'IMG_B'
    NHI_PHAN = 'NHI_PHAN'
    LOP_RUNG = 'LOP_RUNG'
    N_TREES = 'N_TREES'
    MIN_LEAF = 'MIN_LEAF'
    OUTPUT = 'OUTPUT'

    def createInstance(self):
        return HuanLuyenRNM()

    def name(self):
        return 'rnm_huan_luyen'

    def displayName(self):
        return self.tr('4. Huấn luyện lại mô hình từ lớp mẫu')

    def shortHelpString(self):
        return self.tr(
            'Huan luyen lai Random Forest tren lop mau cua chinh ban, dung '
            'dung 16 dac trung bat bien cua plugin. Ket qua la file .pkl nap '
            'duoc bang thuat toan 1 va 2.\n\n'
            'Lop mau phai la lop POLYGON co cac truong:\n'
            '  class_id — ma lop (mac dinh 3 = rung ngap man)\n'
            '  img_id   — ma anh, khop voi ma khai bao o duoi\n'
            '  note     — tuy chon, chua ma o dang "c011" de gom nhom\n\n'
            'Ba phep kiem dinh se duoc chay va in ra: chuyen thoi diem, chuyen '
            'vi tri, va chuyen ca hai. CHI CON SO O MUC 3 dang tin — do la luc '
            'mo hinh phai lam viec voi ca vi tri moi lan ngay chup moi.\n\n'
            'Khai bao anh thu hai la tuy chon nhung nen co: khong co no thi '
            'khong do duoc kha nang chuyen giao giua cac ngay chup.')

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.MAU, self.tr('Lớp mẫu huấn luyện (polygon)'),
            types=[QgsProcessing.TypeVectorPolygon]))
        self.addParameter(QgsProcessingParameterString(
            self.LAYER, self.tr('Tên lớp trong GeoPackage (để trống = lớp đầu)'),
            defaultValue='mau_huanluyen', optional=True))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.RASTER_A, self.tr('Ảnh thời điểm 1')))
        self.addParameter(QgsProcessingParameterString(
            self.IMG_A, self.tr('Mã ảnh 1 (khớp trường img_id)'),
            defaultValue='2021-12-23'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.RASTER_B, self.tr('Ảnh thời điểm 2 (tuỳ chọn)'), optional=True))
        self.addParameter(QgsProcessingParameterString(
            self.IMG_B, self.tr('Mã ảnh 2'), defaultValue='2024-11-09',
            optional=True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.NHI_PHAN,
            self.tr('Huấn luyện nhị phân: rừng ngập mặn / không phải (khuyên dùng)'),
            defaultValue=True))
        self.addParameter(QgsProcessingParameterNumber(
            self.LOP_RUNG, self.tr('Mã lớp rừng ngập mặn trong lớp mẫu'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=3, minValue=1, maxValue=255))
        self.addParameter(QgsProcessingParameterNumber(
            self.N_TREES, self.tr('Số cây Random Forest'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=300, minValue=50, maxValue=1000))
        self.addParameter(QgsProcessingParameterNumber(
            self.MIN_LEAF, self.tr('Số mẫu tối thiểu mỗi lá'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=2, minValue=1, maxValue=50))
        self.addParameter(QgsProcessingParameterFileDestination(
            self.OUTPUT, self.tr('Mô hình đầu ra'), fileFilter='Mo hinh (*.pkl)'))

    def processAlgorithm(self, parameters, context, feedback):
        self.kiem_tra_thu_vien()
        from ..lib.huan_luyen import huan_luyen

        mau = self.parameterAsVectorLayer(parameters, self.MAU, context)
        ra = self.parameterAsRasterLayer(parameters, self.RASTER_A, context)
        rb = self.parameterAsRasterLayer(parameters, self.RASTER_B, context)
        if mau is None or ra is None:
            raise QgsProcessingException('Thieu lop mau hoac anh dau vao!')
        ia = self.parameterAsString(parameters, self.IMG_A, context)
        ib = self.parameterAsString(parameters, self.IMG_B, context)
        out = self.parameterAsFileOutput(parameters, self.OUTPUT, context)

        rasters = {ia: ra.source()}
        if rb is not None and ib:
            rasters[ib] = rb.source()
        feedback.setProgressText('Doc mau va huan luyen...')
        try:
            huan_luyen(
                mau.source().split('|')[0],
                self.parameterAsString(parameters, self.LAYER, context) or None,
                rasters, out,
                nhi_phan=self.parameterAsBoolean(parameters, self.NHI_PHAN,
                                                 context),
                lop_rung=self.parameterAsInt(parameters, self.LOP_RUNG, context),
                n_trees=self.parameterAsInt(parameters, self.N_TREES, context),
                min_leaf=self.parameterAsInt(parameters, self.MIN_LEAF, context),
                log=self._log(feedback))
        except Exception as e:
            raise QgsProcessingException(str(e))
        feedback.setProgress(100)
        return {self.OUTPUT: out}
