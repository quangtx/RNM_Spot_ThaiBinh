# -*- coding: utf-8 -*-
"""
Dung bao cao tom tat "Nguong loi va muc loang trong RNM SPOT" dang .docx.

Chay bang Python co python-docx va matplotlib (KHONG phai python cua QGIS):
    C:\\Python312\\python.exe tai_lieu\\lam_tomtat_nguong.py [duong_dan_ra.docx]

Mac dinh ghi ra Desktop cua nguoi dung. Hinh 1 duoc VE TU CHINH quy tac tre hai
nguong (giong lib/quy_trinh.py: giu cac manh p >= loang co it nhat mot pixel
p >= loi), tren mot hang pixel gia dinh, nen mau cot khong to bang tay.
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

GOC = os.path.dirname(os.path.abspath(__file__))
TAM = os.path.join(GOC, 'hinh_cat')
os.makedirs(TAM, exist_ok=True)
PB = '1.2.3'


def desktop():
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)
        if buf.value:
            return buf.value
    except Exception:
        pass
    return os.path.join(os.path.expanduser('~'), 'Desktop')


RA = (sys.argv[1] if len(sys.argv) > 1 else
      os.path.join(desktop(), 'RNM_SPOT_Tom_tat_nguong_loi_muc_loang.docx'))

XANH = RGBColor(0x1a, 0x70, 0x40)
XAM = RGBColor(0x55, 0x55, 0x55)
NEN_DAU = 'E3F1E8'      # nen hang tieu de bang
NEN_HOP = 'F2F7F4'      # nen hop "ba dieu can nho"

LOI, LOANG = 0.60, 0.41

# ── Hinh 1: mot hang pixel tu bien vao bo (so lieu gia dinh) ──────────────
VUNG = [
    ('Biển trong', [0.08, 0.10, 0.07, 0.12]),
    ('Nước đục', [0.44, 0.47, 0.49, 0.46, 0.45, 0.43]),
    ('Bãi bùn', [0.20, 0.18, 0.22]),
    ('Mép rừng', [0.33, 0.38, 0.45, 0.50, 0.55]),
    ('Rừng dày', [0.66, 0.72, 0.79, 0.84, 0.86, 0.82, 0.85, 0.80]),
]


def tre_hai_nguong_1d(p, cao, thap):
    """Ban mot chieu cua quy_trinh.tre_hai_nguong (lien ke = sat ben)."""
    giu = [False] * len(p)
    i = 0
    while i < len(p):
        if p[i] < thap:
            i += 1
            continue
        j = i
        while j < len(p) and p[j] >= thap:
            j += 1
        if any(v >= cao for v in p[i:j]):
            for k in range(i, j):
                giu[k] = True
        i = j
    return giu


def ve_hinh_1(duong_dan):
    p, nhan = [], []
    for ten, v in VUNG:
        nhan.append((ten, len(p), len(p) + len(v) - 1))
        p += v
    giu = tre_hai_nguong_1d(p, LOI, LOANG)

    C_GIU, C_BO, C_DUOI = '#1baf7a', '#eb6834', '#d9d8d2'
    MUC_CHU, MUC_PHU = '#0b0b0b', '#52514e'

    plt.rcParams['font.family'] = 'Segoe UI'
    fig, ax = plt.subplots(figsize=(8.2, 3.9), dpi=200)
    fig.patch.set_facecolor('white')
    for x, (v, g) in enumerate(zip(p, giu)):
        if g:
            ax.bar(x, v, width=0.78, color=C_GIU, linewidth=0)
        elif v >= LOANG:
            ax.bar(x, v, width=0.78, color=C_BO, linewidth=0,
                   hatch='////', edgecolor='white')
        else:
            ax.bar(x, v, width=0.78, color=C_DUOI, linewidth=0)

    n = len(p)
    ax.axhline(LOI, color=MUC_CHU, linewidth=1.4)
    ax.axhline(LOANG, color=MUC_CHU, linewidth=1.4, linestyle=(0, (5, 3)))
    ax.text(-0.6, LOI + 0.015, 'Ngưỡng lõi 0,60', fontsize=8.5,
            color=MUC_CHU, va='bottom', ha='left', fontweight='bold')
    ax.text(-0.6, LOANG + 0.015, 'Mức loang 0,41', fontsize=8.5,
            color=MUC_CHU, va='bottom', ha='left', fontweight='bold')

    for ten, a, b in nhan:
        ax.annotate('', xy=(a - 0.4, -0.07), xytext=(b + 0.4, -0.07),
                    xycoords=('data', 'axes fraction'),
                    textcoords=('data', 'axes fraction'),
                    arrowprops=dict(arrowstyle='-', color=MUC_PHU, lw=0.9))
        ax.text((a + b) / 2, -0.15, ten, transform=ax.get_xaxis_transform(),
                ha='center', va='top', fontsize=9, color=MUC_CHU)

    # chu thich truc tiep hai cho quan trong
    ax.text(6.5, 0.64, 'vượt mức loang\nnhưng không có lõi\n→ bỏ cả mảng',
            ha='center', va='bottom', fontsize=8, color=MUC_PHU)
    ax.text(16, 0.64, 'dính vào lõi\n→ giữ', ha='center', va='bottom',
            fontsize=8, color=MUC_PHU)
    ax.text(13.3, 0.47, 'dưới mức loang\n→ dừng', ha='center', va='bottom',
            fontsize=8, color=MUC_PHU)

    ax.set_xlim(-0.8, n - 0.2)
    ax.set_ylim(0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(['0', '0,2', '0,4', '0,6', '0,8', '1'], fontsize=8.5,
                       color=MUC_PHU)
    ax.set_ylabel('Xác suất p', fontsize=9, color=MUC_PHU)
    ax.yaxis.grid(True, color='#ecebe7', linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ('top', 'right', 'bottom'):
        ax.spines[s].set_visible(False)
    ax.spines['left'].set_color('#c3c2b7')
    ax.tick_params(axis='y', length=0)

    ax.legend(handles=[
        Patch(facecolor=C_GIU, label='Giữ — tính là rừng'),
        Patch(facecolor=C_BO, hatch='////', edgecolor='white',
              label='Bỏ — mảng không có lõi'),
        Patch(facecolor=C_DUOI, label='Dưới mức loang'),
    ], loc='upper left', bbox_to_anchor=(0.0, 1.13), ncol=3, frameon=False,
        fontsize=8.5, handlelength=1.4, columnspacing=1.6)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.86, bottom=0.17)
    fig.savefig(duong_dan, facecolor='white')
    plt.close(fig)


# ── Tro giup python-docx ───────────────────────────────────────────────
doc = Document()
st = doc.styles['Normal']
st.font.name = 'Segoe UI'
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Segoe UI')
for s in doc.sections:
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin = s.bottom_margin = Cm(2)
    s.left_margin = s.right_margin = Cm(2.2)
for ten in ('List Bullet', 'List Number'):
    doc.styles[ten].font.name = 'Segoe UI'
    doc.styles[ten].font.size = Pt(11)


def h(txt, muc=1):
    p = doc.add_heading(txt, muc)
    for r in p.runs:
        r.font.color.rgb = XANH
        r.font.name = 'Segoe UI'
        r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Segoe UI')
    p.paragraph_format.keep_with_next = True
    return p


def them_run(p, txt):
    """Cho phep **dam** trong chuoi: 'abc **xyz** def'."""
    phan = txt.split('**')
    for i, s in enumerate(phan):
        if s:
            r = p.add_run(s)
            r.bold = (i % 2 == 1)
    return p


def vb(txt, nghieng=False, co=11, mau=None, sau=6):
    p = doc.add_paragraph()
    them_run(p, txt)
    for r in p.runs:
        r.italic = nghieng
        r.font.size = Pt(co)
        if mau is not None:
            r.font.color.rgb = mau
    p.paragraph_format.space_after = Pt(sau)
    return p


def gach(txt):
    p = doc.add_paragraph(style='List Bullet')
    them_run(p, txt)
    p.paragraph_format.space_after = Pt(3)
    return p


def so(txt):
    p = doc.add_paragraph(style='List Number')
    them_run(p, txt)
    p.paragraph_format.space_after = Pt(3)
    return p


def to_nen(o, mau):
    tcPr = o._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), mau)
    tcPr.append(shd)


def bang(dau, dong, rong, co=10):
    t = doc.add_table(rows=1, cols=len(dau))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, txt in enumerate(dau):
        o = t.rows[0].cells[i]
        o.text = ''
        r = o.paragraphs[0].add_run(txt)
        r.bold = True
        r.font.size = Pt(co)
        to_nen(o, NEN_DAU)
    for d in dong:
        o_hang = t.add_row().cells
        for i, txt in enumerate(d):
            o_hang[i].text = ''
            them_run(o_hang[i].paragraphs[0], txt)
            for r in o_hang[i].paragraphs[0].runs:
                r.font.size = Pt(co)
    for hang in t.rows:
        for i, w in enumerate(rong):
            hang.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def hop_ghi_nho(tieu_de, dong):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    o = t.rows[0].cells[0]
    o.width = Cm(16.6)
    to_nen(o, NEN_HOP)
    p = o.paragraphs[0]
    r = p.add_run(tieu_de)
    r.bold = True
    r.font.color.rgb = XANH
    p.paragraph_format.space_after = Pt(4)
    for i, txt in enumerate(dong, 1):
        p = o.add_paragraph()
        them_run(p, '%d.  %s' % (i, txt))
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Cm(0.3)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ── Noi dung ───────────────────────────────────────────────────────────
p = doc.add_paragraph()
r = p.add_run('Ngưỡng lõi và mức loang trong RNM SPOT')
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = XANH
p.paragraph_format.space_after = Pt(2)
vb('Tóm tắt cách plugin quyết định pixel nào là rừng ngập mặn  ·  '
   'plugin RNM SPOT %s  ·  29/11/2026' % PB, co=10, mau=XAM, sau=12)

hop_ghi_nho('Ba điều cần nhớ', [
    '**p là độ tự tin của mô hình** (0 đến 1) rằng pixel là rừng ngập mặn. '
    'p không phải độ xanh, cũng không phải một band màu.',
    '**Ngưỡng lõi quyết định có hay không**: mảng nào được công nhận là rừng. '
    '**Mức loang quyết định rộng hay hẹp**: rừng được vẽ ra tới đâu.',
    'Bị nhầm nước thành rừng thì **tăng ngưỡng lõi**. '
    'Ranh giới sót mép rừng thì **giảm mức loang**.',
])

h('1. p là gì')
vb('p là **xác suất một pixel là rừng ngập mặn**, do mô hình Random Forest '
   'tính ra. Mô hình gồm **300 cây quyết định**; mỗi cây xem các đặc trưng '
   'của pixel rồi bỏ phiếu "rừng" hoặc "không phải rừng". p là tỷ lệ phiếu '
   'bầu cho "rừng".')
gach('**p = 0,85**: khoảng 85 % số cây bầu là rừng, tức gần như chắc chắn.')
gach('**p = 0,45**: các cây chia phe gần ngang nhau, tức là máy đang phân vân.')

vb('Mô hình không nhìn thẳng vào band R, G, B. Từ 3 band đó, plugin tính ra '
   '**22 đặc trưng** cho mỗi pixel, chia thành ba nhóm:', sau=4)
bang(['Nhóm', 'Gồm những gì', 'Giúp phân biệt'], [
    ['Màu sắc', 'Tỷ lệ đỏ, lục, lam; các chỉ số xanh NGRDI, ExG, ExR',
     'Tông màu cây với nước, bùn'],
    ['Độ sáng', 'Độ sáng so với trung vị độ sáng của chính cảnh ảnh',
     'Vẫn đúng khi ảnh bị kéo giãn màu'],
    ['Kết cấu', 'Độ lốm đốm trong cửa sổ 5, 15 và 61 pixel; biên Sobel; '
     'độ tương phản độ sáng; độ đồng biến giữa ba kênh',
     'Tán cây sần, mặt nước phẳng; tách nước đục khỏi rừng'],
], rong=[2.6, 8.4, 5.6])

vb('**Vì sao không dùng thẳng độ xanh?**', sau=3)
gach('**Nước đục cũng có thể ngả xanh.** Chỉ nhìn màu thì máy rất dễ nhầm. '
     'Kết cấu mới tách được hai loại này: nước phẳng, tán cây sần.')
gach('**Ảnh SPOT-6 được giao đã bị kéo giãn màu riêng cho từng cảnh.** '
     'Trên hai cảnh Thái Bình, chỉ số xanh VARI trung bình lệch nhau khoảng '
     '31 %. Một ngưỡng độ xanh đặt cho ảnh này sẽ không dùng được cho ảnh '
     'khác. Các đặc trưng của plugin được thiết kế để không đổi khi ảnh bị '
     'kéo giãn như vậy.')
vb('**Lưu ý:** p = 0,40 **không** có nghĩa là pixel có 40 % diện tích phủ cây. '
   'p là độ tự tin của máy, không phải mật độ tán. Mép rừng thưa thường có p '
   'thấp hơn vì trông kém giống rừng điển hình, nhưng hai đại lượng này '
   'không phải một.')

h('2. Hai ngưỡng: ngưỡng lõi và mức loang')
gach('**Ngưỡng lõi**: mức "chắc chắn". Một mảng chỉ được giữ nếu có **ít nhất '
     'một pixel đạt p ≥ ngưỡng lõi**.')
gach('**Mức loang**: mức thấp nhất vẫn còn được tính là rừng. Từ lõi, vùng '
     'rừng lan sang các pixel sát bên (chung cạnh) có p ≥ mức loang, và dừng '
     'ở chỗ p tụt xuống dưới mức đó.')
gach('Mảng có p vượt mức loang nhưng **không có pixel nào đạt ngưỡng lõi** '
     'thì **bị bỏ cả mảng**.')
vb('**Hình dung như lửa cháy trên bãi cỏ:** ngưỡng lõi là tia lửa, chỉ bén ở '
   'chỗ thật khô. Mức loang là độ khô của cỏ xung quanh: lửa đã bén thì lan '
   'sang mọi đám cỏ đủ khô nằm sát bên và dừng ở chỗ cỏ ướt. Đám cỏ khô mà '
   'không có tia lửa nào thì không bao giờ cháy.')

hinh1 = os.path.join(TAM, 'tomtat_hinh1_tre_hai_nguong.png')
ve_hinh_1(hinh1)
doc.add_picture(hinh1, width=Cm(16.4))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.paragraphs[-1].paragraph_format.keep_with_next = True
vb('Hình 1. Một hàng pixel đi từ biển vào bờ, cắt với ngưỡng lõi 0,60 và '
   'mức loang 0,41. Giá trị p là số liệu giả định để minh hoạ; màu cột được '
   'tính bằng đúng quy tắc của plugin.', nghieng=True, co=9.5, mau=XAM, sau=10)

vb('**Vì sao không dùng một ngưỡng cho gọn?** So sánh trên chính ví dụ ở '
   'Hình 1:', sau=4)
bang(['Cách cắt', 'Nước đục (p ≈ 0,45)', 'Mép rừng (p 0,45–0,55)',
      'Kết quả'], [
    ['Một ngưỡng 0,41', 'Giữ — **sai**', 'Giữ', 'Nhầm nước thành rừng'],
    ['Một ngưỡng 0,60', 'Bỏ', 'Bỏ — **sót**', 'Ranh giới bị co lại'],
    ['Hai ngưỡng 0,60 / 0,41', 'Bỏ', 'Giữ', '**Đúng cả hai chỗ**'],
], rong=[4.0, 3.9, 4.1, 4.6])
vb('Hai ngưỡng lấy được cái tốt của cả hai: ngưỡng cao để **xác nhận** đâu là '
   'rừng thật, ngưỡng thấp để **vẽ rộng ra** tới mép.')

h('3. Bốn mức đặt sẵn')
vb('Ô **Mức bắt rừng** (mặc định "Cân bằng") có sẵn bốn cặp số:', sau=4)
bang(['Mức', 'Lõi', 'Loang', 'Diện tích*', 'Nên dùng khi'], [
    ['Chặt', '0,70', '0,50', '70 ha',
     'Ảnh có mây mù trên mặt biển, sợ nhận nhầm nước thành rừng'],
    ['**Cân bằng** (mặc định)', '0,60', '0,41', '72 ha',
     'Cần bản đồ đường biên sạch, ít mảnh vụn'],
    ['Rộng', '0,60', '0,35', '75 ha',
     'Cần con số diện tích để báo cáo; thêm dải thưa ngoài rìa'],
    ['Rất rộng', '0,55', '0,30', '81 ha',
     'Cần diện tích; chấp nhận ôm cả bãi có bụi rải rác'],
], rong=[3.4, 1.4, 1.5, 2.2, 8.1])
vb('* Đo thật trên một khung 0,9 × 1,4 km vùng giáp ranh rừng và bãi, ảnh '
   '09/11/2024. Ở mức loang 0,30–0,35, sai lệch diện tích ước lượng giảm từ '
   '16 % xuống còn 4 %.', co=9.5, mau=XAM)

h('4. Tự chọn hai con số')
so('Trong ô **Mức bắt rừng**, chọn dòng cuối **"Tự chọn — dùng hai ô số bên '
   'dưới"**. Nếu chọn một mức đặt sẵn thì hai ô số bị bỏ qua.')
so('Gõ **ngưỡng lõi** và **mức loang**. Ngưỡng lõi phải **lớn hơn hoặc bằng** '
   'mức loang, nếu không plugin báo lỗi và dừng.')
so('Muốn quay về cách cắt một ngưỡng như bản 1.0: đặt **ngưỡng lõi = 0**. Khi '
   'đó chỉ còn mức loang làm ngưỡng cắt.')
so('Sau khi chạy, xem nhật ký: plugin luôn in ra cặp số thực sự được dùng, '
   'ví dụ "nguong loi 0.60, muc loang 0.35".')
vb('', sau=2)
vb('**Chỉnh theo những gì thấy trên bản đồ:**', sau=4)
bang(['Thấy gì', 'Chỉnh gì'], [
    ['Ranh giới ăn ra mặt nước, vạt nước đục bị tô thành rừng',
     '**Tăng ngưỡng lõi**, ví dụ 0,60 → 0,70. Bật thêm hai ràng buộc mặt biển.'],
    ['Ranh giới sót dải rừng thưa ngoài rìa',
     '**Giảm mức loang**: thử "Rộng", rồi "Rất rộng". Vẫn thiếu thì tự chọn '
     'mức loang 0,25.'],
    ['Ảnh của vùng địa lý khác, kết quả lệch nhiều',
     'Huấn luyện lại mô hình bằng thuật toán 4 với mẫu của vùng đó.'],
], rong=[6.6, 10.0])
vb('Lưu ý: phần bãi bùn chỉ có bụi cây rải rác thì mô hình cố ý không lấy, '
   'vì trong tập mẫu chỗ đó được dán nhãn là bãi triều chứ không phải rừng.',
   co=10, mau=XAM)

h('5. Tự xem p trên ảnh của mình')
so('Chạy thuật toán 2 **"Phân loại rừng ngập mặn (ảnh nhị phân)"**, điền ô '
   '**"Ảnh xác suất 0–1 (tuỳ chọn)"** để xuất ảnh xác suất.')
so('Mở ảnh đó lên, dùng công cụ **Identify** bấm vào chỗ rừng chắc chắn, mép '
   'rừng thưa và vạt nước đục để đọc giá trị p.')
so('Rừng dày sẽ sáng rõ, gần 1. Nước đục sẽ xám xám ở khoảng giữa, thường '
   'quanh 0,45.')
so('Đặt **ngưỡng lõi cao hơn p của nước đục**, và **mức loang thấp hơn p của '
   'mép rừng**.')

vb('', sau=2)
vb('**Không nhầm với:** ràng buộc "ngoài biển là nước hết" cũng có một bước '
   'loang, nhưng là loang từ mặt biển vào bờ. Bước đó tự sinh ngưỡng từ '
   'chính ảnh và không có ô số nào để chỉnh, nên không liên quan tới hai ô '
   'ngưỡng lõi và mức loang.', co=10)

vb('Nguồn: mã nguồn plugin (lib/quy_trinh.py, lib/dac_trung.py, '
   'alg/co_ban.py, mô hình rnm_nhiphan_v2) và HUONG_DAN.txt của plugin.',
   co=9, mau=XAM)

doc.save(RA)
print(RA)
