# Changelog — Cân bằng Trọng số theo Khối (Block L2-Normalization)

- **Ngày/tháng/năm:** `29/11/2026`
- **Tên tính năng:** Cân bằng trọng số giữa các khối đặc trưng bằng Block L2-Normalization (`√w_k` cho Cosine/Euclidean, tuyến tính `w_k` cho Manhattan), kèm dropdown chuyển đổi chế độ trọng số, slider tùy chỉnh động và thanh hiển thị phân bổ tỷ trọng khối.

---

## 1. Mục tiêu & Lý do thay đổi

- Trước đây ở **Bộ 2B (`Core 16D + HOG 1764D`)** và **Bộ 2C (`Full 1839D → PCA`)**, việc ghép nối thẳng Z-Score khiến khối có số chiều lớn (`HOG 1764D` chiếm `99.1%` tổng số chiều) áp đảo hoàn toàn các khối ít chiều (`Shape 4D`, `GLCM 6D`, `Color 6D`).
- Chuẩn hóa L2 riêng từng khối sao cho $\|\hat{\mathbf{f}}_k\|_2 = 1$ rồi nhân hệ số $\sqrt{w_k}$ ($\sum w_k = 1$) giúp:
  - Đóng góp thực tế của khối $k$ vào Cosine Similarity và bình phương khoảng cách Euclidean bằng chính xác $w_k$, độc lập với số chiều của khối.
  - Cho phép người dùng linh hoạt chuyển đổi trực tiếp giữa **Cân bằng theo khối (`Block L2-Norm`)**, **Z-Score thuần (Không cân bằng)** để đối chứng, các preset ưu tiên (*Hình dạng / Kết cấu / Màu sắc*) và **Tùy chỉnh Slider** theo đúng các khối của bộ đặc trưng đang chọn.
  - Hiển thị trực quan **Thanh phân bổ trọng số khối** tại tab `6. Similarity & Distances` đối chiếu tỷ trọng thực tế với tỷ trọng theo số chiều thô.

---

## 2. Chi tiết thay đổi theo từng file

- [`src/search_engine.py`](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py):
  - Tập trung cấu hình trọng số mặc định tại `DEFAULT_BLOCK_WEIGHTS` (`core_16d`, `ext_lbp_75d`, `ext_hog_1780d`, `ext_pca_95`), `BLOCK_META` và `WEIGHT_MODE_LABELS`.
  - Thêm `l2_normalize_block()`, `normalize_weight_dict()`, `resolve_block_weights()`, `compose_block_weighted()` và `_compute_block_manhattan()`.
  - Hỗ trợ `weight_mode` (`balanced`, `raw_zscore`, `shape_priority`, `texture_priority`, `color_priority`, `custom`) với ngưỡng OOD `P95` riêng cho chế độ `bal` và `raw`, trả kèm `weight_info` trong kết quả trung gian.
- [`extract_features.py`](file:///c:/Users/OS/Desktop/hcsdlpt/extract_features.py):
  - Fit `PCA 2D/3D` & `PCA 95%` trên ma trận cân bằng khối (giảm số chiều nén 95% từ `394D` xuống **`225D`**).
  - Tính ngưỡng OOD `P95` cho cả 2 chế độ `bal` / `raw` và mở rộng benchmark lên **13 cấu hình** (so sánh trực tiếp `Block L2` vs `Z-Score thuần`).
- [`app.py`](file:///c:/Users/OS/Desktop/hcsdlpt/app.py):
  - Cập nhật `/api/search` nhận `weight_mode` và các trọng số slider `w_shape`, `w_texture`, `w_color`, `w_lbp`, `w_hog`.
- [`templates/index.html`](file:///c:/Users/OS/Desktop/hcsdlpt/templates/index.html), [`static/css/views.css`](file:///c:/Users/OS/Desktop/hcsdlpt/static/css/views.css), [`static/js/search-view.js`](file:///c:/Users/OS/Desktop/hcsdlpt/static/js/search-view.js):
  - Thêm dropdown `Chế độ trọng số khối` cho Bộ 1, Bộ 2A và Bộ 2B cùng slider động theo từng bộ đặc trưng.
  - Thêm thẻ **Phân bổ trọng số giữa các khối đặc trưng** (stacked bar + legend dùng token `--chart-*`) tại tab `6. Similarity & Distances`.
- [`test/verify_cblir.py`](file:///c:/Users/OS/Desktop/hcsdlpt/test/verify_cblir.py):
  - Kiểm thử chế độ `balanced`, `raw_zscore`, `custom` weights và xác minh tổng tỷ trọng các khối = `100%`.

---

## 3. Kết quả kiểm chứng & Đối chứng Trước – Sau

### Lệnh kiểm tra đã chạy
- `node scripts/check-token-gates.mjs`: **10/10 file CLEAN** (0 lỗi trên cả 4 cổng token).
- `.\venv\Scripts\python.exe extract_features.py`: nạp `1.200/1.200` lá trong `25.6s`, nén `PCA 95%` còn `225D` và đo benchmark 13 cấu hình trên 40 ảnh kiểm thử độc lập.
- `.\venv\Scripts\python.exe test\verify_cblir.py`: **PASS toàn bộ 7 bộ kiểm thử end-to-end**.

### Đối chứng hiệu năng trên 40 ảnh kiểm thử độc lập (`BiRefNet_lite`)

| Cấu hình | Trước (Z-Score thuần) | Sau (`Block L2-Norm`) | Cải thiện |
| :--- | :---: | :---: | :---: |
| **Bộ 2C — Full + PCA (95% var) · Cosine** | `394D · P@1=72.5% · P@5=66.0% · mAP@5=77.95%` | **`225D · P@1=80.0% · P@5=71.0% · mAP@5=82.8%`** | **`+4.85% mAP@5` · `+7.5% P@1` · −43% chiều** |
| **Bộ 2B — Core + HOG (1780D) · Cosine** | `P@1=75.0% · P@5=66.0% · mAP@5=78.41%` | **`P@1=75.0% · P@5=66.0% · mAP@5=82.2%`** | **`+3.79% mAP@5`** |
| **Bộ 1 — Core (16D) · Euclidean** | `P@1=62.5% · P@5=59.5% · mAP@5=68.94%` | **`P@1=65.0% · P@5=60.5% · mAP@5=73.9%`** | **`+4.96% mAP@5`** |
| **Bộ 2A — Core + LBP (75D) · Cosine** | **`P@1=75.0% · P@5=72.5% · mAP@5=81.4%`** | `P@1=65.0% · P@5=66.5% · mAP@5=75.2%` | *(Người dùng có thể chuyển linh hoạt sang `Z-Score thuần` ngay trên UI)* |
