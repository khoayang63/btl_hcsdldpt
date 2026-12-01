# Tài liệu Chi tiết Hệ thống CBLIR — CSDL & Tìm kiếm Ảnh Lá Cây Dựa Trên Nội Dung

> **Học phần:** Cơ sở dữ liệu Đa phương tiện (MMDBMS) — Nhóm 1, Lớp 02  
> **Đồng bộ 100% với Báo cáo:** `report/Báo_cáo_CSDL_ĐPT_yêu_cầu_1_và_2_lop2_nhom1.docx`  
> **Chuẩn giao diện:** Paperclip Design System (`DESIGN.md`, Single Token Layer OKLCH Light/Dark, `InterVariable` + `Paper Mono`, 0 lỗi Token Gates)

---

## 1. Tổng quan & Mức độ đáp ứng 5 Yêu cầu đề bài

| Yêu cầu đề bài | Thành phần triển khai trong hệ thống | Tệp nguồn chính |
| :--- | :--- | :--- |
| **1. Bộ dữ liệu ≥ 1.000 ảnh chuẩn hóa** | `1.200` ảnh thuộc `8` loài (`150` ảnh/loài, `IR = 1.00`), kích thước cố định `256 × 256 px`, chụp thẳng góc `90°`, đơn đối tượng, mã định danh chuẩn `LEAF_[MÃ_LOÀI]_[STT].jpg`, đủ `14+` trường metadata & `1.200` mask nhị phân. | `dataset/processed/`, `dataset/masks/`, `dataset/metadata/Metadata_CSDL_AnhLaCay.json` |
| **2. Bộ đặc trưng nhận diện (giống & khác)** | Chỉ giữ đúng **3 nhóm đặc trưng trong Báo cáo (Bảng 5 & Mục 3.4)**: Màu sắc (`HSV Moments 6D`, `Hue Hist 180D`, `RGB Hist 96D`), Kết cấu (`GLCM 6D`, `Uniform LBP 59D`), Hình dạng (`Hình thái 4D`, `HOG 1764D`). Loại bỏ hoàn toàn Deep CNN, Hu Moments, Gabor, EHD, DAISY, K-Means. | `src/feature_extractor.py` |
| **3. Trích rút & Hệ CSDL quản trị đặc trưng** | CSDL SQLite `db/leaf_database.db` 3 bảng (`species`, `leaves`, `leaf_features`) lưu **cả 5 loại vector** (dạng BLOB đọc nhanh + JSON/cột số xem & truy vấn SQL trực tiếp), kèm giao diện **Quản trị CSDL** (duyệt, lọc, sắp xếp, xem vector, thêm ảnh mới tự đồng bộ, xóa bản ghi). | `src/database.py`, `extract_features.py`, `static/js/database-view.js` |
| **4. Hệ thống tìm kiếm Top-5 + 4a, 4b, 4c** | Truy vấn Top-5 giảm dần theo **6 bộ đặc trưng** × **6 độ đo** (Euclidean, Manhattan, Cosine, Chi-Square, Histogram Intersection, Bhattacharyya); hỗ trợ ảnh thuộc **loài đã có và chưa có trong CSDL** (phát hiện OOD theo ngưỡng thực nghiệm P95); minh họa đầy đủ kết quả trung gian (4b), sơ đồ khối (4a), benchmark Precision@K & PCA 2D (4c). | `src/search_engine.py`, `app.py`, `static/js/search-view.js`, `static/js/evaluation-view.js` |
| **5. Demo hệ thống** | Ứng dụng web Flask thiết kế lại theo **Paperclip Design Kit**: App Shell 240px sidebar, Light/Dark mode, không hardcode màu/font, phản hồi lỗi tại chỗ, Modal so sánh Side-by-Side. | `templates/index.html`, `static/css/tokens.css`, `static/css/app.css` |

---

## 2. Kiến trúc hệ thống & Sơ đồ khối (Yêu cầu 4a)

