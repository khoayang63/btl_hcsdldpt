# Changelog — Nâng cấp Modal Đối chiếu Side-by-Side (4 Tab Trung gian)

- **Ngày thực hiện:** 29/11/2026
- **Tính năng:** Đồng bộ đầy đủ 4 tầng trực quan trung gian (*Hình học & HOG, Segmentation, Color HSV/RGB, Texture GLCM/LBP*) vào modal **Đối chiếu Side-by-Side** giữa ảnh Query và ảnh ứng viên Top-K.

---

## 1. Mục tiêu & Lý do thay đổi
- Trước đây, modal **Đối chiếu Side-by-Side** chỉ hiển thị **Shape Overlay**, **HOG Gradient**, **Radar Profile** và bảng **Core 16D**, nên chưa thể so sánh trực quan mặt nạ tách nền (*Binary Mask / Contour / Cutout*), phổ màu (*Hue 180D / RGB 96D / Hue Heatmap*) hay kết cấu bề mặt (*GLCM Heatmap / LBP Map / Uniform LBP 59D*) như ở khu vực *Kết quả trung gian*.
- Tổ chức lại modal thành **4 tab gọn gàng** kèm biểu đồ chồng đường (*overlay line charts*) và tải biểu đồ theo tab (*lazy chart init*), giúp giải thích rõ lý do 2 lá giống hoặc khác nhau ở từng nhóm đặc trưng mà không làm rối giao diện.

---

## 2. Chi tiết thay đổi theo từng file

### `src/search_engine.py`
- Tách hàm dùng chung `build_leaf_visuals(feat_res)` sinh trọn bộ 9 ảnh trực quan (`normalized`, `mask`, `contour`, `masked_crop`, `shape_overlay`, `hue_heatmap`, `glcm_heatmap`, `lbp_map`, `hog_overlay`), `color_swatch_hex`, `radar`, `rgb_hist_channels`, `hue_hist_180d` và `lbp_59d`.
- Tái sử dụng `build_leaf_visuals(feat_res)` bên trong `LeafSearchEngine._build_intermediate(...)` để loại bỏ trùng lặp logic.

### `app.py`
- Cập nhật endpoint `POST /api/compare` gọi `build_leaf_visuals(feat_res)` và trả thêm các trường `visuals` (9 ảnh base64), `hue_hist_180d`, `rgb_hist_channels`, `lbp_59d`, `seg_method_used` (giữ nguyên `shape_overlay_base64`, `hog_overlay_base64` để tương thích ngược).
- Dọn bỏ import `base64` không còn sử dụng sau khi chuyển mã hóa vào `build_leaf_visuals`.

### `static/js/search-view.js`
- Thêm helper `renderCompareOverlayLine(...)` vẽ biểu đồ chồng 2 đường (`Query` theo token `--chart-1` vs `Ứng viên` theo token `--chart-2`).
- Nâng cấp `openCompareModal(leafId)` thành giao diện 4 tab (`#compareTabs`) với khởi tạo biểu đồ theo nhu cầu khi chuyển tab:
  1. **1. Tổng quan & Hình học:** Thanh tóm tắt khoảng cách theo từng khối (`Tương đồng %`, `Dist`, `Shape`, `GLCM`, `Color`, `LBP`, `HOG`), 4 ảnh *Shape Overlay + HOG Gradient*, *Radar Profile* và bảng *Core 16D `|Δ|`*.
  2. **2. Segmentation:** So sánh trực tiếp *Binary Mask*, *Leaf Cutout* và *Contour* (kèm diện tích `Area` và chu vi `Perimeter`).
  3. **3. Color (HSV & RGB):** So sánh *Hue Heatmap*, ô màu đại diện *Swatch + HSV Mean*, biểu đồ chồng *Hue Histogram (180D)* và *RGB Histogram (96D · R|G|B)*.
  4. **4. Texture (GLCM & LBP):** So sánh *GLCM Heatmap*, *LBP Texture Map*, biểu đồ chồng *Uniform LBP (59D)* và bảng đối chiếu *GLCM (6D)*.

---

## 3. Kết quả kiểm chứng
- `node scripts/check-token-gates.mjs`: **10/10 files CLEAN** (0 vi phạm cả 4 gate token; `static/js/search-view.js` = `971` dòng `< 1,000`).
- `.\venv\Scripts\python.exe test\verify_cblir.py`: **ALL 7 VERIFICATION SUITES PASSED**.
- Kiểm tra trực tiếp `POST /api/compare` với `LEAF_TOMA_0028`: `HTTP 200`, trả đủ `9` ảnh trong `visuals`, `hue_hist_180d` (`180` bins), `lbp_59d` (`59` bins), `rgb_hist_channels` (`32×3` bins), `seg_method_used = birefnet`.
