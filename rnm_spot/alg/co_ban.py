# -*- coding: utf-8 -*-
"""Lop nen dung chung cho cac thuat toan trong hop cong cu."""

import os

from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import QIcon
from qgis.core import QgsProcessingAlgorithm, QgsProcessingException

THU_MUC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NHOM = 'Rung ngap man (SPOT)'

# Cac muc bat rung dat san: (ten hien trong o chon, nguong loi, muc loang).
# Loi = pixel phai chac chan den muc nao thi moi duoc lam hat giong cho mot
# mang rung; loang = tu hat giong do lan ra den muc nao thi dung.
MUC_NGUONG = [
    ('Chặt — chỉ tán dày (lõi 0,70 · loang 0,50)', 0.70, 0.50),
    ('Cân bằng — khuyên dùng (lõi 0,60 · loang 0,41)', 0.60, 0.41),
    ('Rộng — thêm dải thưa ngoài rìa (lõi 0,60 · loang 0,35)', 0.60, 0.35),
    ('Rất rộng — ôm cả bãi có bụi rải rác (lõi 0,55 · loang 0,30)', 0.55, 0.30),
    ('Tự chọn — dùng hai ô số bên dưới', None, None),
]
MUC_MAC_DINH = 1
TEN_MUC = [t for t, _, _ in MUC_NGUONG]


class ThuatToanNen(QgsProcessingAlgorithm):

    def tr(self, s):
        return QCoreApplication.translate('RnmSpot', s)

    def group(self):
        return self.tr(NHOM)

    def groupId(self):
        return 'rnm_spot'

    def icon(self):
        p = os.path.join(THU_MUC, 'icon.png')
        return QIcon(p) if os.path.exists(p) else QgsProcessingAlgorithm.icon(self)

    def kiem_tra_thu_vien(self):
        from ..lib.dac_trung import kiem_tra_thu_vien
        thieu = kiem_tra_thu_vien()
        if thieu:
            raise QgsProcessingException(
                'Thieu thu vien Python: %s.\n\n'
                'Chay lai bo cai dat cua plugin va chon "Cai thu vien con '
                'thieu", hoac mo OSGeo4W Shell roi go:\n'
                '    python -m pip install --user %s'
                % (', '.join(thieu), ' '.join(thieu)))

    def _log(self, feedback):
        return lambda *a: feedback.pushInfo(' '.join(str(x) for x in a))

    def lay_nguong(self, parameters, context, log, ten_muc='MUC',
                   ten_cao='NGUONG_CAO', ten_thap='NGUONG'):
        """Doc muc bat rung: lay tu o chon san, hoac tu hai o so neu tu chon."""
        i = self.parameterAsEnum(parameters, ten_muc, context)
        i = min(max(i, 0), len(MUC_NGUONG) - 1)
        ten, cao, thap = MUC_NGUONG[i]
        tu_chon = cao is None
        if tu_chon:
            cao = self.parameterAsDouble(parameters, ten_cao, context)
            thap = self.parameterAsDouble(parameters, ten_thap, context)
        if cao and thap > cao:
            raise QgsProcessingException(
                'Nguong loi (%.2f) phai lon hon hoac bang muc loang (%.2f). '
                'Loi la cho chac chan nhat cua mang rung, muc loang la cho '
                'nhat nhat con duoc tinh la rung.' % (cao, thap))
        log('  Muc bat rung: %s%s'
            % (ten.split('—')[0].strip(),
               '' if tu_chon else ' (dat san)'))
        log('    -> nguong loi %.2f, muc loang %.2f%s'
            % (cao, thap, '  [tat tre hai nguong]' if not cao else ''))
        return cao, thap