```mermaid
flowchart LR
    A["Khối 1: Tiền xử lý & Chuẩn hóa\n(Input: Ảnh lá JPG/PNG)\n(Output: Ảnh RGB 256×256)"]
    B["Khối 2: Phân đoạn phiến lá\n(BiRefNet_lite mặc định /\nOtsu + Morphology dự phòng)\n(Output: Binary Mask + Contour)"]
    C["Khối 3: Trích rút Đặc trưng\n(Color 6D/180D/96D,\nShape 4D/HOG 1764D,\nTexture GLCM 6D/LBP 59D)"]
    D["Khối 4: CSDL SQLite & Chỉ mục\n(species, leaves, leaf_features,\nZ-Score, PCA 2D/3D/95%,\nNgưỡng OOD P95)"]
    E["Khối 5: Truy vấn Top-5 & OOD\n(Euclidean/Manhattan/Cosine/\nChi-Square/Intersection)\n(Output: Top-5 + Trung gian)"]

    A --> B --> C --> D
    C --> E
    D --> E
```

### Bảng chức năng và Dữ liệu Vào/Ra từng khối

| Khối / Module | Tệp triển khai | Dữ liệu đầu vào (Input) | Chức năng xử lý chính | Dữ liệu đầu ra (Output) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Tiền xử lý & Chuẩn hóa** | `normalize_leaf_image()` trong `src/feature_extractor.py` | Ảnh lá cây thô định dạng JPG/PNG bất kỳ kích thước | Co theo cạnh lớn nhất về `256 px` giữ nguyên tỷ lệ khung hình, đệm nền màu trung vị 4 cạnh thành khung `256 × 256`. | Ma trận ảnh BGR `256 × 256 × 3` |
| **2. Phân đoạn phiến lá** | `segment_leaf()` trong `src/feature_extractor.py` | Ảnh `256 × 256` + tùy chọn `seg_method` (`birefnet` / `otsu`) | Mặc định chạy mô hình `BiRefNet_lite` tách trọn phiến lá & mép răng cưa (tự fallback về `Otsu + Saturation + Morphology` nếu lỗi); người dùng có thể chủ động chuyển sang `Otsu` để chạy tức thì `<10ms`. | Mặt nạ nhị phân `mask (0/255)` + đường bao lớn nhất `contour` |
| **3. Trích rút Đặc trưng** | `extract_leaf_features()` trong `src/feature_extractor.py` | Ảnh `256 × 256`, `mask`, `contour` | Tính toàn bộ các đặc trưng theo Bảng 5 Báo cáo và đóng gói **Bộ 1 (16D)**, **Bộ 2A (75D)**, **Bộ 2B (1780D)** cùng `Hue Hist 180D`, `RGB Hist 96D`. | Dict đặc trưng + vector số `float32` + bản đồ `lbp_map` |
| **4. CSDL SQLite & Chỉ mục** | `src/database.py`, `extract_features.py` | Metadata JSON + vector đặc trưng 1.200 ảnh | Lưu trữ bền vững 3 bảng quan hệ trong `db/leaf_database.db`; tính tham số `Z-Score (μ, σ)`, chiếu `PCA 2D/3D` & `PCA 95% phương sai`, ước lượng ngưỡng `P95` OOD vào `db/feature_cache.npz`. | `db/leaf_database.db`, `db/feature_cache.npz`, `db/evaluation_results.json` |
| **5. Truy vấn Top-5 & Trực quan hóa** | `src/search_engine.py`, `app.py` | Ảnh truy vấn mới + cấu hình `(feature_set, metric, seg_method, weights)` | Chuẩn hóa Z-Score vector truy vấn, tính khoảng cách với toàn bộ CSDL, đánh giá OOD so với ngưỡng P95, xếp hạng Top-5 giảm dần và sinh ảnh/bảng trung gian. | JSON Top-5 + OOD Assessment + 9 ảnh trung gian + bảng 16D & khoảng cách |

---

## 3. Chi tiết các Bộ đặc trưng theo Báo cáo (Yêu cầu 2)

