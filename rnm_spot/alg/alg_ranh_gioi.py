# -*- coding: utf-8 -*-
"""1. Ranh gioi rung ngap man — mot buoc tu anh RGB den lop vector."""

import os

from qgis.core import (QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterFile,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterEnum,
                       QgsProcessingParameterVectorDestination,
                       QgsProcessingParameterRasterDestination,
                       QgsProcessingException, QgsProcessing)

from .co_ban import ThuatToanNen, TEN_MUC, MUC_MAC_DINH


class RanhGioiRNM(ThuatToanNen):

    INPUT = 'INPUT'
    MODEL = 'MODEL'
    MUC = 'MUC'
    NGUONG = 'NGUONG'
    NGUONG_CAO = 'NGUONG_CAO'
    RANG_BUOC = 'RANG_BUOC'
    NEO_BO = 'NEO_BO'
    GOP = 'GOP'
    MIN_MANH = 'MIN_MANH'
    MAX_LO = 'MAX_LO'
    LON_NHAT = 'LON_NHAT'
    DON_GIAN = 'DON_GIAN'
    TILE = 'TILE'
    OUTPUT = 'OUTPUT'
    OUT_RASTER = 'OUT_RASTER'

    def createInstance(self):
        return RanhGioiRNM()

    def name(self):
        return 'rnm_ranh_gioi'

    def displayName(self):
        return self.tr('1. Ranh giới rừng ngập mặn (một bước)')

    def shortHelpString(self):
        return self.tr(
            'Tu anh ve tinh 3 kenh nhin thay (R, G, B) ra thang LOP RANH GIOI '
            'RUNG NGAP MAN dang vector.\n\n'
            'Chay lien bon buoc:\n'
            '  1. Tinh 22 dac trung bat bien voi phep keo gian anh\n'
            '  2. Random Forest cho ra xac suat rung ngap man tung pixel\n'
            '  3. Cat nguong, roi ap rang buoc "ngoai bien la nuoc het" —\n'
            '     mat bien duoc suy ra tu chinh canh anh, khong dung tham so met\n'
            '  4. Gop manh thanh vung, lap lo, lam muot bien, ghi vector\n\n'
            '── MUC BAT RUNG ─────────────────────────────────────────\n'
            'Chon mot muc dat san, hoac chon "Tu chon" roi go so vao hai o '
            'ben duoi. Hai o so CHI CO TAC DUNG khi chon "Tu chon".\n\n'
            'Moi muc gom hai con so. NGUONG LOI la muc chac chan de mot mang '
            'duoc coi la co that; MUC LOANG la muc thap nhat con duoc tinh la '
            'rung khi da dinh vao mot loi. Mang nao khong co loi thi bi bo ca '
            'mang, du xac suat lung chung — nho vay vat nuoc duc ngoai bien '
            '(xac suat quanh 0,45 tren ca mang, khong co loi) khong lot vao, '
            'con mep rung that thi van duoc giu vi no dinh vao loi.\n\n'
            'Vi du do that tren mot khung 0,9 x 1,4 km vung giap ranh rung — '
            'bai cua canh 09/11/2024:\n'
            '   Chat        0,70 / 0,50  ->  khoang 70 ha, chi tan day\n'
            '   Can bang    0,60 / 0,41  ->  72 ha  (mac dinh)\n'
            '   Rong        0,60 / 0,35  ->  75 ha, them dai thua ngoai ria\n'
            '   Rat rong    0,55 / 0,30  ->  81 ha, om ca bai co bui rai rac\n\n'
            'Chon the nao:\n'
            '   - Bao cao dien tich rung thi dung "Rong" hoac "Rat rong": '
            'muc loang 0,30–0,35 lam sai lech dien tich uoc luong giam tu '
            '16 % xuong con 4 %.\n'
            '   - Ban do de nhin, can duong bien sach thi dung "Can bang".\n'
            '   - Anh co may mu tren mat bien, so nhan nham thi dung "Chat".\n'
            '   - Muon quay ve cach cat mot nguong duy nhat nhu ban 1.0: chon '
            '"Tu chon" va dat NGUONG LOI = 0.\n\n'
            'BO DAM RUNG TROI NOI: sau khi suy ra mat bien, dam rung nao nam '
            'giua bien ma khong dinh vao bai hay dat nao thi bi bo — rung ngap '
            'man moc tren bai trieu bam bo, khong moc giua bien.\n\n'
            'Bang thuoc tinh co hai con so dien tich KHAC NHAU:\n'
            '  AREA_HA — dien tich VUNG, ke ca khoang trong da gop vao trong\n'
            '  RNM_HA  — dien tich TAN THAT, chi dem pixel dung lop rung\n'
            'Bao cao dien tich rung phai dung RNM_HA.\n\n'
            'Anh dau vao phai la 3 kenh theo dung thu tu Red, Green, Blue.')

    def initAlgorithm(self, config=None):
        from ..lib.mo_hinh import NGUONG_MAC_DINH, NGUONG_CAO_MAC_DINH
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT, self.tr('Ảnh vệ tinh (R, G, B)')))
        self.addParameter(QgsProcessingParameterEnum(
            self.MUC, self.tr('Mức bắt rừng'), options=TEN_MUC,
            defaultValue=MUC_MAC_DINH))
        self.addParameter(QgsProcessingParameterNumber(
            self.NGUONG_CAO,
            self.tr('   Tự chọn: ngưỡng lõi (0 = tắt trễ hai ngưỡng)'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=NGUONG_CAO_MAC_DINH, minValue=0.0, maxValue=0.99))
        self.addParameter(QgsProcessingParameterNumber(
            self.NGUONG, self.tr('   Tự chọn: mức loang'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=NGUONG_MAC_DINH, minValue=0.01, maxValue=0.99))
        self.addParameter(QgsProcessingParameterBoolean(
            self.RANG_BUOC,
            self.tr('Ràng buộc "ngoài biển là nước hết" (tự suy ra mặt biển)'),
            defaultValue=True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.NEO_BO,
            self.tr('   Bỏ các đám rừng trôi nổi giữa biển'),
            defaultValue=True))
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

        nang_cao = []
        p = QgsProcessingParameterFile(
            self.MODEL, self.tr('Mô hình .pkl khác (để trống = mô hình kèm theo)'),
            extension='pkl', optional=True)
        nang_cao.append(p)
        p = QgsProcessingParameterNumber(
            self.TILE, self.tr('Cạnh ô xử lý (pixel)'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=1024, minValue=256, maxValue=8192)
        nang_cao.append(p)
        p = QgsProcessingParameterRasterDestination(
            self.OUT_RASTER, self.tr('Ảnh phân loại nhị phân (tuỳ chọn)'),
            optional=True, createByDefault=False)
        nang_cao.append(p)
        for p in nang_cao:
            try:
                from qgis.core import QgsProcessingParameterDefinition
                p.setFlags(p.flags()
                           | QgsProcessingParameterDefinition.FlagAdvanced)
            except Exception:
                pass
            self.addParameter(p)

        self.addParameter(QgsProcessingParameterVectorDestination(
            self.OUTPUT, self.tr('Lớp ranh giới rừng ngập mặn'),
            type=QgsProcessing.TypeVectorPolygon))

    def processAlgorithm(self, parameters, context, feedback):
        self.kiem_tra_thu_vien()
        from ..lib import quy_trinh as QT

        rl = self.parameterAsRasterLayer(parameters, self.INPUT, context)
        if rl is None:
            raise QgsProcessingException('Thieu anh dau vao!')
        model = self.parameterAsFile(parameters, self.MODEL, context)
        out = self.parameterAsOutputLayer(parameters, self.OUTPUT, context)
        out_r = self.parameterAsOutputLayer(parameters, self.OUT_RASTER, context)

        log = self._log(feedback)
        cao, thap = self.lay_nguong(parameters, context, log)
        feedback.setProgressText('Phan loai va khoanh ranh gioi...')
        try:
            tk = QT.ranh_gioi_rnm(
                rl.source(), out, model_path=model or None,
                nguong_p=thap, nguong_cao=cao,
                dung_rang_buoc=self.parameterAsBoolean(parameters,
                                                       self.RANG_BUOC, context),
                neo_bo=self.parameterAsBoolean(parameters, self.NEO_BO, context),
                tile=self.parameterAsInt(parameters, self.TILE, context),
                khoang_cach_m=self.parameterAsDouble(parameters, self.GOP,
                                                     context),
                min_manh_ha=self.parameterAsDouble(parameters, self.MIN_MANH,
                                                   context),
                max_lo_ha=self.parameterAsDouble(parameters, self.MAX_LO,
                                                 context),
                chi_lon_nhat=self.parameterAsBoolean(parameters, self.LON_NHAT,
                                                     context),
                don_gian_m=self.parameterAsDouble(parameters, self.DON_GIAN,
                                                  context),
                output_raster=out_r or None,
                log=log, tien_do=feedback.setProgress,
                huy=feedback.isCanceled)
        except Exception as e:
            raise QgsProcessingException(str(e))
        if tk is None:
            return {}
        kq = {self.OUTPUT: out}
        if out_r:
            kq[self.OUT_RASTER] = out_r
        return kq
