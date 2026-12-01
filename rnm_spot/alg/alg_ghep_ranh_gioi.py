# -*- coding: utf-8 -*-
"""
5. Ghep ranh gioi — chuan hoa hinh hoc, co noi voi ket qua phan loai.

Trinh tu:

    hop nhat tat ca polygon
      -> dem ra ngoai mot khoang (mac dinh 5 m) de noi lien nhung manh sat
         nhau va bit nhung khe hep
      -> tach thanh tung vung rieng, bo vung nho hon nguong
      -> [neu co anh phan loai] BO NHUNG VUNG BI BIEN BAO QUANH
      -> lap lo hong ben trong, nhung [neu co anh phan loai] KHONG LAP
         nhung lo hong von la mat bien
      -> ghi ra lop moi

Hai buoc trong ngoac chinh la cho noi voi khoi nhan dien. Tu ban 1.2, anh
phan loai cua thuat toan 1 va 2 mang ba gia tri: 1 = rung, 2 = khong phai
rung, 3 = MAT BIEN do buoc rang buoc suy ra. Thuat toan 5 doc thang gia tri 3
do nen no dung dung cai mat bien ma khoi nhan dien da tinh, khong phai doan
lai. Nho vay buoc chuan hoa khong con roi rac voi phan phan loai nua.

Khong dua anh phan loai vao thi thuat toan van chay, chi thuan hinh hoc nhu
truoc: gop, lap het lo, dem bien.
"""

import datetime
import os

from qgis.core import (QgsProcessing, QgsProcessingException,
                       QgsProcessingParameterFeatureSource,
                       QgsProcessingParameterFeatureSink,
                       QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterDistance,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterDefinition,
                       QgsCoordinateTransform, QgsProject,
                       QgsFeature, QgsFields, QgsField, QgsGeometry,
                       QgsWkbTypes)
from qgis.PyQt.QtCore import QVariant

from .co_ban import ThuatToanNen


