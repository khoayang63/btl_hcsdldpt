# Đối chiếu Đồng bộ giữa Báo cáo lần 1 và Hệ thống Triển khai (Báo cáo lần 2)

- **Tài liệu đối chiếu:** `report/Báo_cáo_CSDL_ĐPT_yêu_cầu_1_và_2_lop2_nhom1.docx` (Báo cáo lần 1) vs mã nguồn & CSDL thực tế (`src/`, `extract_features.py`, `app.py`, `db/leaf_database.db`).
- **Mục đích:** Ghi nhận minh bạch mọi điểm **đồng nhất**, các phần **nâng cấp/bổ sung thêm ở hệ thống** so với Báo cáo 1, và các chi tiết **chưa đồng nhất / lỗi nhỏ tồn đọng trong Báo cáo 1** để nhóm chủ động giải trình khi nộp và bảo vệ.

---

## 1. Các hạng mục ĐỒNG NHẤT 100% giữa Báo cáo 1 và Hệ thống

| Hạng mục | Thiết kế trong Báo cáo 1 | Triển khai thực tế trong Hệ thống | Trạng thái |
| :--- | :--- | :--- | :---: |
| **Quy mô CSDL** | 1.200 ảnh, 8 loài (`APPL, CHER, GRAP, PEAC, PEPP, POTA, STRA, TOMA`), 150 ảnh/loài, `IR = 1.0` | `db/leaf_database.db`: đúng 1.200 bản ghi, 8 loài × 150 ảnh, `IR = 1.0` | Khớp 100% |
| **Chuẩn ảnh** | `256 × 256 px`, JPEG RGB 24-bit, bảo toàn tỷ lệ bằng đệm nền (padding) | `normalize_leaf_image()` chuẩn hóa `256 × 256`, đệm màu nền trung vị dọc 4 cạnh | Khớp 100% |
| **Quy ước định danh** | `LEAF_[MÃ_LOÀI]_[STT_4_CHỮ_SỐ].jpg`, khóa chính `Leaf_ID` | `LEAF_APPL_0001` → `LEAF_TOMA_0150`, tự tăng khi thêm ảnh mới | Khớp 100% |
| **Cây thư mục & Metadata** | `dataset/processed/01_Apple..08_Tomato/`, `masks/`, `metadata/Metadata_CSDL_AnhLaCay.xlsx` (15 trường Bảng 2) | Đầy đủ đúng cấu trúc thư mục & 15 trường Bảng 2 (`Source = universe.roboflow.com/leaf-w2m9j/leaf-rhr7e`) | Khớp 100% |
| **7 nhóm đặc trưng Bảng 5** | `HSV Moments (6D)`, `Hue Hist (180D)`, `RGB Hist (96D)`, `GLCM (6D)`, `Uniform LBP (59D)`, `Hình thái (4D)`, `HOG (1764D)` | Triển khai đủ cả 7 đặc trưng trong `src/feature_extractor.py`, không bỏ sót đặc trưng nào | Khớp 100% |
| **Các bộ vector tổng hợp** | Bộ 1 (`Core 16D`), Bộ 2A (`Core+LBP 75D`), Bộ 2B (`Core+HOG 1780D`), Z-Score + L2 + PCA (2D/3D & 95% var) | Triển khai đủ trong `src/search_engine.py` và `extract_features.py` | Khớp 100% |
| **Độ đo khoảng cách** | `Euclidean`, `Manhattan`, `Cosine`, `Chi-Square`, `Histogram Intersection`, `Bhattacharyya` | Đủ cả 6 độ đo trong `_compute_vector_distances` và `_compute_histogram_distances` | Khớp 100% |

---

## 2. Các phần NÂNG CẤP / BỔ SUNG của Hệ thống (mở rộng so với Báo cáo 1)

Đây là các thành phần **vượt trội hơn kế hoạch ban đầu ở Báo cáo 1** nhằm giải quyết các bài toán thực tế của Yêu cầu 3, 4 và 5 (đã được giải thích rõ lý do trong Báo cáo lần 2):

