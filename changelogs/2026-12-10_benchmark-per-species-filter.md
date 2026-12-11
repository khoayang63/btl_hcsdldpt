# 10/12/2026 — Bộ lọc đánh giá Benchmark theo từng loài (Full / Per-Species Dropdown)

## 1. Thông tin chung
- **Ngày thực hiện:** `10/12/2026`
- **Tên tính năng:** Bộ lọc chọn **Tất cả 8 loài (Full)** hoặc **từng loài riêng lẻ** trên bảng *Đối sánh Bộ đặc trưng & Độ đo (Precision@K, mAP@5)* trong tab *Benchmark & PCA Space*.

## 2. Mục tiêu & Lý do thay đổi
- Trước đây bảng benchmark trên giao diện web chỉ hiển thị kết quả gộp trên toàn bộ 40 ảnh kiểm thử (8 loài × 5 ảnh), chưa cho phép người dùng hoặc giảng viên khi chấm bảo vệ xem chi tiết `P@1`, `P@3`, `P@5`, `mAP@5` của từng loài riêng biệt cho tất cả 23 cấu hình.
- Bổ sung dữ liệu `per_species` cho từng dòng cấu hình và thêm dropdown lọc động giúp đối chiếu nhanh loài nào chính xác cao (như Nho, Khoai tây) và loài nào dễ nhầm lẫn chéo (như Táo thuộc họ Hoa hồng) ngay trên giao diện web.

## 3. Chi tiết thay đổi theo từng file
- **`scripts/benchmark.py`**:
  - Lưu thêm từ điển `per_species` (gồm `num_queries`, `p_at_1`, `p_at_3`, `p_at_5`, `map_at_5` cho từng mã loài) vào mỗi dòng trong danh sách `benchmarks` khi xuất `db/evaluation_results.json`.
- **`db/evaluation_results.json`**:
  - Chạy lại `scripts/benchmark.py --out db/evaluation_results.json` để cập nhật trường `per_species` cho đầy đủ 23 cấu hình (không thay đổi số liệu tổng thể hay CSDL SQLite).
- **`templates/index.html`**:
  - Thêm thẻ `<select class="select eval-species-select" id="evalSpeciesFilter">` trong header của card *Đối sánh Bộ đặc trưng & Độ đo*, nằm gọn cạnh badge cấu hình cao nhất.
- **`static/css/app.css`**:
  - Thêm 2 lớp `.eval-bench-controls` và `.eval-species-select` sử dụng hoàn toàn design tokens từ `static/css/tokens.css`.
- **`static/js/evaluation-view.js`**:
  - Thêm hàm `populateSpeciesFilter()` nạp danh sách loài động từ `stats.species` (không hardcode).
  - Cập nhật `renderBenchmarkTable()` để khi chuyển dropdown giữa `ALL` và từng mã loài (`APPL`, `CHER`, `GRAP`, `PEAC`, `PEPP`, `POTA`, `STRA`, `TOMA`), toàn bộ 23 dòng, dòng highlight `best-row`, badge `Cao nhất` và tooltip tự động cập nhật theo loài đang chọn.

## 4. Kết quả kiểm chứng
- **Chạy benchmark xuất JSON:** `.\venv\Scripts\python.exe scripts\benchmark.py --out db\evaluation_results.json` — thành công (`mAP@5` cao nhất tổng thể giữ nguyên `86.94%`, đầy đủ 8 loài trong `per_species` cho cả 23 cấu hình; ví dụ dòng 14 Full Manhattan: `GRAP` đạt `P@5 = 96.0%`, `APPL` đạt `P@5 = 48.0%`).
- **Kiểm tra Design Token Gates:** `node scripts/check-token-gates.mjs` — **All gates clean** (Gate 1–4 đều `CLEAN`).
