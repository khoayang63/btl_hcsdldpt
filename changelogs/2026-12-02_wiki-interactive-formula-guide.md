# Changelog — Trang Wiki Giải thích Công thức Sống kèm Ảnh & Phép Thế Số Thực Tế

- **Ngày/tháng/năm:** `02/12/2026`
- **Tên tính năng:** Nâng cấp Tab `2. Giải thích Công thức & Ví dụ` trong phân hệ **Wiki** thành trang tài liệu giải thích chi tiết toàn bộ **14 công thức cốt lõi** của pipeline CBLIR (Tiền xử lý & Otsu, 7 Đặc trưng, Chuẩn hóa Z-Score / Block L2 / PCA 225D, và 6 Độ đo khoảng cách), sinh ảnh minh họa, ma trận pixel, biểu đồ và phép thế số **trực tiếp từ ảnh lá thật trong SQLite**.

---

## 1. Mục tiêu & Lý do thay đổi

- Trước đây Tab `2. Đặc trưng & Độ đo` trong Wiki chỉ có các thẻ tóm tắt ngắn và modal chữ tĩnh với ví dụ giả lập rời rạc, chưa trực quan hóa cách đi từ ảnh pixel thật → công thức toán → con số đặc trưng / khoảng cách cuối cùng.
- Thiết kế mới biến Tab 2 thành một trang hướng dẫn đọc cuộn liền mạch có **Mục lục nhảy nhanh cố định (Sticky TOC + Scrollspy)** và **bộ chọn Lá mẫu A / Lá mẫu B thật từ CSDL** (kèm 2 nút nhanh *"So sánh cùng loài"* / *"So sánh khác loài"*), bảo đảm không hardcode số liệu giả và đồng bộ hoàn toàn với báo cáo lần 2 (`GLCM Homogeneity` dùng $1 + (i-j)^2$, `Uniform LBP` giải thích đúng `riu2` 10 mã `0..9` trên khung `59D`, `PCA 1839D → 225D`).

---

## 2. Chi tiết thay đổi theo từng file

