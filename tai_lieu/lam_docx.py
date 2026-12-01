# -*- coding: utf-8 -*-
"""
Dung file huong dan su dung dang .docx cho plugin RNM SPOT.

Chay bang Python co python-docx va Pillow (KHONG phai python cua QGIS):
    python tai_lieu\\lam_docx.py

Anh minh hoa nam trong tai_lieu\\hinh, chup truc tiep tu QGIS dang chay qua
QGIS MCP cong 9876: panel Processing Toolbox, hai hop thoai thuat toan
(processing.createAlgorithmDialog roi widget.grab()), khung ban do va bang
thuoc tinh.
"""
import os
from PIL import Image
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

GOC = os.path.dirname(os.path.abspath(__file__))
H = os.path.join(GOC, 'hinh')
TAM = os.path.join(GOC, 'hinh_cat')
PB = '1.2.3'
RA = os.path.join(os.path.dirname(GOC), 'dist',
                  'HUONG_DAN_SU_DUNG_RNM_SPOT_%s.docx' % PB)
os.makedirs(TAM, exist_ok=True)

XANH = RGBColor(0x1a, 0x70, 0x40)
XAM = RGBColor(0x55, 0x55, 0x55)


def cat(ten, hop, ra):
    p = os.path.join(TAM, ra)
    im = Image.open(os.path.join(H, ten))
    if hop:
        im = im.crop(hop)
    im.save(p)
    return p


doc = Document()
st = doc.styles['Normal']
st.font.name = 'Segoe UI'
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Segoe UI')
for s in doc.sections:
    s.top_margin = s.bottom_margin = Cm(2)
    s.left_margin = s.right_margin = Cm(2.2)


def h(txt, muc=1):
    p = doc.add_heading(txt, muc)
    for r in p.runs:
        r.font.color.rgb = XANH
        r.font.name = 'Segoe UI'
    return p


def vb(txt, dam=False, nghieng=False, co=10.5, mau=None):
    p = doc.add_paragraph()
    r = p.add_run(txt)
    r.bold, r.italic = dam, nghieng
    r.font.size = Pt(co)
    if mau is not None:
        r.font.color.rgb = mau
    p.paragraph_format.space_after = Pt(6)
    return p


