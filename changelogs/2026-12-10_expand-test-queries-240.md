# 10/12/2026 — Mở rộng tập kiểm thử độc lập lên 240 ảnh (8 loài × 30 ảnh/loài) & Cập nhật Benchmark UI

## 1. Thông tin chung
- **Ngày thực hiện:** `10/12/2026`
- **Tên tính năng:** Mở rộng tập ảnh truy vấn đánh giá độc lập từ `40 ảnh` (5 ảnh/loài) lên **`240 ảnh` (30 ảnh/loài)** và cập nhật toàn bộ kết quả đánh giá 23 cấu hình + từng loài lên giao diện web.

## 2. Mục tiêu & Lý do thay đổi
- Tập kiểm thử cũ `40 ảnh` (5 ảnh/loài) có biên độ dao động thống kê lớn khi đánh giá chi tiết từng loài (mỗi ảnh chiếm 20% điểm của loài).
- Bổ sung thêm `200 ảnh` (25 ảnh/loài × 8 loài) từ tập `test/` chính thức của bộ dữ liệu COCO (`D:\Downloads\LEAF.v2i.coco\test`, kiểm tra 0 trùng lặp với 1.200 ảnh DB và 40 ảnh cũ) để nâng tổng số truy vấn kiểm thử lên `240 ảnh`, giúp các chỉ số `P@1, P@3, P@5, mAP@5` ổn định và tin cậy hơn nhiều.

## 3. Chi tiết thay đổi theo từng file
- **`data/test_queries/` & `data/test_queries_metadata.json`**:
  - Giữ nguyên 40 ảnh cũ và bổ sung 200 ảnh mới (25 ảnh/loài, `seed=42`, không trùng lặp với `leaves.original_name` trong SQLite) → tổng đúng **240 ảnh** (30 ảnh/loài).
- **`db/evaluation_results.json`**:
  - Chạy lại `scripts/benchmark.py --out db/evaluation_results.json` trên đủ 240 ảnh truy vấn (tự động cập nhật `num_queries = 240`, bảng 23 cấu hình, `per_species` cho từng loài × 30 ảnh, và `best_per_species`).
- **`templates/index.html` & `static/js/main.js`**:
  - Đồng bộ mô tả & tooltip mặc định của tab *Benchmark & PCA Space* từ `40 ảnh` sang `240 ảnh kiểm thử độc lập (8 loài × 30 ảnh)`.

## 4. Kết quả kiểm chứng
- **Benchmark 240 ảnh (`scripts/benchmark.py --out db/evaluation_results.json`):**
  - Cao nhất tổng thể: `Bộ 2C-Raw — Full (1839D, không PCA) [Block L2] · Manhattan` — `P@1 = 78.75%`, `P@3 = 72.50%`, `P@5 = 69.83%`, `mAP@5 = 81.89%`.
  - `Bộ 2C — Full + PCA (225D, giảm 87.8% chiều) [Block L2]`: Euclidean `mAP@5 = 80.81%`, Cosine `mAP@5 = 80.30%` (`P@1 = 78.33%`).
  - `P@5` theo từng loài (cấu hình cao nhất, 30 ảnh/loài): `GRAP = 93.3%`, `CHER = 84.0%`, `PEAC = 79.3%`, `STRA = 78.7%`, `POTA = 62.0%`, `TOMA = 59.3%`, `PEPP = 58.0%`, `APPL = 44.0%`.
- **Kiểm tra cấu trúc JSON:** `num_queries = 240`, đủ 8 loài với đúng `30` ảnh/loài trong `per_species`.
- **Kiểm tra Design Token Gates:** `node scripts/check-token-gates.mjs` — **All gates clean**.
