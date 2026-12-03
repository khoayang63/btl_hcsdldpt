# Changelog — Modal Phóng to Ảnh & Chọn Pixel Tính Trực Tiếp (HOG / GLCM / LBP)

- **Ngày/tháng/năm:** `03/12/2026`
- **Tên tính năng:** Bổ sung **Modal Phóng to Ảnh & Chọn Vùng Tính Trực Tiếp** (`Wiki Image Inspector`) khi nhấp vào bất kỳ ảnh minh họa nào trong Tab `2. Giải thích Công thức & Ví dụ` của Wiki, cho phép phóng to `1× / 2× / 4× / 8×` sắc nét từng ô pixel và nhấp chuột vào bất kỳ tọa độ $(x, y)$ nào để tính sống **LBP `3×3`**, **GLCM `5×5`** hoặc **HOG `64×64`** ngay trên ảnh lá thật.

---

## 1. Mục tiêu & Lý do thay đổi

- Khi trình bày hoặc bảo vệ, giảng viên thường muốn soi phóng to chi tiết gân lá/mép lá và chọn thử một điểm cụ thể trên lá để xem thuật toán tính ra con số thế nào.
- Đặt nút zoom lỉnh kỉnh ngay ngoài trang sẽ làm rối bố cục; giải pháp mở **Modal soi ảnh** ngay khi nhấp vào ảnh vừa giữ trang Wiki tối giản sạch đẹp, vừa cung cấp không gian đủ lớn (`1060px`) để zoom tới `8×` (`image-rendering: pixelated`), kéo di chuyển, đổi lớp ảnh và xem ma trận cập nhật theo thời gian thực (~1–5 ms).

---

## 2. Chi tiết thay đổi theo từng file

- [`src/wiki_formula_demo.py`](file:///c:/Users/OS/Desktop/hcsdlpt/src/wiki_formula_demo.py):
  - Tách các hàm tính cục bộ thuần (`_compute_hog_at`, `_compute_hog_cell_hists_8x8`, `_compute_glcm_patch_at`, `_compute_lbp_at`) dùng chung cho cả khởi tạo lẫn truy vấn điểm bất kỳ.
  - Bổ sung ảnh sạch cho Modal & đối chiếu 1-1: `grid_clean_b64` (lưới HOG `64×64`), `hog_vis_8x8_b64` (ảnh trực quan HOG đúng lưới `8×8` cell khớp 1-1 với ảnh trái), `cell_hists_8x8x9` (histogram 9 bin góc của cả 64 cell), `gray_quant_b64` (ảnh lá xám lượng tử 32 mức đã áp `mask` cho GLCM) và `gray_leaf_b64` (ảnh lá xám cho LBP).
  - Thêm `inspect_formula_point(engine, dataset_dir, leaf_id, mode, x, y)` xử lý 3 chế độ `lbp`, `glcm`, `hog` (trả kèm `cell_hist_9`) trong `1–5 ms`.
- [`app.py`](file:///c:/Users/OS/Desktop/hcsdlpt/app.py):
  - Thêm endpoint `GET /api/wiki/inspect-point?leaf_id=<id>&mode=<lbp|glcm|hog>&x=<int>&y=<int>`.
- [`static/js/wiki-image-inspector.js`](file:///c:/Users/OS/Desktop/hcsdlpt/static/js/wiki-image-inspector.js) *(mới, 456 dòng)*:
  - Quản lý Modal `#wikiImageInspectorModal`: mức zoom `1× / 2× / 4× / 8×`, cuộn chuột zoom, kéo di chuyển khi zoom (phân biệt click `< 5px` vs kéo `≥ 5px`), lớp phủ khung vùng (`3×3` LBP, `5×5` GLCM, `8×8` cell HOG) + tâm đỏ, chuyển đổi lớp ảnh (`Bản đồ LBP ↔ Ảnh lá xám`, `Ảnh xám 32 mức ↔ Ảnh lá màu`), hiển thị giải thích ý nghĩa 10 mã `riu2` và đồng bộ kết quả ngược ra các thẻ `2.4`, `2.5`, `2.6` trên trang chính.
  - Hỗ trợ chế độ phóng to chỉ-xem (`mode: "view"`) cho toàn bộ ảnh minh họa khác (`Otsu`, `HSV`, `Shape Overlay`, `GLCM Heatmap`, `HOG Visualization`).
- [`templates/partials/wiki_formula_guide.html`](file:///c:/Users/OS/Desktop/hcsdlpt/templates/partials/wiki_formula_guide.html), [`templates/index.html`](file:///c:/Users/OS/Desktop/hcsdlpt/templates/index.html), [`static/css/wiki-guide.css`](file:///c:/Users/OS/Desktop/hcsdlpt/static/css/wiki-guide.css), [`static/js/wiki-formula-guide.js`](file:///c:/Users/OS/Desktop/hcsdlpt/static/js/wiki-formula-guide.js):
  - Nhúng markup Modal `#wikiImageInspectorModal`, style 100% bằng token `tokens.css`, bổ sung ảnh `Ảnh xám 32 mức` cạnh `GLCM Heatmap` ở Mục `2.5` và gắn sự kiện click cho mọi thẻ ảnh `.wfg-img-card`.
- [`test/verify_cblir.py`](file:///c:/Users/OS/Desktop/hcsdlpt/test/verify_cblir.py):
  - Mở rộng Suite 9 kiểm thử `/api/wiki/inspect-point` trên cả 3 chế độ (`lbp`, `glcm`, `hog`) và kiểm tra chặn `mode` sai (`HTTP 400`).

---

## 3. Kết quả kiểm chứng

- **`node scripts/check-token-gates.mjs`:** **`16/16` file CLEAN** (0 vi phạm trên cả 4 cổng token; mọi tệp `< 1.000` dòng).
- **`.\venv\Scripts\python.exe test\verify_cblir.py`:** **ALL 9 VERIFICATION SUITES PASSED!** (Suite 9 xác nhận `14` công thức + `3` chế độ chọn pixel + chặn `mode` không hợp lệ).
- **Tốc độ phản hồi `/api/wiki/inspect-point`:** `lbp = 5.3 ms`, `glcm = 1.3 ms`, `hog = 1.1 ms`.
- **Kiểm tra trực tiếp trên trình duyệt Chrome (`1440×900`, `http://localhost:5000`):**
  - **2.6 LBP:** zoom `2× → 4×`, đổi lớp `Bản đồ LBP → Ảnh lá xám`, click `(114, 129)` → cập nhật sống `g_c = 215`, `00001100`, `Bin 2` và đồng bộ ngược ra `#wfgLbpCalcBox`.
  - **2.5 GLCM:** click `(139, 99)` → cập nhật sống ma trận `5×5`, top cặp `(i, j)`, `Contrast_5×5 = 0.75` và đồng bộ ra `#wfgGlcmPatchWrap`.
  - **2.4 HOG:** click `(27, 29)` → cập nhật sống `Cell (3, 3)`, `Gx = -12, Gy = 2`, `M = 12.17`, `θ = 170.5° → Bin 8`.
  - **Lightbox phóng to ảnh khác (`Shape Overlay`):** mở 1 cột, zoom `1× → 2×` mượt, `18/18` ảnh sạch (`0` lỗi JS/API/KaTeX).