1. **Nâng cấp thuật toán tách nền sang `BiRefNet_lite` (mặc định) song song với `Otsu + Morphology`:**
   - *Báo cáo 1 (Mục III):* Đề xuất tách nền bằng ngưỡng Otsu kết hợp phép hình thái học.
   - *Hệ thống thực tế:* Vẫn cài đặt đầy đủ `Otsu + Saturation + Morphology` (cho phép chọn trên Web UI và làm phương án dự phòng), nhưng **nâng cấp mặc định sang mô hình phân đoạn nền sâu `BiRefNet_lite`** để sinh toàn bộ 1.200 mặt nạ `dataset/masks/`. Lý do: Otsu dễ cắt khuyết các vùng lá sáng màu hoặc dính bóng đổ nền xám (gây sai lệch nghiêm trọng `Circularity` và `Solidity`), trong khi `BiRefNet_lite` tách chính xác từng răng cưa mép lá.
2. **Bổ sung Cân bằng trọng số theo khối (`Block L2-Norm Weight Balancing`):**
   - *Báo cáo 1 (Mục 3.4.3):* Chỉ đề xuất chuẩn hóa Z-Score rồi L2-Norm trên toàn vector ghép.
   - *Hệ thống thực tế:* Khi ghép `HOG (1764D)` với `Shape (4D)` theo Z-Score thuần, riêng HOG chiếm `95.9%–99.1%` số chiều và lấn át hoàn toàn hình thái/màu sắc/GLCM. Hệ thống bổ sung chuẩn hóa L2 riêng từng khối rồi nhân $\sqrt{w_k}$, đồng thời vẫn giữ chế độ `Z-Score thuần` để đối chứng thực nghiệm (`mAP@5` tăng từ `77.95% → 82.76%` ở Bộ 2C và `78.41% → 82.22%` ở Bộ 2B).
3. **Bổ sung Bộ 2C (`Full Extended + PCA 95%` — `225D`):**
   - *Báo cáo 1 (Mục 3.4.2–3.4.3):* Nêu riêng Bộ 2A (`Core+LBP`), Bộ 2B (`Core+HOG`) và phương pháp giảm chiều PCA 90–95%.
   - *Hệ thống thực tế:* Hợp nhất toàn bộ 5 khối đặc trưng (`16 + 59 + 1764 = 1839D`) trên không gian cân bằng khối rồi chiếu PCA giữ `95%` phương sai còn **`225` chiều** — đạt hiệu năng truy vấn cao nhất (`P@1 = 80.0%`, `P@5 = 71.0%`, `mAP@5 = 82.76%`).
4. **Cơ chế phát hiện loài ngoài CSDL (`OOD Detection` theo ngưỡng P95 thực nghiệm):**
   - *Báo cáo 1:* Chưa trình bày thuật toán xử lý khi đầu vào là loài không có trong CSDL.
   - *Hệ thống thực tế:* Đáp ứng Yêu cầu 4 bằng cơ chế tự động tính phân vị thứ 95 (`P95`) của khoảng cách láng giềng gần nhất Leave-One-Out trên 1.200 ảnh DB, kết hợp độ lệch `Core 16D` thô và tỷ lệ đồng thuận Top-K để phân loại 3 mức (`known`, `uncertain`, `out_of_distribution`) mà vẫn trả về 5 ảnh giống nhất.
5. **Chuẩn hóa lược đồ SQLite dạng 3NF + Chỉ mục Cache NumPy + Quản trị CRUD:**
   - *Báo cáo 1 (Bảng 2):* Trình bày bảng phẳng 15 cột ở Excel.
   - *Hệ thống thực tế:* Tách thành 3 bảng quan hệ 3NF (`species`, `leaves`, `leaf_features`) trong SQLite, bổ sung `mask_path`, `created_at`, lưu song song vector dạng `BLOB` (nạp nhanh) và `JSON` + 17 cột `REAL` (lọc/sắp xếp SQL), kèm cơ chế tái lập chỉ mục cache `db/feature_cache.npz` tức thì sau mỗi thao tác Thêm/Xóa trên Web UI.