class GhepRanhGioi(ThuatToanNen):

    INPUT = 'INPUT'
    ANH_LOP = 'ANH_LOP'
    BO_BIEN_BAO = 'BO_BIEN_BAO'
    NGAN_CACH = 'NGAN_CACH'
    GIU_LO_BIEN = 'GIU_LO_BIEN'
    DEM = 'DEM'
    MIN_HA = 'MIN_HA'
    GIU_LO = 'GIU_LO'
    CO_LAI = 'CO_LAI'
    LON_NHAT = 'LON_NHAT'
    DON_GIAN = 'DON_GIAN'
    MA_RUNG = 'MA_RUNG'
    NGUONG_XS = 'NGUONG_XS'
    DAT_TOI_THIEU = 'DAT_TOI_THIEU'
    LO_BIEN_MIN = 'LO_BIEN_MIN'
    OUTPUT = 'OUTPUT'

    def createInstance(self):
        return GhepRanhGioi()

    def name(self):
        return 'rnm_ghep_ranh_gioi'

    def displayName(self):
        return self.tr('5. Ghép ranh giới — lấp lỗ, đệm biên, bỏ vùng giữa biển')

    def shortHelpString(self):
        return self.tr(
            'Buoc chuan hoa cuoi cung cho lop ranh gioi: noi cac manh gan '
            'nhau, lap lo hong ben trong, dem ra ngoai mot khoang, va BO '
            'NHUNG VUNG BI BIEN BAO QUANH.\n\n'
            '── NOI VOI KET QUA PHAN LOAI ────────────────────────────\n'
            'O "Anh phan loai" la cho noi buoc nay voi khoi nhan dien. Hay '
            'chon dung anh ket qua cua thuat toan 1 (o "Anh phan loai nhi '
            'phan") hoac thuat toan 2 — KHONG phai anh ve tinh goc. Thuat toan '
            'doc anh do, suy ra mat bien bang dung quy tac cua buoc rang buoc '
            '(thanh phan lien thong lon nhat cua phan khong phai rung co cham '
            'bien anh), roi:\n\n'
            '  1. BO VUNG BI BIEN BAO QUANH — vung nao ma chung quanh khong '
            'con lay noi 0,5 ha dat hay bai nao khac, tuc noi giua bien, thi '
            'bi bo. Dai rung chinh khong bao gio bi bo vi phia trong no dinh '
            'vao ca vung dat trong de.\n'
            '  2. BO VUNG BI BIEN NGAN CACH — keo doan thang ngan nhat tu '
            'vung do toi DAI RUNG CHINH roi dem xem doan ay di qua bao nhieu '
            'met mat bien; qua nguong (mac dinh 50 m) thi bo. Luat nay bat '
            'duoc nhung dam nam han ben kia vung bien — thu ma luat tren bo '
            'sot, vi chung van noi vong ra bo qua dai nuoc duc mo hinh xep vao '
            'lop 2. Dat 0 de tat.\n'
            '  3. KHONG LAP LO LA MAT BIEN — vung nuoc nam lot ben trong ranh '
            'gioi ma thuc su la bien thi giu nguyen lam lo, khong bi to xanh. '
            'Lach trieu nho, khoang trong giua tan, cho bi may che van duoc lap '
            'binh thuong.\n\n'
            'Anh xac suat 0–1 cung dung duoc: khi do o "Nguong xac suat" quyet '
            'dinh cho nao tinh la rung, nen dat dung bang muc loang da dung o '
            'thuat toan 1 (mac dinh 0,41). Voi ban do 5 lop thi dat MA LOP '
            'RUNG = 3.\n\n'
            'De trong o anh phan loai thi thuat toan van chay, chi thuan hinh '
            'hoc: gop, lap het lo, dem bien.\n\n'
            '── CAC THAM SO KHAC ─────────────────────────────────────\n'
            'KHOANG DEM — mac dinh 5 m. Hai manh cach nhau duoi hai lan khoang '
            'dem se dinh lai thanh mot. Dat 0 neu chi muon lap lo.\n'
            'BO VUNG NHO HON — bo cac manh vun con sot lai (ha).\n'
            'GIU LO LON HON — 0 nghia la lap het moi lo hong; dat 2 thi nhung '
            'lo rong hon 2 ha duoc giu lai ke ca khi khong phai bien.\n'
            'CO LAI SAU KHI DEM — bat thi ranh gioi tro ve dung vi tri cu, chi '
            'giu tac dung noi manh va lap lo.\n\n'
            'Bang thuoc tinh ghi SO_LO_LAP (so lo da lap), LO_HA (dien tich '
            'cac lo do) va LO_BIEN (so lo giu lai vi la mat bien).\n\n'
            'Dien tich lop nay la DIEN TICH RANH GIOI PHAN BO, khong phai dien '
            'tich tan rung. Bao cao dien tich rung phai dung truong RNM_HA cua '
            'lop sinh boi thuat toan 1 hoac 3.')

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            self.INPUT, self.tr('Lớp ranh giới cần chuẩn hoá'),
            types=[QgsProcessing.TypeVectorPolygon]))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.ANH_LOP,
            self.tr('Ảnh phân loại (bước 1 hoặc 2), hoặc ảnh vệ tinh gốc '
                    '— để biết chỗ nào là biển'),
            optional=True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.BO_BIEN_BAO, self.tr('   Bỏ những vùng bị biển bao quanh'),
            defaultValue=True))
        self.addParameter(QgsProcessingParameterNumber(
            self.NGAN_CACH,
            self.tr('   Bỏ vùng mà đường nối tới dải rừng chính cắt qua biển '
                    'quá (m) | 0 = tắt'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=50.0, minValue=0.0, maxValue=100000.0))
        self.addParameter(QgsProcessingParameterBoolean(
            self.GIU_LO_BIEN, self.tr('   Không lấp lỗ hổng là mặt biển'),
            defaultValue=True))
        self.addParameter(QgsProcessingParameterDistance(
            self.DEM, self.tr('Khoảng đệm quanh polygon (m)'),
            parentParameterName=self.INPUT, defaultValue=5.0,
            minValue=0.0, maxValue=10000.0))
        self.addParameter(QgsProcessingParameterNumber(
            self.MIN_HA, self.tr('Bỏ vùng nhỏ hơn (ha)'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=0.1, minValue=0.0, maxValue=100000.0))
        self.addParameter(QgsProcessingParameterNumber(
            self.GIU_LO, self.tr('Giữ lại lỗ lớn hơn (ha) | 0 = lấp hết'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=0.0, minValue=0.0, maxValue=100000.0))
        self.addParameter(QgsProcessingParameterBoolean(
            self.CO_LAI,
            self.tr('Co lại sau khi đệm (giữ nguyên vị trí đường biên)'),
            defaultValue=False))
        self.addParameter(QgsProcessingParameterBoolean(
            self.LON_NHAT, self.tr('Chỉ giữ vùng lớn nhất'),
            defaultValue=False))
        self.addParameter(QgsProcessingParameterNumber(
            self.DON_GIAN, self.tr('Đơn giản hoá đường biên (m) | 0 = không'),
            type=QgsProcessingParameterNumber.Double,
            defaultValue=0.0, minValue=0.0, maxValue=1000.0))

        for p in (
            QgsProcessingParameterNumber(
                self.MA_RUNG, self.tr('Mã lớp rừng trong ảnh phân loại'),
                type=QgsProcessingParameterNumber.Integer,
                defaultValue=1, minValue=1, maxValue=255),
            QgsProcessingParameterNumber(
                self.NGUONG_XS,
                self.tr('Ngưỡng xác suất (chỉ dùng khi đưa vào ảnh xác suất)'),
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.41, minValue=0.01, maxValue=0.99),
            QgsProcessingParameterNumber(
                self.DAT_TOI_THIEU,
                self.tr('Đất kèm theo tối thiểu để giữ một vùng (ha)'),
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.5, minValue=0.0, maxValue=100000.0),
            QgsProcessingParameterNumber(
                self.LO_BIEN_MIN,
                self.tr('Chỉ giữ lỗ biển lớn hơn (ha)'),
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.1, minValue=0.0, maxValue=100000.0)):
            p.setFlags(p.flags() | QgsProcessingParameterDefinition.FlagAdvanced)
            self.addParameter(p)

        self.addParameter(QgsProcessingParameterFeatureSink(
            self.OUTPUT, self.tr('Ranh giới đã chuẩn hoá'),
            type=QgsProcessing.TypeVectorPolygon))

    # ── giup viec ────────────────────────────────────────────────────
    @staticmethod
    def _cac_phan(geom):
        if geom is None or geom.isEmpty():
            return []
        if geom.isMultipart():
            return [g for g in geom.asGeometryCollection()
                    if g is not None and not g.isEmpty()]
        return [geom]

    @staticmethod
    def _lap_lo(geom, giu_lo_m2, la_bien=None):
        """Bo cac vong trong. Tra ve (hinh, so lo lap, dien tich, so lo bien)."""
        try:
            vong = geom.asPolygon()
        except Exception:
            vong = None
        if not vong:
            return geom, 0, 0.0, 0
        ngoai, giu = vong[0], []
        n_lap, dt_lap, n_bien = 0, 0.0, 0
        for r in vong[1:]:
            lo = QgsGeometry.fromPolygonXY([r])
            dt = lo.area()
            if giu_lo_m2 > 0 and dt > giu_lo_m2:
                giu.append(r)
                continue
            if la_bien is not None and la_bien(lo, dt):
                giu.append(r)
                n_bien += 1
                continue
            n_lap += 1
            dt_lap += dt
        if not n_lap and not giu:
            return geom, 0, 0.0, n_bien
        return QgsGeometry.fromPolygonXY([ngoai] + giu), n_lap, dt_lap, n_bien

    # ── chay ─────────────────────────────────────────────────────────
    def processAlgorithm(self, parameters, context, feedback):
        nguon = self.parameterAsSource(parameters, self.INPUT, context)
        if nguon is None:
            raise QgsProcessingException('Thieu lop ranh gioi dau vao!')
        rl = self.parameterAsRasterLayer(parameters, self.ANH_LOP, context)
        bo_bien = self.parameterAsBoolean(parameters, self.BO_BIEN_BAO, context)
        ngan_cach = self.parameterAsDouble(parameters, self.NGAN_CACH, context)
        giu_lo_bien = self.parameterAsBoolean(parameters, self.GIU_LO_BIEN,
                                              context)
        dem = self.parameterAsDouble(parameters, self.DEM, context)
        min_ha = self.parameterAsDouble(parameters, self.MIN_HA, context)
        giu_lo = self.parameterAsDouble(parameters, self.GIU_LO, context)
        co_lai = self.parameterAsBoolean(parameters, self.CO_LAI, context)
        lon_nhat = self.parameterAsBoolean(parameters, self.LON_NHAT, context)
        don_gian = self.parameterAsDouble(parameters, self.DON_GIAN, context)
        ma_rung = self.parameterAsInt(parameters, self.MA_RUNG, context)
        nguong_xs = self.parameterAsDouble(parameters, self.NGUONG_XS, context)
        dat_tt = self.parameterAsDouble(parameters, self.DAT_TOI_THIEU, context)
        lo_bien_min = self.parameterAsDouble(parameters, self.LO_BIEN_MIN,
                                             context)
        log = self._log(feedback)

        crs = nguon.sourceCrs()
        if crs.isGeographic():
            feedback.reportError(
                'CANH BAO: lop dau vao dung he toa do dia ly (do), nen khoang '
                'dem tinh bang met va dien tich tinh bang ha deu KHONG dung. '
                'Hay chuyen lop sang he toa do phang (vi du VN-2000 / TM-3) '
                'roi chay lai.', False)

        truong = QgsFields()
        for ten, kieu, do_dai in (('MA_VUNG', QVariant.Int, 0),
                                  ('LOP', QVariant.String, 40),
                                  ('AREA_HA', QVariant.Double, 0),
                                  ('RNM_HA', QVariant.Double, 0),
                                  ('TY_LE', QVariant.Double, 0),
                                  ('CHU_VI_M', QVariant.Double, 0),
                                  ('DEM_M', QVariant.Double, 0),
                                  ('SO_LO_LAP', QVariant.Int, 0),
                                  ('LO_HA', QVariant.Double, 0),
                                  ('LO_BIEN', QVariant.Int, 0),
                                  ('NGUON', QVariant.String, 80),
                                  ('NGAY', QVariant.String, 20)):
            f = QgsField(ten, kieu)
            if do_dai:
                f.setLength(do_dai)
            truong.append(f)
        sink, dest = self.parameterAsSink(
            parameters, self.OUTPUT, context, truong,
            QgsWkbTypes.Polygon, crs)
        if sink is None:
            raise QgsProcessingException('Khong tao duoc lop ket qua!')

        # 1. Gom va hop nhat
        hinh = []
        tong = nguon.featureCount() or 0
        for i, ft in enumerate(nguon.getFeatures()):
            if feedback.isCanceled():
                return {}
            g = ft.geometry()
            if g is None or g.isEmpty():
                continue
            if not g.isGeosValid():
                g = g.makeValid()
                if g is None or g.isEmpty():
                    continue
            hinh.append(g)
            if tong:
                feedback.setProgress(int(i / tong * 15))
        if not hinh:
            raise QgsProcessingException('Lop dau vao khong co polygon nao!')
        log('[VAO] %d polygon' % len(hinh))

        hop = QgsGeometry.unaryUnion(hinh)
        if hop is None or hop.isEmpty():
            raise QgsProcessingException('Hop nhat khong ra hinh hoc nao!')
        log('  Hop nhat: %.2f ha' % (hop.area() / 1e4))
        feedback.setProgress(25)

        # 2. Dem ra ngoai
        if dem > 0:
            hop = hop.buffer(dem, 8)
            if hop is None or hop.isEmpty():
                raise QgsProcessingException('Phep dem that bai!')
            log('  Dem ra %.2f m: %.2f ha' % (dem, hop.area() / 1e4))
            if co_lai:
                hop = hop.buffer(-dem, 8)
                if hop is None or hop.isEmpty():
                    raise QgsProcessingException(
                        'Phep co lai lam mat het hinh hoc. Hay giam khoang dem '
                        'hoac tat "Co lai sau khi dem".')
                log('  Co lai %.2f m: %.2f ha' % (dem, hop.area() / 1e4))
        feedback.setProgress(40)

        # 3. Tach vung, bo vung nho
        phan = self._cac_phan(hop)
        phan.sort(key=lambda g: -g.area())
        if lon_nhat and phan:
            phan = phan[:1]
        nguong_m2 = min_ha * 10000.0
        bo_nho = sum(1 for g in phan if g.area() < nguong_m2)
        phan = [g for g in phan if g.area() >= nguong_m2]
        if bo_nho:
            log('  Bo %d vung nho hon %g ha' % (bo_nho, min_ha))
        if not phan:
            raise QgsProcessingException(
                'Khong con vung nao sau khi loc. Hay giam "Bo vung nho hon".')

        # 4. Noi voi ket qua phan loai
        tt = None
        chuyen = None
        if rl is not None:
            from ..lib import lien_ket_lop as LK
            if rl.crs() != crs:
                chuyen = QgsCoordinateTransform(crs, rl.crs(),
                                                QgsProject.instance())
                log('  Chuyen he toa do %s -> %s de doi chieu'
                    % (crs.authid(), rl.crs().authid()))

            def sang_anh(g):
                if chuyen is None:
                    return g
                g2 = QgsGeometry(g)
                g2.transform(chuyen)
                return g2

            log('\nDoc anh de suy ra mat bien...')
            tt = LK.doc_anh_lop(rl.source(), ma_rung=ma_rung,
                                nguong_xs=nguong_xs, log=log)
            if tt is None:
                # Anh nhieu kenh => day la ANH VE TINH GOC. Khong bat nguoi
                # dung phai chay lai thuat toan 1: tu tinh ba dac trung roi
                # suy ra mat bien, lay chinh cac vung dang co lam "phan rung".
                log('  Anh nay nhieu kenh nen hieu la anh ve tinh goc.')
                tt = LK.doc_anh_goc(rl.source(), log=log)
                LK.suy_bien_tu_anh_goc(tt, [sang_anh(g).asWkt() for g in phan],
                                       log=log)
                log('  (Duong nay khong dem duoc dien tich tan that nen truong '
                    'RNM_HA se bang 0. Muon co RNM_HA thi dua vao anh phan '
                    'loai cua thuat toan 1 hoac 2.)')

            if not tt.get('co_lop_bien') and giu_lo_bien:
                giu_lo_bien = False
                log('  (Anh khong co lop mat bien nen bo qua muc "khong lap lo '
                    'la mat bien" — lap lo binh thuong.)')
            if bo_bien:
                wkt = [sang_anh(g).asWkt() for g in phan]
                bo = LK.vung_bi_bien_bao_quanh(wkt, tt,
                                               dat_toi_thieu_ha=dat_tt,
                                               log=log)
                if bo:
                    dt_bo = sum(phan[i - 1].area() for i in bo) / 1e4
                    log('  -> bo %d vung, tong %.2f ha' % (len(bo), dt_bo))
                    phan = [g for i, g in enumerate(phan, start=1)
                            if i not in bo]
                if not phan:
                    raise QgsProcessingException(
                        'Moi vung deu bi bien bao quanh nen bi bo het. Hay tat '
                        '"Bo nhung vung bi bien bao quanh", hoac kiem tra lai '
                        'anh phan loai co dung la anh ket qua khong.')

            if ngan_cach > 0 and len(phan) > 1:
                # Dai rung chinh = vung lon nhat, danh sach da sap theo dien tich
                ga = [sang_anh(g) for g in phan]
                bo2 = LK.vung_bi_bien_ngan(ga, tt, chinh=0,
                                           nguong_m=ngan_cach, log=log)
                if bo2:
                    dt_bo = sum(phan[i - 1].area() for i in bo2) / 1e4
                    log('  -> bo them %d vung ben kia bien, tong %.2f ha'
                        % (len(bo2), dt_bo))
                    phan = [g for i, g in enumerate(phan, start=1)
                            if i not in bo2]
        elif bo_bien:
            log('  (Khong co anh phan loai nen khong xet duoc vung nao bi '
                'bien bao quanh — chi chuan hoa hinh hoc.)')
        feedback.setProgress(60)

        # 5. Lap lo, tru lo la mat bien
        la_bien = None
        if tt is not None and giu_lo_bien:
            nguong_lo = lo_bien_min * 10000.0

            def la_bien(lo, dt):
                if dt < nguong_lo:
                    return False
                from ..lib import lien_ket_lop as LK
                return LK.ty_le_bien(sang_anh(lo), tt) >= 0.6

        giu_lo_m2 = giu_lo * 10000.0
        ngay = datetime.date.today().isoformat()
        ten_nguon = os.path.basename(
            (nguon.sourceName() or '').split('|')[0])[:80]

        # Dien tich tan that tung vung, dem tu chinh anh phan loai
        tan = None
        if tt is not None and tt.get('rung') is not None:
            from ..lib import lien_ket_lop as LK
            tan = LK.dem_rung_trong_vung([sang_anh(g).asWkt() for g in phan], tt)

        n_ra, tong_lo, tong_dt_lo, tong_bien, tong_dt = 0, 0, 0.0, 0, 0.0
        tong_tan = 0.0
        for g in phan:
            if feedback.isCanceled():
                return {}
            g, n_lo, dt_lo, n_bien = self._lap_lo(g, giu_lo_m2, la_bien)
            if don_gian > 0:
                g2 = g.simplify(don_gian)
                if g2 is not None and not g2.isEmpty():
                    g = g2
            n_ra += 1
            tong_lo += n_lo
            tong_dt_lo += dt_lo
            tong_bien += n_bien
            tong_dt += g.area()
            dt_ha = g.area() / 1e4
            tan_ha = tan[n_ra - 1] if tan else 0.0
            tong_tan += tan_ha
            ft = QgsFeature(truong)
            ft.setGeometry(g)
            ft.setAttributes([n_ra, 'Rung ngap man', round(dt_ha, 4),
                              round(tan_ha, 4),
                              round(tan_ha / dt_ha * 100, 2) if dt_ha else 0.0,
                              round(g.length(), 2), float(dem), int(n_lo),
                              round(dt_lo / 1e4, 4), int(n_bien),
                              ten_nguon, ngay])
            sink.addFeature(ft)

        log('  Lap %d lo hong, tong %.2f ha' % (tong_lo, tong_dt_lo / 1e4))
        if tt is not None and giu_lo_bien:
            log('  Giu nguyen %d lo vi do la mat bien' % tong_bien)
        if tan is not None:
            log('[RA ] %d vung | ranh gioi %.2f ha | tan that %.2f ha | '
                'ty le lap day %.1f %%'
                % (n_ra, tong_dt / 1e4, tong_tan,
                   tong_tan / (tong_dt / 1e4) * 100 if tong_dt else 0))
        else:
            log('[RA ] %d vung, tong dien tich ranh gioi %.2f ha '
                '(khong co anh phan loai nen khong tinh duoc tan that)'
                % (n_ra, tong_dt / 1e4))
        feedback.setProgress(100)
        return {self.OUTPUT: dest}