Hệ thống chỉ sử dụng đúng các đặc trưng có trong `report/Báo_cáo_CSDL_ĐPT_yêu_cầu_1_và_2_lop2_nhom1.docx`:

### 3.1. Các đặc trưng thành phần (Bảng 5 Báo cáo)

| Nhóm | Đặc trưng | Số chiều | Chi tiết tính toán | Giá trị thông tin (Giống vs Khác) |
| :--- | :--- | :---: | :--- | :--- |
| **Màu sắc (3.1)** | **HSV Color Moments** | `6D` | Mean & Std của 3 kênh `H, S, V` trên vùng `mask > 0` (kèm Skewness `9D` tham khảo). | Tách màu khỏi độ sáng; nhận diện nhóm tông xanh diệp lục & đốm sắc tố. |
| **Màu sắc (3.1)** | **Hue Histogram** | `180D` | Phân bố sắc tố kênh Hue (0–180 thang OpenCV), chuẩn hóa L1 (`Σ = 1`). | Kháng sáng mạnh hơn RGB, so sánh hiệu quả bằng `Chi-Square` / `Intersection`. |
| **Màu sắc (3.1)** | **RGB Histogram** | `96D` | `32 bins × 3 kênh (R, G, B)`, chuẩn hóa L1 (`Σ = 1`). | Phương pháp cơ sở (Baseline) đối chứng nhược điểm nhạy sáng của RGB. |
| **Hình dạng (3.3)** | **Chỉ số hình thái học** | `4D` | `Aspect Ratio`, `Circularity (4πA/P²)`, `Solidity (Area/Hull)`, `Extent (Area/BBox)` (+ `Eccentricity` tham khảo). | **Phân biệt loài mạnh nhất ở nhóm cơ bản:** tách lá mũi mác (Đào), lá xẻ thùy sâu (Nho, Cà chua), lá bầu dục (Táo, Ớt). |
| **Hình dạng (3.3)** | **HOG Descriptor** | `1764D` | Ảnh lá áp mask resize `64 × 64`, cell `8 × 8`, block `2 × 2`, `9` hướng, chuẩn `L2-Hys`. | Mô tả cực sắc nét hướng đường viền mép lá (mép trơn vs răng cưa thô/mịn). |
| **Kết cấu (3.2)** | **GLCM Texture** | `6D` | `Contrast`, `Dissimilarity`, `Homogeneity`, `ASM`, `Energy`, `Correlation` (32 mức xám, `d ∈ {1,3}`, 4 góc). | Định lượng độ nổi gân lá và độ đồng nhất bề mặt phiến lá. |
| **Kết cấu (3.2)** | **Uniform LBP Histogram** | `59D` | `P = 8, R = 1, method = 'uniform'`, chuẩn hóa L1. | Nắm bắt vi kết cấu biểu bì (tách lá trơn bóng Anh đào/Ớt với lá nhám lông Khoai tây/Dâu tây). |

### 3.2. Các Bộ vector tổng hợp hỗ trợ truy vấn (Mục 3.4)

1. **Bộ 1 — Core Handcrafted (`16D`):** `[Color 6D, Shape 4D, Texture GLCM 6D]` — gọn nhẹ, giải thích trực quan từng chiều, hỗ trợ điều chỉnh trọng số 3 nhóm (`Shape / Texture / Color`).
2. **Bộ 2A — Extended LBP (`75D`):** `[Core 16D, Uniform LBP 59D]` (chuẩn hóa Z-Score).
3. **Bộ 2B — Extended HOG (`1780D`):** `[Core 16D, HOG 1764D]` (chuẩn hóa Z-Score).
4. **Bộ 2C — Full Extended + PCA (`417D` giữ ≥ 95% phương sai):** Nén `[Core 16D, LBP 59D, HOG 1764D]` (`1839D`) còn `417` thành phần chính bằng PCA.
5. **Hue Histogram (`180D`) & RGB Histogram (`96D`):** Phục vụ đối sánh trực tiếp các độ đo histogram (`Chi-Square`, `Histogram Intersection`, `Bhattacharyya`).