- [`src/wiki_formula_demo.py`](file:///c:/Users/OS/Desktop/hcsdlpt/src/wiki_formula_demo.py) *(mới, 609 dòng)*:
  - Xây dựng `get_wiki_sample_catalog()` lấy động 16 ảnh lá đại diện (2 lá/loài × 8 loài) từ `LeafSearchEngine`.
  - Xây dựng `build_formula_walkthrough()` tính trực tiếp toàn bộ 4 phần cho cặp `(Lá A, Lá B)`:
    1. **Tiền xử lý & Otsu:** kích thước `256×256`, màu trung vị 4 viền, histogram mức xám 64 bin, ngưỡng tối ưu $t^*$ cùng $\omega_0, \omega_1, \mu_0, \mu_1, \sigma_B^2(t^*)$ và 3 ảnh (`gray`, `otsu`, `final_mask`).
    2. **7 Đặc trưng:** ảnh tách 3 kênh `H/S/V` + 6 pixel mẫu thật, đỉnh phổ Hue `180D` & RGB `96D`, ảnh `Shape Overlay` + thế số trực tiếp `AR, Circ, Sol, Ext, Ecc`, ảnh lưới `8×8` cell HOG + tính tay $G_x, G_y, M, \theta \to \text{Bin}$ tại đúng 1 pixel biên thật, ma trận `5×5` mức xám `0..31` + `GLCM Heatmap` + 6 chỉ số Haralick, ma trận `3×3` pixel thật → chuỗi 8-bit → đếm chuyển bit → mã `riu2` (`0..9`) + `LBP Map`.
    3. **Chuẩn hóa & PCA:** bảng thế số Z-Score với $\mu_{DB}, \sigma_{DB}$ thật, bảng kiểm chứng `Block L2-Norm` chứng minh tổng đóng góp 5 khối = `100%`, và tọa độ chiếu `PCA 225D` & `3D`.
    4. **6 Độ đo (Lá A vs Lá B):** thế số thật cho `Cosine`, `Euclidean (L2)`, `Manhattan (L1)`, `Chi-Square`, `Histogram Intersection` và `Bhattacharyya` kèm dữ liệu chồng phổ Hue `180D`.
- [`app.py`](file:///c:/Users/OS/Desktop/hcsdlpt/app.py):
  - Thêm endpoint `GET /api/wiki/formula-demo?leaf_a=<id>&leaf_b=<id>`.
- [`templates/partials/wiki_formula_guide.html`](file:///c:/Users/OS/Desktop/hcsdlpt/templates/partials/wiki_formula_guide.html) *(mới, 77 dòng)* & [`templates/index.html`](file:///c:/Users/OS/Desktop/hcsdlpt/templates/index.html):
  - Tách bố cục 2 cột (Sticky TOC 17 mục + vùng nội dung cuộn + thanh chọn Lá A/B) thành partial riêng (giảm `templates/index.html` từ `999` xuống `867` dòng), cập nhật tham chiếu `PCA 1839D → 225D`.
- [`static/css/wiki-guide.css`](file:///c:/Users/OS/Desktop/hcsdlpt/static/css/wiki-guide.css) *(mới, 386 dòng)*:
  - Tạo hệ thống style 100% bằng token từ `static/css/tokens.css` cho TOC cố định, hộp công thức KaTeX, hộp thế số sống, lưới ma trận pixel `3×3` / `5×5` và responsive trên màn hình nhỏ.
- [`static/js/wiki-formula-guide.js`](file:///c:/Users/OS/Desktop/hcsdlpt/static/js/wiki-formula-guide.js) *(mới, ~950 dòng)* & [`static/js/wiki-view.js`](file:///c:/Users/OS/Desktop/hcsdlpt/static/js/wiki-view.js):
  - Render toàn bộ 4 phần công thức sống, 12 ảnh base64, 4 biểu đồ Chart.js (Otsu Histogram, Hue 180D, LBP 10 bin `riu2`, chồng phổ Hue A vs B), KaTeX, nút chọn cùng loài / khác loài và `IntersectionObserver` scrollspy cho Mục lục.
- [`test/verify_cblir.py`](file:///c:/Users/OS/Desktop/hcsdlpt/test/verify_cblir.py):
  - Bổ sung **Suite 9** kiểm thử end-to-end endpoint `/api/wiki/formula-demo` cho cả cặp khác loài và cùng loài.

---

## 3. Kết quả kiểm chứng

- **`node scripts/check-token-gates.mjs`:** **`15/15` file CLEAN** (0 vi phạm trên cả 4 cổng token).
- **`.\venv\Scripts\python.exe test\verify_cblir.py`:** **ALL 9 VERIFICATION SUITES PASSED!** (Suite 9 xác nhận `14` công thức tính sống từ `LEAF_POTA_0001` vs `LEAF_TOMA_0001`, tổng 10 bin active LBP = `1.0`, tổng đóng góp bình phương 5 khối Block L2 = `1.0`, `PCA 225D`, đủ 6 độ đo và cặp cùng loài).
- **Kiểm tra trực tiếp trên trình duyệt Chrome (`1440×900`, `http://localhost:5000`):**
  - `32/32` ảnh (gồm `12/12` ảnh minh họa base64) hiển thị sắc nét (`0` ảnh lỗi).
  - `64` công thức KaTeX render sạch (`0` lỗi JS, `0` cảnh báo Unicode, `0` thanh cuộn dọc thừa trên dòng thế số).
  - Cả 4 biểu đồ Chart.js, lưới `3×3` LBP, lưới `5×5` GLCM, nút *"So sánh cùng loài"* (`POTA vs TOMA` Cosine `20.57%` → `POTA vs POTA` `31.47%`, Bhattacharyya `9.65%` → `34.47%`) và Sticky TOC scrollspy hoạt động chính xác.
