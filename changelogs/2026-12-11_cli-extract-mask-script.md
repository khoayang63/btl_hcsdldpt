# 11/12/2026 — Script CLI tách nền & trích xuất đặc trưng cho 1 ảnh bất kỳ (`scripts/extract_mask.py`)

## 1. Thông tin chung
- **Ngày thực hiện:** `11/12/2026`
- **Tên tính năng:** Công cụ dòng lệnh (CLI) độc lập `scripts/extract_mask.py` giúp tách nền bằng `BiRefNet_lite` hoặc `Otsu` và tùy chọn trích xuất đặc trưng cho bất kỳ tệp ảnh lá lẻ nào ngoài bộ 1.200 ảnh.

## 2. Mục tiêu & Lý do thay đổi
- Trước đây dự án chỉ có `extract_features.py --regen-masks` chạy hàng loạt cho toàn bộ 1.200 ảnh trong CSDL, chưa có lệnh CLI nhanh để chạy thử tách nền (`mask`, `cutout RGBA`, `overlay contour`) và trích rút đặc trưng trên 1 ảnh đơn lẻ bất kỳ.

## 3. Chi tiết thay đổi theo từng file
- **`scripts/extract_mask.py`** (tạo mới):
  - Hỗ trợ tham số đầu vào `input` (đường dẫn ảnh bất kỳ), `--method birefnet|otsu` (mặc định `birefnet`), `--out-dir` (mặc định `temp/extracted_masks`), `--keep-size` (giữ kích thước gốc thay vì chuẩn hóa `256×256`), và `--features` (xuất thêm tệp JSON tóm tắt toàn bộ nhóm đặc trưng).
  - Xuất tự động 3 ảnh: `<tên>_mask.png` (mặt nạ nhị phân), `<tên>_cutout.png` (ảnh lá nền trong suốt RGBA), `<tên>_overlay.png` (vẽ đường viền contour lên ảnh gốc).

## 4. Kết quả kiểm chứng
- **Lệnh kiểm thử:** `.\venv\Scripts\python.exe scripts\extract_mask.py "data\test_queries\query_apple_285_JPG.rf.0311fcc68bad7d9987ffa6ec576cb9c7.jpg" --features`
- **Kết quả:** Thành công (exit code 0), tách nền `birefnet` diện tích `25,695 / 65,536 px (39.2%)`, sinh đầy đủ 4 tệp đầu ra (`_mask.png`, `_cutout.png`, `_overlay.png`, `_features.json`) trong `temp/extracted_masks/`.