---

## 4. Thiết kế Cơ sở dữ liệu SQLite (Yêu cầu 3)

Tệp CSDL: `db/leaf_database.db` (tái tạo toàn bộ bằng lệnh `venv\Scripts\python.exe extract_features.py`).

### Lược đồ 3 bảng quan hệ

1. **`species`** (8 loài chuẩn theo Bảng 1 & Bảng 4 Báo cáo):
   - `code TEXT PRIMARY KEY` (`APPL`, `CHER`, `GRAP`, `PEAC`, `PEPP`, `POTA`, `STRA`, `TOMA`)
   - `name_vi`, `name_en`, `scientific_name`, `family`, `leaf_shape`, `margin_type`, `venation_type`
2. **`leaves`** (1.200 đối tượng ảnh lá — Bảng 2 Báo cáo):
   - `leaf_id TEXT PRIMARY KEY` (vd: `LEAF_APPL_0001` → `LEAF_TOMA_0150`)
   - `new_name`, `original_name`, `species_code (FK)`, `source`, `width_px (256)`, `height_px (256)`, `file_format ('JPEG')`, `image_path`, `mask_path`, `created_at`
3. **`leaf_features`** (1.200 bản ghi đặc trưng, `ON DELETE CASCADE`):
   - **Dạng đọc trực tiếp (JSON `TEXT`):** `core_16d_json`, `lbp_59d_json`, `hue_hist_180d_json`, `rgb_hist_96d_json`, `hog_stats_json`
   - **Dạng nhị phân đọc nhanh (`BLOB float32`):** `core_16d_blob`, `lbp_59d_blob`, `hog_1764d_blob`, `hue_hist_180d_blob`, `rgb_hist_96d_blob`
   - **Tọa độ chiếu giảm chiều:** `pca_x`, `pca_y`, `pca_z`
   - **16 cột thuộc tính Bộ 1 + `eccentricity` tách riêng (`REAL`):** cho phép `SELECT / WHERE / ORDER BY` trực tiếp bằng SQL.

---

## 5. Xử lý trường hợp Lá thuộc Loài KHÔNG CÓ trong CSDL (Yêu cầu 4)

Để đáp ứng yêu cầu truy vấn cả ảnh thuộc loài đã có và loài chưa có trong dữ liệu:
- Khi xây dựng chỉ mục (`rebuild_cache_from_db()`), hệ thống tính **phân phối khoảng cách láng giềng gần nhất nội bộ (leave-one-out)** trên toàn bộ `1.200` ảnh để trích ra **ngưỡng phân vị thứ 95 (`P95`)** và trung vị (`Median`) cho từng tổ hợp `(bộ đặc trưng, độ đo)` — không hardcode hằng số thủ công.
- Khi có ảnh truy vấn mới, `_assess_ood()` đánh giá đồng thời 2 tiêu chí:
  1. Tỷ số khoảng cách `ratio = nearest_distance / P95`
  2. Độ đồng thuận loài trong Top-5 (`consensus = max_species_count / 5`)
- Hệ thống gắn cờ trực quan 3 trạng thái:
  - **Khớp tin cậy (`known` — xanh lá):** nằm trong vùng phân phối chuẩn của CSDL.
  - **Cần kiểm tra (`uncertain` — hổ phách):** tiệm cận ngưỡng P95 hoặc Top-5 phân tán.
  - **Cảnh báo loài ngoài CSDL (`out_of_distribution` — đỏ):** vượt ngưỡng P95 (`ratio > 1.25`) — vẫn trả về **Top-5 ảnh có hình thái gần nhất** kèm giải thích chi tiết.

---

## 6. Kết quả Đánh giá Thực nghiệm (Yêu cầu 4c)

Kết quả đo thực tế trên **40 ảnh kiểm thử độc lập** (`data/test_queries/`, 8 loài × 5 ảnh, phân đoạn bằng `BiRefNet_lite`, đối chiếu với `1.200` ảnh SQLite — lưu tại `db/evaluation_results.json`):

