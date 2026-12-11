# 10/12/2026 — Trực quan hóa Không gian PCA 3D tương tác (Chuyển đổi 2D / 3D)

## 1. Thông tin chung
- **Ngày thực hiện:** `10/12/2026`
- **Tên tính năng:** Dropdown chuyển đổi chế độ **PCA 2D (`PC1 · PC2`)** / **PCA 3D (`PC1 · PC2 · PC3`)** kèm trình vẽ 3D tương tác không phụ thuộc thư viện ngoài trên tab *Benchmark & PCA Space*.

## 2. Mục tiêu & Lý do thay đổi
- CSDL SQLite và `feature_cache.npz` đã tính và lưu sẵn đủ 3 thành phần chính `pca_x, pca_y, pca_z` (giữ `61.19%` phương sai thay vì `48.97%` ở 2D), nhưng giao diện trước đó mới chỉ vẽ mặt phẳng 2D (`PC1` vs `PC2`).
- Bổ sung chế độ PCA 3D tương tác (xoay tự do 360°, zoom, tooltip, bật/tắt từng loài, hiển thị điểm Query 3D) giúp quan sát sự phân tách cụm giữa 8 loài rõ ràng hơn mà không cần tải thư viện nặng bên ngoài.

## 3. Chi tiết thay đổi theo từng file
- **`templates/index.html`**:
  - Thêm dropdown `<select id="pcaDimMode">` chọn `PCA 2D (PC1 · PC2)` / `PCA 3D (PC1 · PC2 · PC3)` trong header card Không gian PCA.
  - Thêm khung `#pca3dWrap` chứa `<canvas id="pca3dCanvas">`, tooltip `#pca3dTooltip`, gợi ý thao tác và vùng chú giải tương tác `#pca3dLegend`.
- **`static/css/app.css`**:
  - Thêm style cho `.eval-pca-select`, `.pca-3d-wrap`, `.pca-3d-stage`, `.pca-3d-tooltip`, `.pca-3d-legend` sử dụng hoàn toàn token từ `static/css/tokens.css`.
- **`static/js/evaluation-view.js`**:
  - Cài đặt trình chiếu phối cảnh 3D trên HTML5 Canvas (`project3D`, `drawPca3D`) hỗ trợ kéo chuột/chạm để xoay quỹ đạo, cuộn để zoom, nhấp đúp để đặt lại góc nhìn, sắp xếp chiều sâu (*painter's algorithm*), tooltip khi rê chuột lên từng điểm lá, nút chú giải bật/tắt từng loài, và đánh dấu điểm ảnh truy vấn `lastQueryPoint` trong không gian 3D.
  - Tự động cập nhật tiêu đề card theo phần trăm phương sai tích lũy (`48.97%` ở 2D và `61.19%` ở 3D).

## 4. Kết quả kiểm chứng
- **Kiểm tra cú pháp JS:** `node --check static/js/evaluation-view.js` — không có lỗi cú pháp.
- **Kiểm tra Design Token Gates:** `node scripts/check-token-gates.mjs` — **All gates clean** (Gate 1–4 `CLEAN`).