6. **Chú thích các biến thể trong Bảng 5 đã được chốt cấu hình:**
   - `HSV Color Moments`: Báo cáo 1 ghi `6D (hoặc 9D)` → Chốt **`6D`** vào Bộ 1 (vẫn tính `Skewness` lưu tham khảo trong `features_dict`).
   - `RGB Histogram`: Báo cáo 1 ghi `512 hoặc 96` → Chốt **`96D`** (`32 bins × 3 kênh`).
   - `LBP`: Báo cáo 1 ghi `256 hoặc 59` → Chốt khung **Uniform LBP `59D`** (`P=8, R=1`); hàm `skimage.feature.local_binary_pattern(..., method="uniform")` sinh 10 mã đồng nhất bất biến xoay (`0..9`) chiếm `100%` phân bố trên khung `59` bins (`bin 10..58 = 0`).
   - `Eccentricity` (Mục 3.3.1e): Giữ đúng 4 chỉ số vào Bộ 1 như Báo cáo 1 nêu, đồng thời vẫn tính và lưu cột `eccentricity` trong SQLite để hiển thị tham khảo.

---

## 3. Các điểm THIẾU hoặc CHƯA ĐỒNG NHẤT nhỏ tồn đọng trong Báo cáo 1 (khuyến nghị lưu ý / chỉnh sửa)

1. **Nhắc tới `CNN / Deep Embeddings` và `Hu Moments` ở Phần I nhưng KHÔNG có trong thiết kế Phần III:**
   - *Vị trí trong Báo cáo 1:*
     - Mục 1.2.4 (đoạn P72): có câu *"màu sắc, kết cấu và deep embeddings của lá"*.
     - Mục 1.3.1 (P84) & 1.3.2 (P92): nhắc *"mạng nơ-ron tích chập CNN"*.
     - Mục 1.3.2 (P89) & 1.5.2c (P120): nhắc thoáng *"mô-men Hu"*.
   - *Thực tế:* Tại Phần III & Bảng 5 của chính Báo cáo 1, nhóm đã **loại bỏ CNN và Hu Moments**, chỉ chốt đúng 7 đặc trưng thủ công (Color, Texture, Shape). Hệ thống ở Báo cáo 2 bám sát 100% Phần III & Bảng 5 nên **không sử dụng Deep CNN để trích vector truy vấn và không dùng Hu Moments**.
   - *Khuyến nghị:* Nếu ghép Báo cáo 1 + 2 thành bản nộp cuối, nên xóa cụm *"deep embeddings"*, *"mạng nơ-ron CNN"* và *"mô-men Hu"* ở Phần I của Báo cáo 1 cho đồng nhất tuyệt đối; hoặc giải thích ngắn rằng CNN chỉ được dùng ở bước tách nền (`BiRefNet_lite`), còn toàn bộ vector truy vấn tuân thủ 100% đặc trưng thủ công giải thích được (Explainable CBIR) tại Bảng 5.
2. **Lỗi đánh máy ví dụ mã loài cũ còn sót trong Báo cáo 1:**
   - *Mục 1.2.2 (P54):* Ví dụ ghi `LEAF_MANG_0001.jpg`, `LEAF_GUAV_0015.jpg` (mã Xoài/Ổi cũ) — cần đổi thành `LEAF_APPL_0001.jpg`, `LEAF_TOMA_0015.jpg`.
   - *Bảng 2 (dòng `Image_Path`):* Ví dụ ghi `processed/01_MANG/LEAF_TOMA_0001.jpg` — cần sửa thành `processed/08_Tomato/LEAF_TOMA_0001.jpg`.
3. **Không áp dụng xoay chuẩn hóa trục chính bằng PCA (Orientation Alignment) như gợi ý ở Mục 1.5.2d:**
   - *Báo cáo 1 (Mục 1.5.2d):* Gợi ý dùng đặc trưng bất biến xoay hoặc chuẩn hóa hướng lá.
   - *Lý do triển khai thực tế:* Trên các loài lá gần tròn/xẻ thùy rộng (*Nho* `Ecc = 0.422`, *Dâu tây* `0.538`, *Ớt chuông* `0.553`), hai trục chính chênh lệch nhỏ nên hướng PCA dễ đảo lệch $90^\circ/180^\circ$ ngẫu nhiên và nội suy xoay làm mờ mép răng cưa. Vì các đặc trưng `Color, GLCM (8 hướng), Uniform LBP (riu2 bất biến xoay), Circularity, Solidity` đã có tính bất biến xoay tốt, hệ thống giữ nguyên ảnh chuẩn hóa sắc nét kết hợp `Block L2-Norm` (`mAP@5 = 82.76%`).