| Bộ đặc trưng | Độ đo | Precision@1 | Precision@3 | Precision@5 | mAP@5 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Bộ 2C — Full + PCA (95% var, 225D) `[Block L2]`** | **Cosine** | **80.00%** | **75.83%** | **71.00%** | **82.80%** |
| **Bộ 2B — Core + HOG (1780D) `[Block L2]`** | **Cosine / L2** | **75.00%** | **70.00%** | **66.00%** | **82.20%** |
| **Bộ 2A — Core + LBP (75D) `[Z-Score thuần]`** | **Cosine** | **75.00%** | **73.33%** | **72.50%** | **81.40%** |
| Bộ 2B — Core + HOG (1780D) `[Z-Score thuần]` | Cosine | 75.00% | 70.00% | 66.00% | 78.41% |
| Bộ 2A — Core + LBP (75D) `[Block L2]` | Cosine / L2 | 65.00% | 68.33% | 66.50% | 75.20% |
| Bộ 1 — Core (16D) `[Block L2]` | Cosine / L2 | 65.00% | 65.00% | 60.50% | 73.90% |
| Bộ 1 — Core (16D) `[Block L2]` | Manhattan | 62.50% | 62.50% | 59.50% | 72.20% |
| Hue Histogram (180D) | Chi-Square | 60.00% | 49.17% | 44.50% | 66.73% |
| Hue Histogram (180D) | Histogram Intersection | 52.50% | 42.50% | 43.00% | 63.09% |
| RGB Histogram (96D — Baseline) | Chi-Square | 42.50% | 32.50% | 34.50% | 49.45% |

**Nhận xét khoa học khớp chặt với lý thuyết Báo cáo:**
- **RGB Histogram (96D)** có hiệu năng thấp nhất (`mAP@5 = 49.45%`) do nhạy sáng và không mang thông tin hình dạng/gân lá.
- **Hiệu quả rõ rệt của cân bằng trọng số theo khối (`Block L2-Norm`):**
  - **Bộ 2C (Full + PCA 95%)** đạt đỉnh **`mAP@5 = 82.80%`**, **`P@1 = 80.00%`** và giảm số chiều nén từ `394D` xuống chỉ còn **`225D`** (giảm ~88% so với `1839D`).
  - **Bộ 2B (Core + HOG 1780D)** tăng từ `78.41%` lên **`82.20% mAP@5`** (+3.79%) nhờ không để `1764D HOG` lấn át hoàn toàn `Core 16D`.
  - **Bộ 1 (Core 16D · Euclidean)** tăng từ `68.94%` lên **`73.90% mAP@5`** (+4.96%).

---

## 7. Cấu trúc Mã nguồn & Thiết kế Giao diện (Paperclip Design Kit)

```text
hcsdlpt/
├── DESIGN.md                        # Nguyên tắc thiết kế UI (Paperclip Design System)
├── SYSTEM_GUIDE.md                  # Tài liệu chi tiết hệ thống (file này)
├── app.py                           # Flask Web Server & REST API
├── extract_features.py              # Script nạp 1.200 ảnh -> SQLite + PCA + Benchmark
├── scripts/
│   └── check-token-gates.mjs        # 4 cổng kiểm soát tự động chống hardcode UI
├── src/
│   ├── feature_extractor.py         # Phân đoạn BiRefNet/Otsu + Trích rút đúng đặc trưng Báo cáo
│   ├── database.py                  # Quản trị SQLite 3 bảng + CRUD + Xem vector
│   └── search_engine.py             # Truy vấn Top-K + 6 độ đo + OOD + Trực quan hóa trung gian
├── templates/
│   └── index.html                   # App Shell 4 màn hình + 3 Modal (HTML ngữ nghĩa sạch)
├── static/
│   ├── fonts/                       # InterVariable.woff2 + PaperMono-Variable.woff2
│   ├── css/
│   │   ├── motion-tokens.css        # Easing & duration tokens
│   │   ├── tokens.css               # Single Token Source (OKLCH Light/Dark + Status + Radius)
│   │   ├── app.css                  # App Shell & Shared Primitives (thuần token)
│   │   └── views.css                # Views, Data Tables, Modals & Responsive (thuần token)
│   └── js/
│       ├── api.js                   # Client REST API + đọc CSS token cho Chart.js
│       ├── search-view.js           # Truy vấn Top-5, OOD banner, 6 tab trung gian, Modal so sánh
│       ├── database-view.js         # Quản trị SQLite (lọc, sắp xếp, xem vector, thêm/xóa lá)
│       ├── evaluation-view.js       # Bảng Precision@K, PCA 2D Scatter & Scree plot
│       └── main.js                  # Điều hướng App Shell & chuyển đổi Light/Dark (Alt+T)
└── test/
    └── verify_cblir.py              # Bộ kiểm thử tích hợp 7 kịch bản end-to-end
```

