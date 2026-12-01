# RNM SPOT — Ranh giới rừng ngập mặn từ ảnh vệ tinh ba kênh

Plugin QGIS khoanh ranh giới rừng ngập mặn từ ảnh vệ tinh chỉ có ba kênh nhìn
thấy (RGB), không cần kênh cận hồng ngoại. Huấn luyện và kiểm định trên hai
cảnh SPOT-6 ven biển Thái Bình (2021 và 2024). Phiên bản **1.2.3**.

## Cài đặt nhanh

- **Bộ cài Windows:** chạy `dist/CaiDat_RNM_SPOT_1.2.3.exe`, bấm "Cài đặt".
  Đóng QGIS trước khi cài, không cần quyền quản trị.
- **Cài từ ZIP:** QGIS → Plugins → Manage and Install Plugins → Install from ZIP
  → chọn `dist/rnm_spot.zip`.

Sau khi cài: Processing Toolbox → **RNM SPOT**. Plugin cần `scikit-learn`,
`scipy`, `joblib` trong Python của QGIS (bộ cài tự kiểm tra và cài khi thiếu).
Yêu cầu QGIS ≥ 3.16. Hướng dẫn đầy đủ: `dist/HUONG_DAN_SU_DUNG.txt` và
`dist/HUONG_DAN_SU_DUNG_RNM_SPOT.docx`.

## Cấu trúc

| Thư mục / file | Nội dung |
|---|---|
| `rnm_spot/` | Mã nguồn plugin (5 thuật toán Processing) |
| `rnm_spot/mo_hinh/` | **Mô hình** Random Forest nhị phân `rnm_nhiphan_v2.pkl` và thông số `rnm_nhiphan_v2.json` |
| `du_lieu_nhan/` | **Nhãn huấn luyện**: GeoPackage 556 polygon mẫu, nhãn gốc JSON, toạ độ ô mẫu — xem `du_lieu_nhan/README.md` |
| `installer/cai_dat.py` | Mã nguồn bộ cài (giao diện Tkinter) |
| `build_installer.py` | Dựng lại `dist/rnm_spot.zip` và file `.exe` |
| `dist/` | Bản giao hàng: bộ cài `.exe`, `rnm_spot.zip`, hướng dẫn sử dụng |
| `kiem_chung/` | Hình và nhật ký kiểm chứng kết quả |
| `tai_lieu/` | Script dựng tài liệu hướng dẫn `.docx` và hình minh hoạ |

## Năm thuật toán

1. **Ranh giới rừng ngập mặn (một bước)** — thuật toán chính.
2. Phân loại rừng ngập mặn (ảnh nhị phân, kèm ảnh xác suất).
3. Gộp vùng từ ảnh phân loại có sẵn.
4. Huấn luyện lại mô hình từ lớp mẫu.
5. Ghép ranh giới (lấp lỗ, đệm biên, bỏ vùng bị biển bao quanh).

## Mô hình

Random Forest nhị phân (rừng ngập mặn / không phải), 300 cây, 22 đặc trưng bất
biến với phép kéo giãn ảnh; trễ hai ngưỡng lõi 0,60 / loang 0,41. Học từ 27 244
pixel của 278 ô mẫu.

| Kiểm định | OA | Kappa |
|---|---|---|
| Học 2021 → đo 2024 | 0,912 | 0,777 |
| Học 2024 → đo 2021 | 0,854 | 0,609 |
| Khác vị trí ô mẫu | 0,895 | 0,740 |
| Khác vị trí **và** khác cảnh | 0,906 | 0,760 |

**Giới hạn:** chỉ huấn luyện trên một vùng 46,9 km² ven biển Thái Bình. Đã chứng
minh chuyển giao giữa hai thời điểm, **chưa** chứng minh chuyển sang vùng địa lý
khác. Nhãn tham chiếu là kết quả giải đoán ảnh, không có số liệu thực địa.

## Dựng lại bộ cài

Cần Python có PyInstaller và Pillow (không dùng Python của QGIS):

```
python build_installer.py
```

Kết quả nằm ở `dist/`. Thư mục tạm `build/` không đưa lên git.