def gach(txt):
    p = doc.add_paragraph(txt, style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    return p


def so(txt):
    p = doc.add_paragraph(txt, style='List Number')
    p.paragraph_format.space_after = Pt(3)
    return p


def hinh(duong_dan, rong=16.0, chu_thich=None):
    doc.add_picture(duong_dan, width=Cm(rong))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if chu_thich:
        p = doc.add_paragraph()
        r = p.add_run(chu_thich)
        r.italic = True
        r.font.size = Pt(9)
        r.font.color.rgb = XAM
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(10)


def bang(tieu_de, hang, rong=None):
    t = doc.add_table(rows=1, cols=len(tieu_de))
    t.style = 'Light Grid Accent 1'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(tieu_de):
        o = t.rows[0].cells[i]
        o.text = ''
        r = o.paragraphs[0].add_run(c)
        r.bold = True
        r.font.size = Pt(9.5)
    for d in hang:
        cs = t.add_row().cells
        for i, c in enumerate(d):
            cs[i].text = ''
            r = cs[i].paragraphs[0].add_run(str(c))
            r.font.size = Pt(9.5)
    if rong:
        for i, w in enumerate(rong):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def khung(tieu, noi_dung, mau='FFF3CD'):
    t = doc.add_table(rows=1, cols=1)
    o = t.rows[0].cells[0]
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear')
    sh.set(qn('w:fill'), mau)
    o._tc.get_or_add_tcPr().append(sh)
    o.text = ''
    p = o.paragraphs[0]
    r = p.add_run(tieu)
    r.bold = True
    r.font.size = Pt(10)
    p2 = o.add_paragraph()
    r2 = p2.add_run(noi_dung)
    r2.font.size = Pt(10)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ── Bia ──────────────────────────────────────────────────────────────
p = doc.add_paragraph()
r = p.add_run('HƯỚNG DẪN SỬ DỤNG')
r.bold = True
r.font.size = Pt(13)
r.font.color.rgb = XAM
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = doc.add_paragraph()
r = p.add_run('PLUGIN RNM SPOT\nKhoanh ranh giới rừng ngập mặn trong QGIS')
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = XANH
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = doc.add_paragraph()
r = p.add_run('Phiên bản %s  ·  QGIS 3.16 trở lên  ·  Windows' % PB)
r.font.size = Pt(11)
r.font.color.rgb = XAM
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

hinh(cat('h_ketqua_canvas.png', None, 'bia.png'), 15.5,
     'Lớp ranh giới rừng ngập mặn do plugin sinh ra, phủ trên ảnh SPOT-6 '
     '23/12/2021 vùng ven biển Thái Bình.')

vb('Plugin nhận ảnh vệ tinh chỉ có ba kênh nhìn thấy (đỏ, lục, lam) và trả '
   'về lớp ranh giới rừng ngập mặn dạng vector. Không cần kênh cận hồng '
   'ngoại, không cần hiệu chỉnh bức xạ, không cần đặt ngưỡng bằng tay.')
vb('Tài liệu này chia cho hai nhóm người dùng. Người làm bản đồ chỉ cần đọc '
   'mục 1 và mục 5. Ba mục còn lại là việc của kỹ thuật viên mô hình, có ghi '
   'chú rõ ở đầu mỗi mục.')
vb('Toàn bộ ảnh chụp màn hình trong tài liệu được lấy trực tiếp từ một phiên '
   'QGIS 3.36 đang chạy thật, không phải ảnh dựng lại.', nghieng=True,
   co=9.5, mau=XAM)

doc.add_page_break()

# ── 1. Cai dat ───────────────────────────────────────────────────────
h('1. Cài đặt vào QGIS', 1)
vb('Bộ cài là một file .exe duy nhất. Nó chép plugin vào hồ sơ người dùng của '
   'QGIS và bật sẵn, không đụng vào thư mục cài đặt QGIS, không sửa registry, '
   'không cần quyền quản trị.')

h('1.1. Các bước', 2)
so('Đóng QGIS nếu đang mở. Không bắt buộc, nhưng đóng trước thì plugin có '
   'ngay, không phải khởi động lại.')
so('Chạy file CaiDat_RNM_SPOT_%s.exe. Windows có thể hiện cảnh báo SmartScreen '
   'vì file chưa ký số: bấm "More info" rồi "Run anyway".' % PB)
so('Cửa sổ hiện ra như hình dưới. Ô trên là hồ sơ QGIS sẽ cài vào, ô dưới là '
   'Python của QGIS. Bộ cài tự dò, thường không phải sửa gì.')
so('Bấm "Cài đặt". Nhật ký bên dưới sẽ báo đã chép bao nhiêu file và đã bật '
   'plugin trong QGIS3.ini.')
so('Nếu dòng nhật ký báo thiếu thư viện, bấm "Cài thư viện còn thiếu" và chờ '
   '(cần Internet). Máy đã cài đủ thì nút này báo "Đủ rồi".')
so('Mở QGIS.')

hinh(cat('giao_dien_bo_cai.png', (35, 20, 776, 560), 'bo_cai.png'), 15.0,
     'Hình 1. Cửa sổ bộ cài. Dòng cuối nhật ký cho biết Python của QGIS đã '
     'có đủ scikit-learn, scipy và joblib.')

h('1.2. Kiểm tra đã cài được chưa', 2)
vb('Trong QGIS, mở Processing → Toolbox (phím tắt Ctrl+Alt+T). Gõ "RNM" vào ô '
   'tìm kiếm. Phải thấy nhóm RNM SPOT với năm thuật toán đánh số từ 1 đến 5.')
hinh(cat('h_toolbox.png', (0, 0, 551, 366), 'toolbox.png'), 12.5,
     'Hình 2. Nhóm RNM SPOT trong Processing Toolbox sau khi cài xong.')

khung('Nếu không thấy nhóm RNM SPOT',
      'Khởi động lại QGIS. Vẫn không thấy thì vào Plugins → Manage and Install '
      'Plugins → Installed, tìm dòng "RNM SPOT — Ranh giới rừng ngập mặn" và '
      'tích vào ô bên trái.')

h('1.3. Gỡ plugin', 2)
vb('Chạy lại chính file .exe đó và bấm "Gỡ plugin". Thư viện Python đã cài '
   'thêm vẫn giữ nguyên vì các phần mềm khác có thể đang dùng.')

doc.add_page_break()

# ── 2. Muc 1 ─────────────────────────────────────────────────────────
h('2. Mục 1 — Ranh giới rừng ngập mặn (một bước)', 1)
khung('Dành cho người làm bản đồ',
      'Đây là thuật toán chính. Chỉ cần chọn ảnh và bấm Run là ra lớp ranh '
      'giới. Không cần biết gì về mô hình học máy.', 'E2EFDA')

vb('Vào: một ảnh vệ tinh ba kênh theo đúng thứ tự đỏ, lục, lam. Ra: một lớp '
   'vector các vùng rừng ngập mặn, kèm bảng thuộc tính có diện tích.')

h('2.1. Điền vào hộp thoại', 2)
hinh(cat('h_alg1.png', (0, 0, 900, 875), 'alg1.png'), 16.0,
     'Hình 3. Hộp thoại của mục 1. Các ô đã điền sẵn giá trị khuyên dùng, '
     'người mới chỉ cần đổi ô đầu tiên.')

bang(['Ô', 'Điền gì', 'Ý nghĩa'],
     [['Ảnh vệ tinh (R, G, B)', 'Chọn ảnh cần xử lý',
       'Ảnh 4 kênh có hồng ngoại vẫn chạy được, plugin chỉ đọc ba kênh đầu.'],
      ['Mức bắt rừng', 'Để "Cân bằng"',
       'Quyết định rừng thưa tới đâu thì còn được tính là rừng. Xem bảng ở '
       'mục 2.2.'],
      ['Hai ô "Tự chọn"', 'Bỏ qua',
       'Chỉ có tác dụng khi ô trên chọn dòng "Tự chọn".'],
      ['Ràng buộc ngoài biển là nước hết', 'Để bật',
       'Ngăn mô hình tô xanh cả vạt nước đục giữa biển. Chỉ tắt khi ảnh nội '
       'đồng không có biển.'],
      ['Bỏ các đám rừng trôi nổi giữa biển', 'Để bật',
       'Rừng ngập mặn mọc bám bờ, không mọc giữa biển.'],
      ['Khoảng cách gộp (m)', '30',
       'Hai mảnh cách nhau dưới mức này được nối thành một vùng. Muốn ranh '
       'giới liền hơn thì nâng lên 45–60.'],
      ['Bỏ mảnh nhỏ hơn (ha)', '0,05',
       'Khử nhiễu muối tiêu trước khi gộp.'],
      ['Lấp lỗ hổng nhỏ hơn (ha)', '0,5',
       'Lấp các khoảng trống nhỏ bên trong vùng.'],
      ['Chỉ giữ vùng lớn nhất', 'Để tắt',
       'Chỉ bật khi chắc chắn cả khu vực chỉ có một dải rừng liền.'],
      ['Đơn giản hoá đường biên (m)', '3',
       'Làm mượt đường biên cho nhẹ file.'],
      ['Ảnh phân loại nhị phân', 'NÊN ĐIỀN',
       'Nằm trong phần Advanced Parameters. Đặt tên file .tif để dành, mục 5 '
       'sẽ cần đến.'],
      ['Lớp ranh giới rừng ngập mặn', 'Đường dẫn file .gpkg hoặc .shp',
       'Kết quả. Để trống thì QGIS ghi ra file tạm.']],
     [3.6, 3.0, 9.0])

h('2.2. Chọn mức bắt rừng', 2)
vb('Mỗi mức gồm hai con số. Ngưỡng lõi là mức chắc chắn để một mảng được coi '
   'là có thật; mức loang là mức thấp nhất còn được tính là rừng, với điều '
   'kiện chỗ đó dính vào một lõi. Mảng nào không có lõi thì bị bỏ cả mảng — '
   'nhờ vậy vạt nước đục ngoài biển, vốn có xác suất lửng lơ quanh 0,45 trên '
   'cả mảng, không lọt vào; còn mép rừng thật thì vẫn được giữ vì nó dính vào '
   'phần tán dày bên trong.')
bang(['Mức', 'Lõi / loang', 'Đo thật trên một khung 0,9 × 1,4 km', 'Dùng khi'],
     [['Chặt', '0,70 / 0,50', '≈ 70 ha, chỉ tán dày',
       'Ảnh có mây mù trên biển, sợ nhận nhầm'],
      ['Cân bằng', '0,60 / 0,41', '72 ha (mặc định)',
       'Bản đồ để nhìn, đường biên sạch'],
      ['Rộng', '0,60 / 0,35', '75 ha, thêm dải thưa ngoài rìa',
       'Cần con số diện tích để báo cáo'],
      ['Rất rộng', '0,55 / 0,30', '81 ha, ôm cả bãi có bụi rải rác',
       'Cần diện tích đầy đủ nhất'],
      ['Tự chọn', 'Gõ tay', 'Đặt lõi = 0 thì quay về cắt một ngưỡng',
       'Khi cần thử nghiệm']],
     [2.2, 2.4, 5.6, 5.4])
vb('Thấy ranh giới bỏ sót dải thưa ngoài rìa thì nới xuống một bậc. Thấy ranh '
   'giới ăn ra cả mặt nước thì siết lên một bậc.')

h('2.3. Chạy và đọc kết quả', 2)
vb('Bấm Run. Ảnh 4565 × 4563 pixel mất khoảng 4 phút trên máy để bàn. Tab Log '
   'in ra từng bước, trong đó có cặp ngưỡng thực sự đã dùng và diện tích sau '
   'mỗi bước, tiện đối chiếu về sau.')
hinh(cat('h_bang_thuoc_tinh.png', (0, 0, 1450, 650), 'bang.png'), 16.0,
     'Hình 4. Bảng thuộc tính của lớp kết quả.')
bang(['Trường', 'Nghĩa'],
     [['MA_VUNG', 'Số thứ tự, 1 là vùng lớn nhất'],
      ['AREA_HA', 'Diện tích VÙNG, kể cả lạch triều và khoảng trống đã gộp vào'],
      ['RNM_HA', 'Diện tích TÁN THẬT, chỉ đếm pixel đúng lớp rừng'],
      ['TY_LE', 'RNM_HA / AREA_HA, cho biết vùng đó dày hay thưa'],
      ['CHU_VI_M', 'Chu vi đường biên, mét'],
      ['NGUONG_P', 'Ngưỡng đã dùng, ghi lại để truy nguyên'],
      ['NGUON', 'Tên ảnh gốc'],
      ['NGAY', 'Ngày chạy']],
     [3.4, 12.2])
khung('Báo cáo diện tích rừng phải dùng RNM_HA',
      'AREA_HA luôn lớn hơn vì nó tính cả lạch triều và khoảng trống nằm lọt '
      'bên trong ranh giới. AREA_HA là ranh giới phân bố, RNM_HA mới là diện '
      'tích rừng.')

doc.add_page_break()

# ── 3,4,5 ky thuat vien ──────────────────────────────────────────────
h('3. Mục 2 — Phân loại rừng ngập mặn (ảnh nhị phân)', 1)
khung('Phần của kỹ thuật viên mô hình',
      'Mục này không ra bản đồ dùng được ngay mà ra ảnh raster trung gian. '
      'Người làm bản đồ không cần đụng tới: mục 1 đã bao gồm bước này bên '
      'trong rồi.', 'FBE4D5')
vb('Thuật toán nạp mô hình Random Forest đã huấn luyện và phân loại ảnh, cho '
   'ra ảnh một kênh: 1 là rừng ngập mặn, 2 là không phải, 3 là mặt biển suy '
   'ra, 0 là ngoài ảnh. Xuất thêm được ảnh xác suất, mỗi pixel là một số từ 0 '
   'đến 1.')
vb('Vì sao là việc của kỹ thuật viên mô hình: sản phẩm ở đây là dữ liệu để '
   'chẩn đoán chứ không phải để giao nộp. Ảnh xác suất chỉ có ý nghĩa với '
   'người biết đọc nó — nhìn chỗ nào mô hình phân vân, chỗ nào nó chắc chắn, '
   'từ đó mới quyết định nên đặt ngưỡng nào cho cả vùng. Người dùng cuối mà '
   'mở ảnh này ra thì chỉ thấy một ảnh xám khó hiểu. Ngoài ra kết quả còn ở '
   'dạng raster, chưa gộp vùng, chưa làm sạch, chưa dùng để tính diện tích '
   'hay in bản đồ được.')
vb('Khi nào cần đến: muốn xem mô hình phân vân ở đâu trước khi chọn mức bắt '
   'rừng cho cả vùng; hoặc muốn tự cắt ngưỡng bằng công cụ khác.')

h('4. Mục 3 — Gộp vùng từ ảnh phân loại có sẵn', 1)
khung('Phần của kỹ thuật viên mô hình',
      'Chỉ cần khi đã có sẵn ảnh phân loại và muốn thử lại các tham số gộp mà '
      'không phải chạy lại mô hình.', 'FBE4D5')
vb('Thuật toán nhận một ảnh phân loại bất kỳ, lấy các pixel mang mã lớp chỉ '
   'định rồi gộp thành vùng và vec-tơ hoá. Bản đồ 5 lớp của quy trình cũ thì '
   'đặt mã lớp bằng 3.')
vb('Vì sao là việc của kỹ thuật viên mô hình: người dùng phải tự biết ảnh '
   'phân loại đưa vào được sinh ra thế nào, mã lớp nào ứng với rừng, và ảnh '
   'đó đã qua bước ràng buộc mặt biển hay chưa. Đặt sai mã lớp thì kết quả '
   'vẫn chạy trót lọt nhưng khoanh nhầm đối tượng, không có gì báo lỗi. Với '
   'người làm bản đồ thì mục 1 đã làm đúng việc này rồi, chạy lại mục 3 chỉ '
   'thêm chỗ sai.')
vb('Khi nào cần đến: đổi khoảng cách gộp hoặc ngưỡng lấp lỗ mà không muốn chờ '
   'phân loại lại bốn phút; hoặc vec-tơ hoá một bản đồ phân loại từ nguồn khác.')

h('5. Mục 4 — Huấn luyện lại mô hình từ lớp mẫu', 1)
khung('Phần của kỹ thuật viên mô hình',
      'Đây là mục duy nhất tạo ra mô hình mới. Chạy sai ở đây thì mọi kết quả '
      'về sau đều sai theo mà không có dấu hiệu gì.', 'FBE4D5')
vb('Thuật toán đọc lớp mẫu dạng polygon do người giải đoán vẽ, trích 22 đặc '
   'trưng bất biến, huấn luyện Random Forest và chạy ba phép kiểm định: '
   'chuyển thời điểm, chuyển vị trí, và chuyển cả hai. Kết quả là file .pkl '
   'nạp lại được ở mục 1 và 2.')
vb('Vì sao là việc của kỹ thuật viên mô hình: chất lượng mô hình nằm ở tập '
   'mẫu chứ không ở nút bấm. Người chạy phải biết lớp mẫu cần những trường '
   'nào, mã lớp nào là rừng, vì sao phải gom nhóm theo ô mẫu khi kiểm định, '
   'và vì sao chỉ con số ở mức 3 mới đáng tin. Chia mẫu ngẫu nhiên theo pixel '
   'sẽ cho ra những con số 99 % hoàn toàn vô nghĩa, vì các pixel cạnh nhau '
   'trong cùng một ô mẫu gần như giống hệt nhau, mô hình chỉ việc nhớ lại. '
   'Đọc nhầm con số đó rồi đem đi báo cáo là sai lầm nặng nhất có thể mắc '
   'trong cả quy trình.')
vb('Khi nào cần đến: chuyển sang tỉnh khác, sang loại ảnh khác, hoặc sau khi '
   'đã soát và sửa lại nhãn của tập mẫu.')

doc.add_page_break()

# ── 6. Muc 5 ─────────────────────────────────────────────────────────
h('6. Mục 5 — Ghép ranh giới: lấp lỗ, đệm biên, bỏ vùng giữa biển', 1)
khung('Dành cho người làm bản đồ',
      'Đây là bước chuẩn hoá cuối cùng, chạy sau mục 1. Nó biến kết quả thô '
      'thành lớp ranh giới gọn gàng để in và để giao nộp.', 'E2EFDA')

h('6.1. Nó giải quyết ba vấn đề', 2)
bang(['Vấn đề', 'Cách xử lý'],
     [['Ranh giới vụn thành hàng chục mảnh rời',
       'Hợp nhất rồi đệm ra ngoài một khoảng, hai mảnh cách nhau dưới hai lần '
       'khoảng đệm sẽ dính lại'],
      ['Ranh giới thủng lỗ bên trong',
       'Lấp toàn bộ lỗ hổng, trừ những lỗ vốn là mặt biển'],
      ['Còn sót đám rừng nằm ngoài biển',
       'Bỏ vùng bị biển bao quanh và vùng bị biển ngăn cách với dải rừng chính']],
     [5.4, 10.2])

h('6.2. Ô "Ảnh phân loại" — chỗ nối với phần nhận diện', 2)
vb('Muốn biết chỗ nào là biển thì phải nhìn vào ảnh. Ô này nhận CẢ HAI kiểu '
   'ảnh, chọn kiểu nào cũng chạy:')
bang(['Đưa vào', 'Thuật toán làm gì', 'Thời gian', 'Có RNM_HA'],
     [['Ảnh phân loại của mục 1 hoặc mục 2 (một kênh) — NÊN DÙNG',
       'Đọc thẳng lớp mặt biển đã có sẵn trong ảnh ở giá trị 3', '2 giây',
       'Có'],
      ['Ảnh vệ tinh gốc ba kênh',
       'Tự tính ba đặc trưng của ảnh rồi suy ra mặt biển, lấy chính các vùng '
       'đang có làm phần rừng', '11 giây', 'Không'],
      ['Để trống',
       'Chỉ chuẩn hoá hình học: gộp, lấp hết lỗ, đệm biên. Không bỏ được vùng '
       'ngoài biển', 'Vài giây', 'Không']],
     [4.6, 6.6, 2.2, 2.2])
vb('Đo trên cảnh 23/12/2021: đưa ảnh phân loại vào ra 15 vùng và 1102,9 ha; '
   'đưa ảnh vệ tinh gốc vào cũng ra đúng 15 vùng và 1102,9 ha; để trống thì '
   'ra 25 vùng và 1185,5 ha, tức còn sót 10 đám ngoài biển.')
vb('Từ bản 1.2, ảnh phân loại của mục 1 và mục 2 mang ba giá trị: 1 là rừng, '
   '2 là không phải rừng, 3 là mặt biển do bước ràng buộc suy ra. Chính lớp '
   'giá trị 3 này là thứ mục 5 đọc vào.')
hinh(cat('ba_lop.png', None, 'balop.png'), 16.0,
     'Hình 5. Ảnh phân loại ba giá trị. Xanh lá là rừng, xám là không phải '
     'rừng, xanh nhạt là mặt biển suy ra.')
khung('Ảnh phân loại xuất từ bản 1.1 trở xuống không có giá trị 3',
      'Đưa ảnh cũ vào thì thuật toán vẫn chạy nhưng ghi rõ trong nhật ký là '
      'đang dùng cách thay thế yếu hơn, và tự tắt mục xét lỗ hổng. Chạy lại '
      'mục 1 bằng bản mới là có ngay.')

h('6.3. Điền vào hộp thoại', 2)
hinh(cat('h_alg5.png', (0, 0, 900, 875), 'alg5.png'), 16.0,
     'Hình 6. Hộp thoại của mục 5.')
bang(['Ô', 'Mặc định', 'Ý nghĩa'],
     [['Lớp ranh giới cần chuẩn hoá', '', 'Kết quả của mục 1'],
      ['Ảnh phân loại hoặc ảnh vệ tinh gốc', '', 'Xem bảng ở mục 6.2'],
      ['Bỏ những vùng bị biển bao quanh', 'Bật',
       'Vùng nào mà chung quanh không còn lấy nổi 0,5 ha đất hay bãi nào khác '
       'thì bỏ'],
      ['Bỏ vùng bị biển ngăn cách quá (m)', '50',
       'Kéo đoạn thẳng ngắn nhất tới dải rừng chính, đếm xem nó đi qua bao '
       'nhiêu mét mặt biển, quá 50 m thì bỏ. Đặt 0 để tắt'],
      ['Không lấp lỗ hổng là mặt biển', 'Bật',
       'Vụng nước lọt bên trong ranh giới mà thực sự là biển thì giữ nguyên '
       'làm lỗ'],
      ['Khoảng đệm quanh polygon (m)', '5',
       'Nới đường biên ra ngoài để ranh giới không bị thiếu hụt'],
      ['Bỏ vùng nhỏ hơn (ha)', '0,1', 'Khử mảnh vụn. Xem bảng ở mục 6.5'],
      ['Giữ lại lỗ lớn hơn (ha)', '0', '0 nghĩa là lấp hết mọi lỗ hổng'],
      ['Co lại sau khi đệm', 'Tắt',
       'Bật thì đường biên trở về đúng vị trí cũ, chỉ giữ tác dụng nối mảnh '
       'và lấp lỗ']],
     [4.6, 1.8, 9.2])

h('6.4. Hai luật bỏ vùng ngoài biển khác nhau thế nào', 2)
vb('Luật thứ nhất xét theo liên thông: bỏ mặt biển ra, phần còn lại vỡ thành '
   'từng khối; một vùng dính vào khối nào thì xét khối đó, nếu ngoài chính '
   'vùng ấy ra khối không còn đất hay bãi nào khác thì nó đúng là hòn đảo '
   'giữa biển. Dải rừng chính không bao giờ bị bỏ vì phía trong nó dính vào '
   'cả vùng đất trong đê rộng hàng nghìn ha.')
vb('Luật thứ hai xét theo đường đi: có những đám nằm hẳn bên kia vùng biển '
   'nhưng vẫn nối vòng ra bờ qua dải nước đục mà mô hình xếp vào lớp 2, nên '
   'luật thứ nhất không bắt được. Luật thứ hai kéo đoạn thẳng ngắn nhất từ '
   'đám đó tới dải rừng chính và đếm xem đoạn ấy đi qua bao nhiêu mét mặt '
   'biển.')
hinh(cat('ss_ngan_cach.png', None, 'ssngan.png'), 16.5,
     'Hình 7. Cảnh 23/12/2021. Giữa là khi tắt luật thứ hai, còn 73 vùng và '
     '1195 ha. Phải là khi bật, còn 35 vùng và 1108 ha: các đám nằm ngoài '
     'biển ở góc dưới phải đã hết, dải rừng chính nguyên vẹn.')
bang(['Ngưỡng ngăn cách', 'Số vùng còn lại', 'Diện tích'],
     [['0, tức tắt', '73', '1195,3 ha'],
      ['20 m', '33', '1107,4 ha'],
      ['50 m, mặc định', '35', '1107,8 ha'],
      ['500 m', '35', '1107,8 ha']],
     [5.0, 5.0, 5.6])
vb('Ngưỡng này không nhạy: từ 50 đến 500 m ra cùng một kết quả, vì một đám '
   'hoặc nằm hẳn bên kia biển hàng trăm mét, hoặc không bị ngăn chút nào. '
   'Trên cảnh thử, vùng xa nhất phải vượt 2.036 m mặt biển mới tới được dải '
   'rừng chính. Cứ để 50 m.')

h('6.5. Còn vụn quá nhiều mảnh thì chỉnh ở đâu', 2)
vb('Phần lớn mảnh vụn ngoài bãi không hề bị biển bao quanh: chúng nằm trên '
   'bãi triều, mà bãi triều thì nối liền với bờ. Muốn dọn chúng thì dùng ô '
   '"Bỏ vùng nhỏ hơn".')
bang(['Bỏ vùng nhỏ hơn', 'Số vùng còn lại', 'Diện tích'],
     [['0,1 ha, mặc định', '73', '1195,3 ha'],
      ['0,5 ha', '24', '1182,4 ha'],
      ['1 ha', '14', '1175,5 ha'],
      ['5 ha', '3', '1151,5 ha'],
      ['20 ha', '2', '1145,5 ha']],
     [5.0, 5.0, 5.6])
vb('Nâng lên 0,5 đến 1 ha thì bản đồ gọn hẳn mà chỉ mất 13 đến 20 ha. Bản đồ '
   'để in thì đặt 1 đến 5 ha; thống kê diện tích thì để 0,1 ha cho khỏi mất '
   'phần nào.')

h('6.6. Kết quả mẫu', 2)
vb('Chạy mục 1 rồi mục 5 trên cảnh 23/12/2021, đặt bỏ vùng nhỏ hơn 0,5 ha và '
   'để nguyên các mặc định còn lại:')
bang(['Chỉ số', 'Giá trị'],
     [['Số vùng', '15'],
      ['Diện tích ranh giới phân bố (AREA_HA)', '1102,9 ha'],
      ['Diện tích tán thật (RNM_HA)', '1005,3 ha'],
      ['Tỷ lệ lấp đầy', '91 %']],
     [8.0, 7.6])

doc.add_page_break()

# ── 7. Quy trinh & phu luc ───────────────────────────────────────────
h('7. Quy trình khuyến nghị, gọn trong hai bước', 1)
so('Mục 1 — chọn ảnh, để mức "Cân bằng", NHỚ điền ô "Ảnh phân loại nhị phân" '
   'trong phần Advanced Parameters. Chạy khoảng 4 phút.')
so('Mục 5 — lấy lớp vừa ra làm đầu vào, chọn đúng file ảnh phân loại vừa sinh, '
   'đặt "Bỏ vùng nhỏ hơn" theo mục đích, để nguyên phần còn lại. Chạy vài '
   'giây.')
vb('Lỡ quên điền ô ảnh phân loại ở bước 1 thì ở bước 2 cứ chọn thẳng ảnh vệ '
   'tinh gốc, kết quả vẫn như vậy, chỉ chậm hơn vài giây và không có cột '
   'RNM_HA.')
vb('Cần con số diện tích để báo cáo thì ở bước 1 đổi mức bắt rừng sang "Rộng" '
   'hoặc "Rất rộng", và ở bước 2 để "Bỏ vùng nhỏ hơn" ở mức 0,1 ha.')

h('8. Hỏi đáp nhanh', 1)
bang(['Hiện tượng', 'Cách xử lý'],
     [['Báo thiếu thư viện Python',
       'Mở lại bộ cài, chọn đúng python.exe của QGIS rồi bấm "Cài thư viện '
       'còn thiếu"'],
      ['Cài xong không thấy nhóm RNM SPOT',
       'Khởi động lại QGIS; vẫn không thấy thì bật trong Manage and Install '
       'Plugins → Installed'],
      ['Kết quả tô xanh cả mặt biển',
       'Kiểm tra ảnh có đúng thứ tự kênh R, G, B không; bật lại ràng buộc mặt '
       'biển; siết mức bắt rừng lên một bậc'],
      ['Rừng bị bỏ sót nhiều ở rìa ngoài',
       'Đổi mức bắt rừng sang "Rộng" rồi "Rất rộng"'],
      ['Ranh giới chia quá nhiều mảnh',
       'Chạy mục 5 với khoảng đệm 5–10 m, nâng "Bỏ vùng nhỏ hơn" lên 0,5–1 ha'],
      ['Mục 5 không bỏ được vùng ngoài biển',
       'Ô "Ảnh phân loại" đang để trống. Chọn ảnh phân loại của mục 1, hoặc '
       'chọn thẳng ảnh vệ tinh gốc'],
      ['Mục 5 báo lỗi "ANH VE TINH GOC" khi chọn ảnh ba kênh',
       'Lỗi của bản 1.2.2 trở xuống. Bản 1.2.3 nhận cả ảnh ba kênh'],
      ['Ranh giới bị thủng lỗ',
       'Chạy mục 5, để "Giữ lại lỗ lớn hơn" bằng 0']],
     [5.0, 10.6])

h('9. Phụ lục — Mô hình kèm theo và độ chính xác', 1)
vb('Random Forest 300 cây, 22 đặc trưng bất biến với phép kéo giãn ảnh, học '
   'trên 27.244 pixel của 278 ô mẫu giải đoán tay, hai cảnh SPOT-6 '
   'pansharpened 1,5 m ven biển Thái Bình chụp 23/12/2021 và 09/11/2024.')
bang(['Phép kiểm định', 'Độ chính xác', 'Kappa'],
     [['Khác ô mẫu và khác cảnh ảnh (nghiêm ngặt nhất)', '90,6 %', '0,760'],
      ['Cả khối, gồm hậu xử lý, đo trên 10 bản đồ', '88,6 %', '0,711']],
     [8.6, 3.6, 3.4])
vb('Con số này đo đúng cách: khác vị trí, khác ngày chụp. Những con số 99 % '
   'hay gặp trong tài liệu thường do chia ngẫu nhiên theo pixel, không nói '
   'lên điều gì về khả năng dùng cho ảnh mới.')
vb('Giới hạn cần biết:', dam=True)
gach('Mô hình đã chứng minh chuyển giao được giữa hai thời điểm, chưa chứng '
     'minh chuyển giao sang vùng địa lý khác. Sang tỉnh khác nên dán thêm ô '
     'mẫu và huấn luyện lại bằng mục 4.')
gach('Nhãn tham chiếu là kết quả giải đoán ảnh, không có số liệu thực địa.')
gach('Vùng bị mây và mù che không có cách nào phân định; plugin trả về "không '
     'phải rừng" ở đó, tạo lỗ trong lớp ranh giới.')
gach('Mô hình học ở độ phân giải 1,5 m. Ảnh thô hơn nhiều, ví dụ Sentinel-2 '
     '10 m, thì các đặc trưng kết cấu không còn cùng ý nghĩa, nên huấn luyện '
     'lại.')

doc.save(RA)
print('DA GHI:', RA, os.path.getsize(RA))