---

## 8. Hướng dẫn Chạy, Kiểm thử & Kịch bản Demo (Yêu cầu 5)

### Các lệnh vận hành
```powershell
# 1. Nạp lại CSDL SQLite 1.200 ảnh + tính PCA + chạy benchmark 40 ảnh query
.\venv\Scripts\python.exe extract_features.py

# 2. Kiểm tra 4 cổng chống hardcode UI theo Paperclip Design Kit
node scripts/check-token-gates.mjs

# 3. Chạy bộ kiểm thử tự động toàn hệ thống (DB, Search, OOD, Compare, CRUD, Eval)
.\venv\Scripts\python.exe test/verify_cblir.py

# 4. Khởi chạy Web Demo tại http://localhost:5000
.\venv\Scripts\python.exe app.py
```

### Kịch bản Demo 5 phút trước giảng viên
1. **Tab `Kiến trúc hệ thống`:** Trình bày nhanh sơ đồ 5 khối (Vào/Ra) và bảng 7 đặc trưng theo Bảng 5 Báo cáo (đáp ứng Yêu cầu 2 & 4a).
2. **Tab `Quản trị CSDL`:** Cho thấy đủ `1.200` ảnh (`256×256`, `IR=1.00`), lọc theo loài, nhấn **Xem Vector** trên `LEAF_APPL_0001` để chứng minh toàn bộ Metadata 14 trường + vector `16D/59D/180D/96D` lưu trực tiếp trong SQLite; thử nhấn **+ Thêm ảnh lá vào CSDL** rồi xóa để chứng minh đồng bộ chỉ mục thời gian thực (đáp ứng Yêu cầu 3).
3. **Tab `Truy vấn & Phân tích` (Loài đã có):** Chọn 1 ảnh mẫu (vd: Grape hoặc Apple), chọn `Bộ 2B — Core + HOG (1780D)` + `Cosine` + tách nền `BiRefNet_lite`, nhấn **Tìm Top-5 tương đồng** → trình chiếu Top-5, duyệt qua 6 tab trung gian (Phân đoạn, Hình dạng & HOG, Màu HSV/RGB, GLCM & LBP, Vector 16D & Z-Score, Bảng khoảng cách) và mở **Modal So sánh Side-by-Side** (đáp ứng Yêu cầu 4 & 4b).
4. **Tab `Truy vấn & Phân tích` (Loài KHÔNG CÓ trong CSDL):** Tải lên một ảnh lá cây ngoài 8 loài (vd: lá xoài / lá phong / lá bàng) → chỉ rõ thanh cảnh báo **OOD (vượt ngưỡng P95)** trong khi vẫn trả về 5 lá gần nhất về hình thái.
5. **Tab `Đánh giá & PCA`:** Cho xem bảng đối sánh `Precision@1/3/5`, `mAP@5` giữa 11 cấu hình (chứng minh RGB Baseline thấp nhất, Bộ 2B HOG & Bộ 2C PCA cao nhất) cùng biểu đồ **PCA 2D** hiển thị rõ vị trí ảnh vừa truy vấn (đáp ứng Yêu cầu 4c).
