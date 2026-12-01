# Dữ liệu nhãn huấn luyện

Nhãn tham chiếu đã dùng để huấn luyện mô hình `rnm_spot/mo_hinh/rnm_nhiphan_v2.pkl`.
Ảnh nguồn: hai cảnh SPOT-6 ven biển Thái Bình (2021-12-23 và 2024-11-09),
RGB 1,5 m, hệ toạ độ **EPSG:9210** (VN-2000 / TM-3 105-45). Ảnh không kèm trong
repo vì nặng (mỗi cảnh ~63 MB) và thuộc bản quyền nhà cung cấp.

| File | Nội dung |
|---|---|
| `mau_RNM_ThaiBinh.gpkg` | **Đầu vào huấn luyện.** Lớp `mau_huanluyen`: 556 polygon = 278 ô × 2 thời điểm, mỗi polygon là ô vuông 7 × 7 px (10,5 m) ở tâm ô. Lớp `luoi_phan_bo`: 49 ô lưới dùng để rải ô mẫu. Lớp `diem_kiemdinh`: rỗng. |
| `nhan_thu_cong.json` | Nhãn gốc theo ô (280 ô, `c000`–`c279`): `a` = nhãn ảnh 2021, `b` = nhãn ảnh 2024, kèm `row`, `col`, `x`, `y`. GeoPackage được sinh từ file này. |
| `chips_meta.json` | Toạ độ và cụm k-means của 280 ô mẫu — cần khi muốn đổ nhãn về polygon lại từ đầu. |

## Bảng lớp

| `class_id` | Lớp | Số polygon |
|---|---|---|
| 1 | Nước | 82 |
| 2 | Bãi triều / bùn lộ | 30 |
| 3 | Rừng ngập mặn | 162 |
| 4 | Ao nuôi | 76 |
| 5 | Đất xây dựng / trống / nông nghiệp | 206 |

`0` = không rõ, không sinh polygon. Dữ liệu cũ có lớp `6` thì quy đổi thành `5`.
Mô hình chốt là **nhị phân**: lớp 3 là rừng, các lớp còn lại là không phải rừng.

## Lưu ý về độ tin cậy

- Trường `certainty`: `1` = người giải đoán gán (478 polygon), `2` = **AI đề xuất,
  chưa có người soát** (78 polygon, các ô `c200`–`c239`, trường `note` ghi
  "AI de xuat - can soat lai").
- Có 26 ô bị nghi dán sai nhãn (tìm bằng dự đoán chéo theo ô):
  - dán là rừng nhưng mô hình cho xác suất < 0,35:
    `c095 c134 c029 c051 c156 c018 c108 c153 c150 c071 c104 c038 c011 c039`
  - dán là nước / bãi triều nhưng mô hình cho > 0,6:
    `c211 c262 c234 c225 c275 c271 c034 c222 c270 c259 c221 c261`
- Nhãn là kết quả giải đoán ảnh, không có số liệu thực địa.

## Huấn luyện lại

Trong QGIS → Processing Toolbox → **RNM SPOT → 4. Huấn luyện lại mô hình từ lớp mẫu**:
chọn `mau_RNM_ThaiBinh.gpkg`, tên lớp `mau_huanluyen`, hai ảnh SPOT-6 với mã ảnh
`2021-12-23` và `2024-11-09`, đánh dấu "Huấn luyện nhị phân", mã lớp rừng `3`.
