# -*- coding: utf-8 -*-
"""2. Phan loai rung ngap man — chi ra anh raster, khong vec-to hoa."""

from qgis.core import (QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterFile,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterEnum,
                       QgsProcessingParameterRasterDestination,
                       QgsProcessingException)

from .co_ban import ThuatToanNen, TEN_MUC, MUC_MAC_DINH


class PhanLoaiRNM(ThuatToanNen):

    INPUT = 'INPUT'
    MODEL = 'MODEL'
    MUC = 'MUC'
    NGUONG = 'NGUONG'
    NGUONG_CAO = 'NGUONG_CAO'
    RANG_BUOC = 'RANG_BUOC'
    NEO_BO = 'NEO_BO'
    TILE = 'TILE'
    OUTPUT = 'OUTPUT'
    OUT_PROB = 'OUT_PROB'

    def createInstance(self):
        return PhanLoaiRNM()

    def name(self):
        return 'rnm_phan_loai'

    def displayName(self):
        return self.tr('2. Phân loại rừng ngập mặn (ảnh nhị phân)')

    def shortHelpString(self):
        return self.tr(
            'Nap mo hinh Random Forest da huan luyen va phan loai anh ve tinh '
            '3 kenh. KHONG huan luyen lai gi ca.\n\n'
            'MUC BAT RUNG: chon mot muc dat san, hoac chon "Tu chon" roi go so '
            'vao hai o ben duoi — hai o so CHI CO TAC DUNG khi chon "Tu chon".\n'
            'NGUONG LOI la muc chac chan de mot mang duoc coi la co that; MUC '
            'LOANG la muc thap nhat con duoc tinh la rung khi da dinh vao mot '
            'loi. Mang khong co loi thi bi bo ca mang.\n'
            '   Chat     0,70 / 0,50 — chi tan day\n'
            '   Can bang 0,60 / 0,41 — mac dinh\n'
            '   Rong     0,60 / 0,35 — them dai thua ngoai ria\n'
            '   Rat rong 0,55 / 0,30 — om ca bai co bui rai rac\n'
            'Bao cao dien tich thi nen dung "Rong" hoac "Rat rong" (sai lech '
            'dien tich giam tu 16 % xuong 4 %); ban do de nhin thi dung "Can '
            'bang". Trong che do tu chon, dat NGUONG LOI = 0 de quay ve cat '
            'mot nguong duy nhat.\n\n'
            'Ket qua la anh mot kenh: 1 = rung ngap man, 2 = khong phai, '
            '0 = ngoai anh. File .qml mau di kem duoc ghi canh anh.\n\n'
            'Co the xuat them ANH XAC SUAT (moi pixel la xac suat la rung '
            'ngap man, 0–1) de tu chon nguong hoac danh gia do chac chan.\n\n'
            'Do sang cua anh moi duoc chuan hoa theo trung vi cua chinh no nen '
            'anh khac ngay chup dung duoc ngay, khong phai chinh nguong.')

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
            self.NEO_BO, self.tr('   Bỏ các đám rừng trôi nổi giữa biển'),
            defaultValue=True))
        self.addParameter(QgsProcessingParameterFile(
            self.MODEL, self.tr('Mô hình .pkl khác (để trống = mô hình kèm theo)'),
            extension='pkl', optional=True))
        self.addParameter(QgsProcessingParameterNumber(
            self.TILE, self.tr('Cạnh ô xử lý (pixel)'),
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=1024, minValue=256, maxValue=8192))
        self.addParameter(QgsProcessingParameterRasterDestination(
            self.OUT_PROB, self.tr('Ảnh xác suất 0–1 (tuỳ chọn)'),
            optional=True, createByDefault=False))
        self.addParameter(QgsProcessingParameterRasterDestination(
            self.OUTPUT, self.tr('Ảnh phân loại rừng ngập mặn')))

    def processAlgorithm(self, parameters, context, feedback):
        self.kiem_tra_thu_vien()
        from ..lib import mo_hinh as MH, quy_trinh as QT

        rl = self.parameterAsRasterLayer(parameters, self.INPUT, context)
        if rl is None:
            raise QgsProcessingException('Thieu anh dau vao!')
        model = self.parameterAsFile(parameters, self.MODEL, context)
        out = self.parameterAsOutputLayer(parameters, self.OUTPUT, context)
        out_p = self.parameterAsOutputLayer(parameters, self.OUT_PROB, context)
        log = self._log(feedback)

        try:
            bundle = MH.nap_mo_hinh(MH.duong_dan_mo_hinh(model or None), log=log)
            feedback.setProgressText('Phan loai...')
            cao, thap = self.lay_nguong(parameters, context, log)
            kq = QT.phan_loai_rnm(
                rl.source(), bundle, nguong_p=thap, nguong_cao=cao,
                dung_rang_buoc=self.parameterAsBoolean(parameters,
                                                       self.RANG_BUOC, context),
                neo_bo=self.parameterAsBoolean(parameters, self.NEO_BO, context),
                tile=self.parameterAsInt(parameters, self.TILE, context),
                log=log, tien_do=feedback.setProgress,
                huy=feedback.isCanceled, tien_do_toi=88)
            if kq is None:
                return {}
            if out_p:
                MH.ghi_raster(out_p, kq['p'], kq['gt'], kq['proj'],
                              nodata=None, mo_ta='Xac suat RNM')
                log('  Anh xac suat: %s' % out_p)
            QT.ghi_anh_phan_loai(kq, out, log=log)
            dt = kq['rnm'].sum() * kq['px_m'] ** 2 / 1e4
            log('\n[XONG] Rung ngap man: %.2f ha (%.1f %% so pixel trong anh)'
                % (dt, kq['rnm'].sum() / max(kq['hop_le'].sum(), 1) * 100))
        except Exception as e:
            raise QgsProcessingException(str(e))
        feedback.setProgress(100)
        kq_ra = {self.OUTPUT: out}
        if out_p:
            kq_ra[self.OUT_PROB] = out_p
        return kq_ra
