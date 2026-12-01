# Changelog — Trình Gỡ lỗi Pipeline Tương tác Từng Bước (Interactive Pipeline Debugger)

- **Ngày thực hiện:** 01/12/2026
- **Tính năng:** Thêm phân hệ thứ 6 trên Sidebar (**`Pipeline Debugger`**) cho phép thực thi, đo thời gian và gỡ lỗi **từng bước độc lập (Bước 1 → Bước 6)** trên backend thật, kèm chuỗi **7 ảnh trung gian OpenCV** cho thuật toán tách nền `Otsu + Morphology` và bản đồ xác suất `Sigmoid` cho `BiRefNet_lite`.

---

## 1. Mục tiêu & Lý do thay đổi
- Giúp minh họa trực quan và gỡ lỗi tường minh toàn bộ luồng xử lý của hệ thống CBLIR (phục vụ trực tiếp Yêu cầu 3, Yêu cầu 4b và Yêu cầu 5 — Demo): **chỉ khi người dùng nhấn chạy bước nào thì server mới thực thi đúng hàm xử lý của bước đó**, thay vì chạy gộp một lần như hộp đen.
- Hỗ trợ đổi tham số trực tiếp tại từng bước (`Otsu` ↔ `BiRefNet_lite` ở Bước 2, Bộ đặc trưng & Chế độ trọng số ở Bước 4, Độ đo & Top-K ở Bước 5) và tự động đánh dấu `Cần chạy lại` (`stale`) cho các bước phía sau để đảm bảo tính nhất quán khi debug.

---

## 2. Chi tiết thay đổi theo từng file

### `src/pipeline_debugger.py` *(mới)*
- Cài đặt `PipelineSessionManager` lưu trạng thái phiên debug trên RAM (LRU tối đa `16` phiên), chỉ thực thi đúng bước `step ∈ {1..6}` được gọi, kiểm tra ràng buộc thứ tự (`step k` yêu cầu đã chạy `step k-1`) và tự động xóa trạng thái các bước phía sau khi chạy lại bước trước.
- Cài đặt `_segment_otsu_with_debug(...)` ghi lại đầy đủ **7 ảnh trung gian OpenCV** (`Grayscale`, `Gaussian Blur 5×5`, `Otsu Inverse` kèm ngưỡng $t^*$, `Saturation Mask S>25`, `Combined AND`, `Morph Close 7×7`, `Morph Open 5×5`) và `_segment_birefnet_with_debug(...)` ghi lại **Sigmoid Probability Map + Binary Threshold**.
- Đo thời gian thực thi chính xác (`ms`) cho từng bước và từng nhóm đặc trưng ở Bước 3 (`Color`, `Shape`, `Texture`).

### `app.py`
- Khởi tạo `pipeline_mgr = PipelineSessionManager()` và mở 2 REST API:
  - `POST /api/pipeline/init`: Khởi tạo phiên debug từ ảnh tải lên, mẫu kiểm thử hoặc ảnh DB (không tự chạy bước xử lý nào).
  - `POST /api/pipeline/step`: Thực thi đúng 1 bước (`1..6`) theo `session_id` và tham số inline.

### `templates/partials/pipeline_debugger.html` *(mới)* & `templates/index.html`
- Thêm nút điều hướng **`Pipeline Debugger`** vào Sidebar (giữ nguyên toàn bộ 5 phân hệ hiện có) và nhúng partial bằng `{% include 'partials/pipeline_debugger.html' %}` (giữ `templates/index.html` ở mức `999` dòng `< 1,000`).
- Xây dựng giao diện gồm khu vực chọn ảnh đầu vào, thanh điều khiển (`▶ Chạy bước tiếp theo`, `⏩ Chạy hết 1→6`, `↺ Reset`), thanh sơ đồ 6 nút tiến trình tương tác và 6 thẻ bước debug chi tiết.

### `static/js/pipeline-view.js` *(mới)*, `static/js/api.js`, `static/js/main.js`, `static/js/search-view.js`
- Thêm `ns.api.pipelineInit(...)` và `ns.api.pipelineStep(...)` vào `api.js`; đăng ký view `pipeline` trong `main.js`; xuất `openCompareModal` từ `search-view.js` để Bước 6 mở trực tiếp Modal **Đối chiếu Side-by-Side 4 Tab**.
- Triển khai `pipeline-view.js` điều phối trạng thái 6 bước (`idle`, `ready`, `running`, `done`, `stale`), vẽ biểu đồ `Hue 180D` & `Uniform LBP 59D` tại Bước 3, thanh phân bổ trọng số khối tại Bước 4, hồ sơ thời gian (`Profiling`) và thẻ kết quả Top-K tại Bước 6.

### `static/css/views.css`
- Bổ sung hệ class `.pipe-*` tuân thủ 100% token trong `static/css/tokens.css` (giữ `views.css` = `901` dòng `< 1,000`).

### `test/verify_cblir.py`
- Bổ sung **Suite 8** kiểm thử tự động toàn bộ Pipeline Debugger: khởi tạo phiên, kiểm tra chặn chạy vượt bước (`HTTP 400`), Bước 1, Bước 2 chế độ `Otsu` (7 ảnh trung gian + ngưỡng $t^*$), chạy lại Bước 2 chế độ `BiRefNet_lite`, Bước 3 (`16D` + nhóm timing), Bước 4 (`PCA 225D`), Bước 5 (Top-5) và Bước 6 (`OOD + profiling`).

---

## 3. Kết quả kiểm chứng
- `node scripts/check-token-gates.mjs`: **12/12 files CLEAN** (0 vi phạm cả 4 gate token).
- Kiểm tra giới hạn kích thước tệp (`< 1,000` dòng): `index.html` (`999`), `views.css` (`901`), `pipeline-view.js` (`719`), `pipeline_debugger.py` (`677`), `app.py` (`502`).
- `.\venv\Scripts\python.exe test\verify_cblir.py`: **ALL 8 VERIFICATION SUITES PASSED** (`Suite 8: Otsu 7 substeps + BiRefNet + PCA 225D -> Top1=LEAF_TOMA_0014, tổng 286.89 ms`).
