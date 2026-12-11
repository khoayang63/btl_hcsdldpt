# Kịch Bản Trả Lời Bảo Vệ — Hệ CSDL & Tìm Kiếm Ảnh Lá Cây (CBLIR)

Tài liệu tóm tắt nhanh các câu trả lời chuẩn, bám sát số liệu thật từ `db/leaf_database.db` và mã nguồn hệ thống để dùng khi bảo vệ môn **Cơ sở dữ liệu Đa phương tiện**.

---

## PHẦN 1: DỮ LIỆU (BƯỚC 1 — CẦN THUỘC LÒNG)

### 1.1. Câu trả lời tổng quát (nói trong 20–30 giây)
> *"Dữ liệu của nhóm gồm **1.200 ảnh lá cây trong CSDL**, chia đều cho **8 loài** (mỗi loài đúng **150 ảnh**, tỷ lệ mất cân bằng `IR = 1.0`), toàn bộ được chuẩn hóa về kích thước `256 × 256 px`. Ngoài ra nhóm tách riêng **40 ảnh kiểm thử độc lập** (`8 loài × 5 ảnh/loài`, hoàn toàn không nằm trong CSDL) để đánh giá khách quan độ chính xác tìm kiếm (`P@1`, `P@3`, `P@5`, `mAP@5`)."*

### 1.2. Danh sách thuộc lòng 8 loài lá trong CSDL

| STT | Mã | Tên tiếng Việt (Anh) | Tên khoa học (Họ) | Đặc điểm nhận diện bằng mắt thường | Chỉ số nổi bật trong DB |
| :-: | :-: | :--- | :--- | :--- | :--- |
| 1 | `APPL` | **Táo tây** (*Apple*) | *Malus domestica* (Rosaceae) | Dáng bầu dục/trứng cân đối, mép răng cưa nhỏ mịn, gân lông chim | Trung tính nhất 8 loài (`Circ=0.579`, `Solid=0.897`) — dễ nhầm sang Cherry/Peach |
| 2 | `CHER` | **Anh đào** (*Cherry*) | *Prunus avium* (Rosaceae) | Bầu dục thuôn dài, bề mặt **bóng mịn đều màu**, răng cưa kép mịn | `GLCM Homogeneity = 0.747` (#2), `Contrast = 4.99` (thấp) |
| 3 | `GRAP` | **Nho** (*Grape*) | *Vitis vinifera* (Vitaceae) | Phiến lá xòe rộng, **xẻ thùy chân vịt 3–5 thùy**, răng cưa thô góc cạnh, gân chân vịt | `Eccentricity = 0.422` (thấp nhất — tròn/xòe rộng), `Solidity = 0.852` (thấp nhất), `Contrast = 8.48` (#2) |
| 4 | `PEAC` | **Đào** (*Peach*) | *Prunus persica* (Rosaceae) | **Dáng mũi mác rất thuôn dài**, bề mặt mịn nhất, răng cưa mịn | `Eccentricity = 0.884` (#1 — dài nhất), `Homogeneity = 0.783` (#1 — mịn nhất) |
| 5 | `PEPP` | **Ớt chuông** (*Pepper*) | *Capsicum annuum* (Solanaceae) | Bầu dục thuôn, chóp nhọn, **mép lá trơn nguyên 100%** (không răng cưa) | `Circularity = 0.659` (#2), `Solidity = 0.918` (#3) |
| 6 | `POTA` | **Khoai tây** (*Potato*) | *Solanum tuberosum* (Solanaceae) | **Dáng trứng rộng đầy đặn**, mép trơn/lượn sóng nhẹ, **bề mặt nhám rõ** | `Circularity = 0.678` (#1), `Solidity = 0.945` (#1), `Contrast = 8.29` (#3) |
| 7 | `STRA` | **Dâu tây** (*Strawberry*) | *Fragaria × ananassa* (Rosaceae) | Dáng trứng ngược, **răng cưa bản rộng sắc nhọn**, **gân phụ nổi cộm rõ nhất** | `GLCM Contrast = 11.00` (#1 — nhám nhất), `Homogeneity = 0.563` (thấp nhất) |
| 8 | `TOMA` | **Cà chua** (*Tomato*) | *Solanum lycopersicum* (Solanaceae) | **Xẻ thùy sâu phức tạp** dạng lá phức, mép khía răng nhọn | `Solidity = 0.852` (đồng thấp nhất cùng Nho), `Circularity = 0.476` |

### 1.3. Giống nhau & Khác nhau bằng cảm tính → Suy ra chọn đặc trưng gì?
- **Điểm giống nhau:** Cả 8 loài đều là **lá cây màu xanh diệp lục** → nếu chỉ nhìn màu sắc đơn thuần thì rất khó phân biệt (thực nghiệm chứng minh: chỉ dùng `RGB Histogram` chỉ đạt `mAP@5 = 49.45%`).
- **Điểm khác nhau bằng mắt thường (3 khía cạnh chính):**
  1. **Hình dáng tổng thể & kiểu mép lá:** Có loài rất dài như *Đào*, tròn đầy như *Khoai tây*, xẻ thùy sâu như *Nho / Cà chua*; mép trơn nguyên (*Ớt chuông*) vs răng cưa to (*Dâu tây*).  
     ⇒ **Chọn nhóm Hình dạng (Shape):** 4 chỉ số hình học (`Circularity`, `Solidity`, `Aspect Ratio`, `Eccentricity`) + **HOG** (mã hóa đường viền mép lá & hướng gân chính).
  2. **Bề mặt lá & độ nổi của hệ gân:** Có loài bóng mịn (*Đào, Anh đào*), có loài gân nổi cộm và nhám (*Dâu tây, Khoai tây, Nho*).  
     ⇒ **Chọn nhóm Kết cấu (Texture):** **GLCM** (độ tương phản/đồng nhất bề mặt) + **Uniform LBP** (vi kết cấu bề mặt & mạng gân nhỏ).
  3. **Sắc độ xanh & độ bão hòa (tách khỏi ánh sáng):** Táo thiên xanh đậm (`H ≈ 59°`), Đào thiên xanh vàng (`H ≈ 39°`), cộng thêm màu đốm bệnh/vàng lá.  
     ⇒ **Chọn nhóm Màu sắc (Color):** **HSV Color Moments**, **Hue Histogram** (ổn định sáng hơn RGB) và **RGB Histogram** (làm đối chứng).

---

## PHẦN 2: TÁCH NỀN (SEGMENTATION — CÂU HỎI HAY BỊ XOÁY)

### 2.1. Tại sao bắt buộc phải tách nền?
> *"Bài toán là tìm kiếm theo nội dung của **chiếc lá**, không phải phông nền. Nếu không tách nền thì màu nền xám/trắng, bóng đổ và khung viền ảnh sẽ chiếm phần lớn pixel: màu trung bình bị kéo về màu nền, GLCM/LBP đo độ mịn của nền thay vì bề mặt lá, còn đường bao hình học thì không xác định được → đặc trưng trích ra sẽ vô nghĩa."*

### 2.2. Làm sao đảm bảo tách nền ĐÚNG, không cắt dính mất lá hay còn thừa nền?
Trả lời rõ theo 3 ý:
1. **Không chỉ tin mù quáng vào 1 thuật toán ngưỡng đơn giản:**
   - Nếu chỉ dùng thuật toán truyền thống **Otsu** (chuyển ảnh sang mức xám rồi tìm ngưỡng $t^*$), các vùng lá màu xanh sáng có độ sáng grayscale (`~140–170`) trùng đúng với độ sáng nền xám nên Otsu dễ bị đục lỗ trên phiến lá hoặc dính bóng đổ.
2. **Giải pháp của hệ thống (tách nền sâu `BiRefNet_lite` + hậu xử lý đường bao + kiểm tra trực quan):**
   - Với **1.200 ảnh trong CSDL**, hệ thống dùng mô hình phân đoạn nền `BiRefNet_lite` sinh bản đồ xác suất thuộc **tiền cảnh (chiếc lá)** $P(\text{leaf}) \in [0, 1]$, thu nhỏ mượt (`BILINEAR`) về `256×256`, cắt ngưỡng `> 0.5` (`> 128/255`), sau đó **lọc giữ đúng 1 đường bao kín lớn nhất (`largest contour`)** để xóa sạch mọi đốm nhiễu rời rạc ngoài lá, rồi lưu mặt nạ chuẩn vào `dataset/masks/` và kiểm tra trực quan chất lượng tách nền.
   - Với **ảnh truy vấn Online**, hệ thống áp dụng cùng quy trình tự động `BiRefNet_lite` (và có sẵn `Otsu + Saturation + Morphology` làm nhánh dự phòng/đối chứng để người dùng so sánh trực tiếp trên từng ảnh).
3. **Chuẩn hóa khung ảnh `256 × 256` trước khi tách nền:** Co giãn **giữ nguyên tỷ lệ gốc** (không kéo méo hình) và đệm phần viền trống bằng màu trung vị dọc 4 cạnh ảnh để không tạo cạnh giả.

---

## PHẦN 3: PHƯƠNG PHÁP TRÍCH RÚT 7 ĐẶC TRƯNG & BẢN CHẤT TOÁN HỌC
*(Trình bày trực tiếp trên 1 ảnh lá trong thư mục, chưa cần mở code)*

### 3.1. Tóm tắt khái quát toàn bộ phương pháp (nói trong 45–60 giây)
> *"Từ một ảnh lá đã chuẩn hóa `256 × 256` và tách nền sạch ra mặt nạ nhị phân `mask` cùng đường bao `contour`, hệ thống chỉ tính đặc trưng trên **đúng các pixel thuộc phiến lá (`mask > 0`)**, trích ra **3 nhóm gồm 7 đặc trưng**:*
> 1. ***Màu sắc:** Chuyển sang không gian **HSV** để tính trung bình và độ lệch chuẩn 3 kênh H, S, V (`6 chiều`), kèm biểu đồ phân bố sắc độ **Hue Histogram (`180 chiều`)** và **RGB Histogram (`96 chiều`)**.*
> 2. ***Hình dạng:** Từ đường bao `contour` tính 4 đại lượng hình học bất biến tỷ lệ (`Circularity`, `Solidity`, `Aspect Ratio`, `Eccentricity` — `4 chiều`), kết hợp **HOG (`1764 chiều`)** trên ảnh lá cắt sát khung bao `64 × 64` để mã hóa hướng mép lá và hệ gân chính.*
> 3. ***Kết cấu:** Tính ma trận đồng xuất hiện mức xám **GLCM** trên 32 mức xám theo 8 hướng để lấy 6 chỉ số bề mặt (`6 chiều`), kết hợp **Uniform LBP (`59 chiều`)** mã hóa vi kết cấu từng điểm ảnh với 8 điểm láng giềng xung quanh."*

### 3.2. Bản chất toán học & Công thức của từng phép biến đổi (khi thầy hỏi sâu)

#### A. Nhóm Màu sắc (Color)
1. **HSV Color Moments (`6D`):** Trên tập pixel lá $M = \{(x,y) : \text{mask}(x,y) > 0\}$, với từng kênh $c \in \{H, S, V\}$:
   $$\mu_c = \frac{1}{|M|}\sum_{p \in M} I_c(p), \qquad \sigma_c = \sqrt{\frac{1}{|M|}\sum_{p \in M} (I_c(p) - \mu_c)^2}$$
   - *Tại sao dùng HSV thay vì RGB?* Vì RGB trộn lẫn màu sắc và độ sáng trên cả 3 kênh (ánh sáng đổi là cả R, G, B đổi theo); còn HSV tách riêng **sắc độ (`H`)** khỏi **độ bão hòa (`S`)** và **độ sáng (`V`)**.
2. **Hue Histogram (`180D`) & RGB Histogram (`96D`):** Đếm tần suất pixel lá rơi vào từng bin (Hue: 180 bin từ `0..179`, RGB: 32 bin × 3 kênh = 96 bin), rồi **chia cho tổng số pixel lá** để chuyển thành phân bố xác suất ($\sum h_b = 1$) → giúp lá to và lá nhỏ so sánh công bằng với nhau.

#### B. Nhóm Hình dạng (Shape)
3. **4 Đặc trưng hình thái (`4D`) từ đường bao `contour`:**
   - **Độ tròn (`Circularity`):** $C = \dfrac{4\pi A}{P^2} \in (0, 1]$ ($A$: diện tích, $P$: chu vi). Hình tròn lý tưởng $C = 1$; lá càng xẻ thùy/răng cưa (chu vi $P$ lớn) thì $C$ càng nhỏ (*Nho `0.465`, Cà chua `0.476`* vs *Khoai tây `0.678`*).
   - **Độ đặc (`Solidity`):** $S = \dfrac{A}{A_{\text{convex\_hull}}} \in (0, 1]$. Đo tỷ lệ phần thịt lá so với bao lồi nhỏ nhất bọc ngoài → lá xẻ thùy sâu bị khuyết lõm nhiều nên $S$ nhỏ (*Nho, Cà chua `0.852`* vs *Khoai tây `0.945`*).
   - **Tỷ lệ khung bao (`Aspect Ratio`):** $AR = \dfrac{W}{H}$ (rộng / cao của hình chữ nhật bao ngoài).
   - **Độ lệch tâm (`Eccentricity`):** Khớp một hình elip vào đường bao với bán trục lớn $a$, bán trục nhỏ $b$:
     $$e = \sqrt{1 - \frac{b^2}{a^2}} \in [0, 1)$$
     Gần `0` = lá tròn/xòe (*Nho `0.422`*), gần `1` = lá thuôn dài (*Đào `0.884`*).

4. **HOG — Histogram of Oriented Gradients (`1764D`):**
   - **Bước 1 (Đạo hàm rời rạc tại từng pixel):** Cắt sát lá về ảnh xám `64 × 64` (nền đen `0`), tính đạo hàm theo phương ngang và phương dọc:
     $$G_x(x,y) = I(x+1,y) - I(x-1,y), \qquad G_y(x,y) = I(x,y+1) - I(x,y-1)$$
   - **Bước 2 (Độ lớn & Hướng gradient):**
     $$M(x,y) = \sqrt{G_x^2 + G_y^2}, \qquad \theta(x,y) = \arctan2(G_y, G_x) \bmod 180^\circ$$
     *(Dùng góc không dấu `0°–180°` để cạnh sáng→tối và tối→sáng cùng hướng đều gộp chung).*
   - **Bước 3 (Chia ô & Gom khối):**
     - Chia ảnh `64×64` thành lưới **`8×8` ô (`cell`)**, mỗi ô `8×8` pixel → gom gradient vào **9 bin góc** (mỗi bin `20°`, trọng số là độ lớn $M$).
     - Gom **`2×2` ô thành 1 khối (`block`)** gồm $4 \times 9 = 36$ chiều, trượt bước 1 ô được $7 \times 7 = 49$ khối, mỗi khối chuẩn hóa L2 để chống thay đổi tương phản ánh sáng.
     - **Tổng số chiều:** $7 \times 7 \times 36 = \mathbf{1764\text{ chiều}}$.

#### C. Nhóm Kết cấu (Texture)
5. **GLCM — Ma trận đồng xuất hiện mức xám (`6D`):**
   - **Bản chất ma trận:** Lượng tử hóa ảnh xám lá từ `256` mức về **`32` mức** (`roi // 8`) để ma trận gọn (`32×32`) và chống nhiễu. Phần tử $P(i, j)$ đếm tần suất cặp pixel cách nhau khoảng cách $d$ theo góc $\theta$ có mức xám lần lượt là $i$ và $j$, rồi chuẩn hóa tổng bằng `1`.
   - Tính trên **2 khoảng cách** $d \in \{1, 3\}$ × **4 trục** $\{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$ có đối xứng (`symmetric=True` → phủ đủ **8 hướng**, tạo tính bất biến xoay), rồi lấy trung bình 6 chỉ số:
     - **Contrast:** $\sum_{i,j} (i-j)^2 P(i,j)$ *(lớn = gân nổi, răng cưa rõ — Dâu tây cao nhất `11.0`)*
     - **Dissimilarity:** $\sum_{i,j} |i-j| P(i,j)$
     - **Homogeneity:** $\sum_{i,j} \frac{P(i,j)}{1 + (i-j)^2}$ *(lớn = bề mặt bóng mịn — Đào `0.783`, Anh đào `0.747`)*
     - **ASM:** $\sum_{i,j} P(i,j)^2$ và **Energy** $= \sqrt{\text{ASM}}$ *(độ đều lặp lại)*
     - **Correlation:** $\sum_{i,j} \frac{(i-\mu_i)(j-\mu_j)}{\sigma_i \sigma_j} P(i,j)$ *(độ tương quan tuyến tính giữa các pixel lân cận)*.

6. **Uniform LBP — Mẫu nhị phân cục bộ (`59D`):**
   - Tại mỗi pixel tâm $g_c$, xét $P = 8$ điểm láng giềng trên vòng tròn bán kính $R = 1$:
     $$\text{LBP}_{8,1}(x_c, y_c) = \sum_{p=0}^{7} s(g_p - g_c)\cdot 2^p, \qquad s(u) = \begin{cases} 1 & u \ge 0 \\ 0 & u < 0 \end{cases}$$
   - Vì chỉ so sánh dấu lớn/nhỏ, LBP **bất biến với thay đổi độ sáng đơn điệu**.
   - **Uniform (`method="uniform"`):** Chỉ giữ các mẫu có tối đa `2` lần chuyển đổi `0↔1` trên vòng tròn (biểu diễn cạnh, góc, chấm phẳng) và gộp chung theo số bit `1` (`riu2` — bất biến xoay, tập trung vào `10` bin đầu trong mảng `59` bin), chuẩn hóa tổng histogram về `1`.

---

## PHẦN 4: BƯỚC 2 — CƠ SỞ DỮ LIỆU & GIẢI PHẪU VECTOR ĐẶC TRƯNG

### 4.1. Show Cơ sở dữ liệu: Mô hình dữ liệu & Tại sao chọn SQLite 3NF + Cache `.npz`?

> **Câu trả lời tổng quát khi thầy hỏi về mô hình dữ liệu & tính hợp lý với quy mô:**
> *"Hệ thống sử dụng **mô hình dữ liệu quan hệ chuẩn hóa 3NF** cài đặt trên **SQLite3** (`db/leaf_database.db`, `14.57 MB`) kết hợp lớp chỉ mục ma trận trên RAM (`db/feature_cache.npz`, `13.67 MB`). CSDL không gom bừa vào 1 bảng mà tách chuẩn thành **3 bảng có khóa ngoại (`FOREIGN KEY`)** để tránh dư thừa dữ liệu và có **3 chỉ mục B-Tree** phục vụ lọc/sắp xếp nhanh."*

| Bảng | Số bản ghi | Khóa & Quan hệ | Lưu trữ gì? |
| :--- | :---: | :--- | :--- |
| **`species`** | `8` dòng | `PK: code` | Danh mục thực vật học của 8 loài (`name_vi`, `name_en`, `scientific_name`, `family`, `leaf_shape`, `margin_type`, `venation_type`) — tách riêng để **không lặp lại 150 lần** mỗi loài. |
| **`leaves`** | `1.200` dòng | `PK: leaf_id`, `FK: species_code → species(code)` | Siêu dữ liệu đối tượng ảnh lá (`new_name`, `original_name`, `source`, `width_px`, `height_px`, `file_format`, `image_path`, `mask_path`, `created_at`). |
| **`leaf_features`** | `1.200` dòng | `PK/FK: leaf_id → leaves(leaf_id) ON DELETE CASCADE` (quan hệ 1–1) | Lưu song song: **5 vector BLOB nhị phân `float32`** (nạp nhanh), **5 chuỗi JSON** (xem trực tiếp từng con số trên giao diện), **17 cột `REAL`** (`color_h_mean`, `circularity`, `solidity`, `glcm_contrast`...) + tọa độ `pca_x, pca_y, pca_z`. |

- **3 Chỉ mục B-Tree:** `idx_leaves_species`, `idx_features_circ`, `idx_features_hue`.
- **Xem code tạo lược đồ 3 bảng:** [database.py (dòng 40–117)](file:///c:/Users/OS/Desktop/hcsdlpt/src/database.py#L40-L117)

```sql
-- Trích lược đồ 3 bảng 3NF trong src/database.py (dòng 45-115)
CREATE TABLE IF NOT EXISTS species (
    code TEXT PRIMARY KEY, name_vi TEXT NOT NULL, name_en TEXT NOT NULL,
    scientific_name TEXT NOT NULL, family TEXT NOT NULL,
    leaf_shape TEXT, margin_type TEXT, venation_type TEXT
);
CREATE TABLE IF NOT EXISTS leaves (
    leaf_id TEXT PRIMARY KEY, new_name TEXT NOT NULL, original_name TEXT,
    species_code TEXT NOT NULL, source TEXT, width_px INTEGER NOT NULL,
    height_px INTEGER NOT NULL, image_path TEXT NOT NULL, mask_path TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (species_code) REFERENCES species(code)
);
CREATE TABLE IF NOT EXISTS leaf_features (
    leaf_id TEXT PRIMARY KEY,
    core_16d_json TEXT NOT NULL, lbp_59d_json TEXT NOT NULL,
    hue_hist_180d_json TEXT NOT NULL, rgb_hist_96d_json TEXT NOT NULL, hog_stats_json TEXT NOT NULL,
    core_16d_blob BLOB NOT NULL, lbp_59d_blob BLOB NOT NULL, hog_1764d_blob BLOB NOT NULL,
    hue_hist_180d_blob BLOB NOT NULL, rgb_hist_96d_blob BLOB NOT NULL,
    pca_x REAL, pca_y REAL, pca_z REAL,
    color_h_mean REAL, ..., circularity REAL, solidity REAL, ..., glcm_correlation REAL,
    FOREIGN KEY (leaf_id) REFERENCES leaves(leaf_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_leaves_species ON leaves(species_code);
CREATE INDEX IF NOT EXISTS idx_features_circ  ON leaf_features(circularity);
CREATE INDEX IF NOT EXISTS idx_features_hue   ON leaf_features(color_h_mean);
```

- **Tại sao chọn SQLite + `.npz` mà KHÔNG cài MySQL Server hay Qdrant cho bài toán này?**
  - Với quy mô **1.200 ảnh**, SQLite nhẹ, chạy nội bộ không cần dựng Docker/Server như MySQL/Qdrant nhưng vẫn đảm bảo đầy đủ **quan hệ 3NF, khóa ngoại `ON DELETE CASCADE`, B-Tree Index và CRUD**.
  - Còn khi truy vấn vector, quét tuyến tính trên ma trận NumPy nạp sẵn từ `feature_cache.npz` (`1200 × 225`) chỉ mất **`~5–12 ms`** và **chính xác 100% (Exact Nearest Neighbor)**. Chỉ khi mở rộng lên quy mô `> 100.000` ảnh thì mới cần chuyển sang Vector DB / ANN như **Qdrant (HNSW)** hoặc **FAISS**.

---

### 4.2. Show Đặc trưng: Vị trí từng chiều, Độ thưa (tỷ lệ số `0`) & Số thật trong DB

#### A. Bảng giải phẫu từng vector & đo độ thưa thực tế trên 1.200 ảnh DB

| Vector | Số chiều | Cấu trúc từng vị trí | Tỷ lệ số `0` thực tế | Miền giá trị (`Min .. Max`) | Giải thích với thầy (đặc biệt về độ thưa!) |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **`core_16d`** | `16` | `[0..5]` HSV Moments (`H/S/V` mean & std)<br>`[6..9]` Shape (`AR, Circ, Solid, Ecc`)<br>`[10..15]` GLCM (`Cont, Diss, Homog, ASM, Eng, Corr`) | **`0.0%`** *(đặc 100%)* | `0.0273 .. 218.39` | Hoàn toàn đặc, mỗi vị trí gắn với 1 chỉ số hình thái/màu/kết cấu cụ thể. |
| **`ext_pca_95`** *(mặc định)* | `225` | 225 thành phần chính từ `Full 1839D` giữ $\ge 95\%$ phương sai | **`0.0%`** *(đặc 100%)* | `-0.8470 .. +0.8127` | **Hoàn toàn không thưa (`0%` số 0), trung bình `0.0000`**, triệt tiêu sạch các chiều bằng `0` của HOG/LBP trước khi tính Cosine/Euclidean! |
| **`hog_1764d`** | `1764` | $7 \times 7 = 49$ block trượt (`2×2` cell × `9` bin góc = `36D`/block) trên ảnh lá `64×64` (`8×8` cell) | `30.9%` | `0.0000 .. 1.0000` | `30.9%` số 0 rơi đúng vào **4 góc nền đen ngoài biên lá** sau khi tách nền — hoàn toàn tự nhiên do lá có dáng bầu dục/thuôn nằm trong khung vuông `64×64`. |
| **`lbp_59d`** | `59` | `[0..9]` 10 mã đồng nhất bất biến xoay (`riu2`)<br>`[10..58]` để trống (`0.0`) theo khung 59-bin | **`0.0%`** *(bin 0..9)*<br>`100%` *(bin 10..58)* | `0.0000 .. 0.4161` | **Điểm cần chủ động giải thích:** `skimage` với `method="uniform"` trả về `P+2 = 10` mã bất biến xoay (`riu2`) nằm gọn trong 10 bin đầu (`0%` số 0, tổng = `1.0`). 49 bin đuôi bằng `0` **KHÔNG làm lệch khoảng cách** vì Z-Score gán `std=1.0` nên sau Z-Score chúng bằng `0.0` và bị PCA loại bỏ sạch! |
| **`hue_hist_180d`** | `180` | 180 bin sắc độ `0°..360°` (mỗi bin `2°`), tổng = `1.0` | `59.9%` | `0.0000 .. 0.4391` | **Tại sao thưa (~60% là 0)?** Do bản chất sinh học của lá xanh: sắc độ tập trung dày ở dải **xanh lục–vàng (`H ≈ 15°–95°`)**, còn dải **xanh lam/tím/đỏ** không có pixel nào nên bằng `0`. Vì histogram thưa nên ta **không dùng Euclidean**, mà dùng **Chi-Square (`+1e-8`)**, **Intersection** ($\sum \min$) và **Bhattacharyya** ($\sum \sqrt{H_1 H_2}$) — không bị sai lệch bởi các bin `0`! |
| **`rgb_hist_96d`** | `96` | `32` bin R + `32` bin G + `32` bin B, chuẩn hóa tổng = `1.0` | `21.5%` | `0.0000 .. 0.1544` | Tương tự Hue, đo bằng Chi-Square / Intersection / Bhattacharyya. |

#### B. Con số cụ thể của 1 mẫu thật (`LEAF_POTA_0001` — Khoai tây) để show trực tiếp cho thầy
- **Cách mở nhanh trên Web UI:** Vào tab **Quản lý CSDL** → bấm nút **Chi tiết** của bất kỳ dòng lá nào → hiển thị đầy đủ bảng 16 chỉ số + JSON toàn bộ vector (`core_16d`, `lbp_59d`, `hue_hist_180d`, `rgb_hist_96d`).
- **Ví dụ số thật trích từ `LEAF_POTA_0001`:**
  - `core_16d` (`16D`, `0%` số 0):
    `[H_mean=27.67, H_std=8.26, S_mean=119.69, S_std=43.30, V_mean=181.56, V_std=45.06 | AR=0.7220, Circ=0.6896, Solid=0.9580, Ecc=0.6663 | Cont=11.608, Diss=1.6376, Homog=0.6032, ASM=0.0999, Energy=0.3160, Corr=0.9492]`
  - `lbp_59d[:10]` (10 bin hoạt động, tổng = `1.0`):
    `[0.0773, 0.0873, 0.0688, 0.1067, 0.1340, 0.1153, 0.0853, 0.0908, 0.0855, 0.1489]` *(bin 10..58 = `0.0`)*
  - `ext_pca_95[:8]` (8 chiều đầu trong 225 chiều PCA, `0%` số 0):
    `[0.2097, 0.2195, 0.2482, -0.3393, -0.1928, 0.5108, 0.1861, -0.1089]`

---

## PHẦN 5: BƯỚC 3 — TÌM KIẾM (SHOW CODE TOÀN BỘ QUY TRÌNH)

Toàn bộ luồng truy vấn từ lúc nhận file ảnh đến khi xuất Top-K đi qua **5 điểm code rõ ràng** (bấm trực tiếp vào link để nhảy tới đúng dòng trong IDE):

### 5.1. Bước 3.1 — Nhận file ảnh & tham số truy vấn
- **Vị trí code:** [app.py (dòng 125–175)](file:///c:/Users/OS/Desktop/hcsdlpt/app.py#L125-L175) — route `POST /api/search`.

```python
# app.py (dòng 125-175)
@app.route("/api/search", methods=["POST"])
def api_search():
    query_path, query_label, exclude_leaf_id = None, "", None
    if "query_image" in request.files and request.files["query_image"].filename:
        f = request.files["query_image"]
        save_path = os.path.join(UPLOAD_DIR, "query_upload.png")
        f.save(save_path)                      # Lưu file ảnh người dùng upload
        query_path, query_label = save_path, f.filename
    elif request.form.get("sample_name"):
        sample_name = os.path.basename(request.form.get("sample_name"))
        query_path = os.path.join(DATA_DIR, "test_queries", sample_name)
    elif request.form.get("db_leaf_id"):
        leaf = database.get_leaf_detail(request.form.get("db_leaf_id"), DB_PATH)
        query_path = os.path.join(DATASET_DIR, leaf["image_path"])
        exclude_leaf_id = leaf["leaf_id"]      # Loại chính nó khỏi Top-K

    feature_set = request.form.get("feature_set", "ext_lbp_75d")
    metric      = request.form.get("metric", "cosine")
    seg_method  = request.form.get("seg_method", "birefnet")
    weight_mode = request.form.get("weight_mode", "balanced")
    top_k       = max(1, min(20, int(request.form.get("top_k", 5))))

    results, intermediate = engine.search(
        query_path, top_k=top_k, feature_set=feature_set,
        metric=metric, seg_method=seg_method, weight_mode=weight_mode,
        weights=custom_weights, exclude_leaf_id=exclude_leaf_id,
    )
```

### 5.2. Bước 3.2 — Trích xuất đặc trưng của ảnh truy vấn
- **Vị trí code:** Gọi tại [search_engine.py (dòng 652–673)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L652-L673) → thực thi tại [feature_extractor.py (dòng 436–476)](file:///c:/Users/OS/Desktop/hcsdlpt/src/feature_extractor.py#L436-L476).

```python
# src/feature_extractor.py (dòng 460-476)
img_bgr = normalize_leaf_image(raw_img, STANDARD_IMAGE_SIZE)   # 1. Chuẩn hóa 256×256
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
mask, contour, used_method = segment_leaf(img_bgr, method=seg_method)  # 2. Tách nền

color_6d, color_detail = extract_color_moments(img_bgr, mask)  # 3a. HSV Moments 6D
hue_180d = extract_hue_histogram(img_bgr, mask)                # 3b. Hue Hist 180D
rgb_96d  = extract_rgb_histogram_96d(img_bgr, mask)            # 3c. RGB Hist 96D
shape_4d, shape_detail = extract_geometric_morphology(contour) # 4a. Shape 4D
hog_1764d = extract_hog_features(gray, mask)                   # 4b. HOG 1764D
glcm_6d   = extract_glcm_features(gray, mask)                  # 5a. GLCM 6D
lbp_59d, lbp_map = extract_lbp_features(gray, mask)            # 5b. Uniform LBP 59D

core_16d = np.concatenate([color_6d, shape_4d, glcm_6d], axis=0).astype(np.float32)
```

### 5.3. Bước 3.3 — Load DB vector ở đâu?
- **Pha Offline (SQLite → `db/feature_cache.npz`):** [extract_features.py (dòng 107–120)](file:///c:/Users/OS/Desktop/hcsdlpt/extract_features.py#L107-L120) đọc toàn bộ vector từ SQLite (`database.get_all_feature_matrices`), tính sẵn Z-Score $(\mu, \sigma)$, Block L2, PCA 95% (`225D`) và ngưỡng `P95` rồi lưu xuống `db/feature_cache.npz`.
- **Pha Online (Nạp lên RAM khi khởi chạy Flask):** [search_engine.py (dòng 338–399)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L338-L399) — `LeafSearchEngine.reload()`.

```python
# src/search_engine.py (dòng 343-395)
def reload(self):
    data = np.load(self.cache_file, allow_pickle=True)   # Load db/feature_cache.npz vào RAM
    self.leaf_ids      = data["leaf_ids"]                # (1200,)
    self.core_norm     = data["core_norm"]               # (1200, 16)  — Z-Score
    self.lbp_norm      = data["lbp_norm"]                # (1200, 59)  — Z-Score
    self.hog_norm      = data["hog_norm"]                # (1200, 1764)— Z-Score
    self.ext_pca_95    = data["ext_pca_95"]              # (1200, 225) — Block L2 + PCA 95%
    self.hue_hist      = data["hue_hist"]                # (1200, 180)
    self.rgb_hist      = data["rgb_hist"]                # (1200, 96)
    self.db_blocks = {                                   # Tách 5 khối để ghép Block L2 real-time
        "color": self.core_norm[:, IDX_COLOR], "shape": self.core_norm[:, IDX_SHAPE],
        "texture": self.core_norm[:, IDX_TEXTURE], "lbp": self.lbp_norm, "hog": self.hog_norm,
    }
```

### 5.4. Bước 3.4 — So sánh 2 vector (Measure — tự cài công thức toán học tường minh)
> **Điểm cộng khi show code:** Hệ thống **KHÔNG gọi hộp đen** `scipy.spatial.distance` hay `sklearn.metrics.pairwise`, mà **tự viết tường minh 6 công thức khoảng cách** bằng phép toán ma trận NumPy!
- **Vector metrics (Cosine, Euclidean, Manhattan):** [search_engine.py (dòng 279–313)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L279-L313)
- **Histogram metrics (Chi-Square, Intersection, Bhattacharyya):** [search_engine.py (dòng 316–335)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L316-L335)
- **Điều phối gọi độ đo theo bộ đặc trưng:** [search_engine.py (dòng 564–594)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L564-L594)

```python
# src/search_engine.py (dòng 281-301) — Tự cài Cosine / Euclidean / Manhattan
if metric == "manhattan":
    dists = np.sum(np.abs(db_mat - q_vec), axis=1) / dim
    sims  = 100.0 * np.exp(-dists / 1.2)
elif metric == "cosine":
    db_norms = np.linalg.norm(db_mat, axis=1)
    q_norm   = float(np.linalg.norm(q_vec))
    cos_sim  = np.clip((db_mat @ q_vec) / (db_norms * q_norm), -1.0, 1.0)
    dists    = 1.0 - cos_sim
    sims     = np.clip(cos_sim * 100.0, 0.0, 100.0)
else:  # euclidean
    dists = np.linalg.norm(db_mat - q_vec, axis=1) if unit_blocks else (
            np.linalg.norm(db_mat - q_vec, axis=1) / np.sqrt(dim))

# src/search_engine.py (dòng 318-334) — Tự cài Intersection / Bhattacharyya / Chi-Square
if metric == "intersection":
    inter = np.sum(np.minimum(db_hist, q_hist), axis=1)
    dists = np.clip(1.0 - inter, 0.0, 1.0)
elif metric == "bhattacharyya":
    bc    = np.clip(np.sum(np.sqrt(np.maximum(db_hist * q_hist, 0.0)), axis=1), 0.0, 1.0)
    dists = np.sqrt(np.maximum(1.0 - bc, 0.0))
else:  # chi_square
    diff  = db_hist - q_hist
    dists = 0.5 * np.sum((diff * diff) / (db_hist + q_hist + 1e-8), axis=1)
```

### 5.5. Bước 3.5 — Thuật toán sắp xếp & lấy Top-K (Cách trả lời tránh bị bắt bẻ "chỉ gọi thư viện")
- **Vị trí code:** [search_engine.py (dòng 603–605)](file:///c:/Users/OS/Desktop/hcsdlpt/src/search_engine.py#L603-L605)

```python
# src/search_engine.py (dòng 603-605)
available_cnt = int(np.sum(np.isfinite(total_dists)))
top_k         = max(1, min(int(top_k), available_cnt))
top_indices   = np.argsort(total_dists)[:top_k]   # Sắp xếp khoảng cách tăng dần -> lấy Top-K
```

- **Hiểu bản chất để trả lời sâu khi thầy hỏi về thuật toán sắp xếp (không dừng ở "em gọi `argsort`"):**
  1. **Bên dưới `np.argsort` chạy thuật toán gì?**
     - Mặc định `np.argsort` dùng **Introsort** (thuật toán lai của **QuickSort** + tự chuyển sang **HeapSort** khi độ sâu đệ quy vượt $2\log_2 N$ để đảm bảo không rơi vào trường hợp xấu nhất $O(N^2)$ + **Insertion Sort** cho các đoạn con nhỏ $\le 16$ phần tử).
     - Độ phức tạp: **$O(N \log N)$** với $N = 1.200$ ảnh (chỉ ~`12.000` phép so sánh, thực thi `< 0.1 ms`).
  2. **Nếu tự viết thuật toán tối ưu chỉ để lấy Top-$K$ ($K = 5 \ll N$) mà KHÔNG sắp xếp toàn bộ mảng:**
     - **Cách 1 — Dùng Max-Heap kích thước $K$ (`O(N log K)`):** Duyệt 1 vòng qua 1.200 khoảng cách, duy trì một cây **Max-Heap** chỉ giữ đúng $K = 5$ khoảng cách nhỏ nhất (gốc heap là khoảng cách lớn nhất trong 5 phần tử đang giữ). Nếu gặp ảnh mới có `dist < heap[0]` thì thay gốc và vun lại đống (`sift-down` tốn $O(\log K)$). Cuối cùng sắp xếp đúng 5 phần tử này!
     - **Cách 2 — Quickselect (`O(N)` trung bình, tương đương `np.argpartition`):** Dùng bước chia mảng (`partition` theo pivot giống QuickSort) nhưng chỉ đệ quy vào đúng 1 nửa chứa vị trí thứ $K$, tìm ra tập $K$ phần tử nhỏ nhất trong $O(N)$, rồi mới sắp xếp $K$ phần tử đó trong $O(K \log K)$.
     ```python
     # Minh họa ý tưởng tự viết lấy Top-K không sắp xếp cả mảng (O(N log K) bằng Max-Heap)
     import heapq
     heap = []  # Lưu (-dist, idx) để mô phỏng Max-Heap kích thước K
     for idx, dist in enumerate(total_dists):
         if len(heap) < top_k:
             heapq.heappush(heap, (-dist, idx))
         elif dist < -heap[0][0]:
             heapq.heapreplace(heap, (-dist, idx))
     top_indices = [idx for _, idx in sorted(heap, key=lambda x: -x[0])]
     ```
  3. **Khi dữ liệu mở rộng lên hàng trăm nghìn / hàng triệu ảnh (Trình bày ý tưởng HNSW):**
     - **Hoàn toàn trình bày được ý tưởng HNSW** như hướng mở rộng cho quy mô lớn!
     - **Tóm tắt ý tưởng HNSW (Hierarchical Navigable Small World) trong 2 câu:**
       - Xây dựng **đồ thị láng giềng nhiều tầng** giống cấu trúc *Skip List*: tầng trên cùng thưa (chỉ giữ vài điểm mốc để "nhảy bước dài" đi nhanh về vùng lân cận), càng xuống tầng dưới đồ thị càng dày và chi tiết.
       - Khi tìm kiếm, thuật toán bắt đầu từ điểm vào ở tầng cao nhất, **tìm kiếm tham lam (greedy search)** đến điểm gần query nhất ở tầng đó rồi hạ xuống tầng dưới cho tới tầng đáy (tầng 0) để lấy Top-$K$ — giảm độ phức tạp từ tìm kiếm tuyến tính **$O(N)$** xuống còn xấp xỉ **$O(\log N)$**.

---

## PHẦN 6: CHUẨN HÓA, GHÉP VECTOR, PCA & PHÁT HIỆN OOD

### 6.1. Tại sao cần cả Z-Score VÀ Block L2-Norm?
- **Z-Score ($z_j = \frac{x_j - \mu_j}{\sigma_j}$):** Giải quyết chênh lệch **đơn vị / thang đo giữa từng chiều** (ví dụ `GLCM Contrast ≈ 10` vs `Circularity ≈ 0.5`).
- **Block L2-Norm ($\hat{\mathbf{f}}_k = \frac{\mathbf{f}_k}{\|\mathbf{f}_k\|_2}$, rồi ghép $[\sqrt{w_1}\hat{\mathbf{f}}_1, \dots, \sqrt{w_K}\hat{\mathbf{f}}_K]$):** Giải quyết chênh lệch **số chiều giữa các khối** — nếu không có bước này, `HOG (1764D)` chiếm `95.9%` số chiều sẽ đè bẹp `Shape (4D)` (`0.2%`) và `GLCM (6D)` (`0.3%`).
- **Tại sao nhân $\sqrt{w_k}$?** Vì khi tính Cosine hay bình phương Euclidean, hệ số được bình phương lên $(\sqrt{w_k})^2 = w_k$, đảm bảo mỗi khối đóng góp đúng tỷ trọng thiết kế (`Shape 20% · GLCM 15% · Color 10% · LBP 25% · HOG 30%`) và độ dài tổng $\|\mathbf{f}\|_2 = 1$.

### 6.2. Kết quả thực nghiệm & Đánh đổi PCA (`225D`) vs Full (`1839D`)
- Trên **40 ảnh truy vấn độc lập × 1.200 ảnh DB (23 cấu hình)**:
  - **Nhóm màu thuần (baseline):** `RGB Histogram` = `46.88%–50.99%`; `Hue Histogram` = `63.09%–66.73%` (*HSV hơn RGB `+16%–17%`*).
  - **Đơn/Bán tổ hợp:** `Bộ 1 Core (16D)` = `73.91%`; `Bộ 2A (Core+LBP 75D)` = `81.40%`; `Bộ 2B (Core+HOG 1780D)` = `82.22%`.
  - **Đầy đủ 5 khối không PCA (`1839D`):** `Z-Score thuần` = `78.33%` → `Block L2 Cosine/Euclidean` = `84.33%` (`+6.0%`), `Block L2 Manhattan` đạt mức cao nhất **`86.94%`** (`P@1 = 87.50%`).
  - **Cấu hình vận hành mặc định — `Bộ 2C Full + PCA 95% (225D) · Cosine`:** **`mAP@5 = 82.76%`**, **`P@1 = 80.00%`**, **`P@5 = 71.00%`** — **giảm `87.8%` số chiều** (`1839D → 225D`, tiết kiệm ~8× bộ nhớ) mà vẫn giữ nguyên `P@1 = 80%` và nâng `P@5` từ `69.50%` lên `71.00%`.

### 6.3. Phát hiện loài ngoài CSDL (OOD)
- **Tính ngưỡng `P95` (không hardcode):** Tính khoảng cách từ mỗi ảnh trong 1.200 ảnh DB tới **1 ảnh khác gần nhất bất kỳ trong 1.199 ảnh còn lại** (*Leave-One-Out 1-NN, không lọc theo loài*), lấy phân vị thứ `95` làm ngưỡng `P95`.
- **Kiểm tra kép khi truy vấn:** Tính $r = \max\!\left(\frac{d_{\min}}{\text{P95}_{\text{active}}},\; \frac{d_{\text{core\_raw}}}{\text{P95}_{\text{core\_raw}}}\right)$ và độ đồng thuận `consensus` (tỷ lệ loài chiếm đa số trong Top-5):
  - `r > 1.25` hoặc (`r > 1.0` và `consensus ≤ 40%`) → **`out_of_distribution`** (Loài ngoài CSDL — vẫn trả về 5 lá giống nhất kèm cảnh báo).
  - `r ≤ 0.90` và `consensus > 40%` (`≥ 3/5` ảnh cùng loài) → **`known`** (Khớp tin cậy).
  - Còn lại → **`uncertain`** (Cần kiểm tra).

---

## PHẦN 7: BẢNG TRẢ LỜI NHANH 8 CÂU HỎI XOÁY THƯỜNG GẶP

| Câu hỏi của giảng viên | Trả lời ngắn gọn, trúng đích |
| :--- | :--- |
| **1. Sao biết `Cosine` và `Euclidean` trên Block L2 có điểm giống hệt nhau?** | Vì sau Block L2 ($\sum w_k = 1$), mọi vector đều có chuẩn $\|u\|_2 = \|v\|_2 = 1$, nên $\|u-v\|_2^2 = 2 - 2\cos(u,v)$ — thứ tự xếp hạng Top-K giống nhau tuyệt đối. |
| **2. HOG bị nhạy với phép xoay thì xử lý thế nào?** | Phép dịch & tỷ lệ đã triệt tiêu nhờ cắt sát bounding box `64×64`. Với phép xoay, Block L2 ghìm HOG ở `30%`, dành `70%` cho các khối bất biến xoay (`LBP riu2`, `Shape`, `GLCM 8 hướng`, `HSV`). Không tự xoay theo PCA vì lá tròn/xẻ thùy (*Nho, Dâu tây*) dễ bị đảo trục `90°/180°` và mờ răng cưa. |
| **3. Tại sao `Apple` có `P@5` thấp nhất (`20%`)?** | Vì các chỉ số hình học & kết cấu của `Apple` đều nằm ở vùng trung tính giữa bảng và cùng họ *Rosaceae* với `Cherry` và `Peach` (cùng dáng bầu dục, răng cưa nhỏ mịn). |
| **4. Tại sao `PCA 2D` chỉ giữ `48.97%` phương sai?** | `PCA 2D` **không dùng để tìm kiếm hay OOD**, chỉ dùng vẽ bản đồ tổng quan 1.200 lá (vì mắt người không nhìn được không gian 225D). Tìm kiếm dùng **PCA `225D` giữ $\ge 95\%$ phương sai**. |
| **5. Sao ảnh lá Phong OOD chiếu lên `PCA 2D` vẫn nằm cạnh đám lá xanh?** | Do hiệu ứng "ép bóng" khi chiếu từ `75D → 2D` (mất 51% phương sai trên 73 trục còn lại) và vector sau Block L2 bị kẹp trên mặt cầu bán kính `1`. OOD được tính trong không gian đầy đủ (`225D` + `Core 16D` thô), không nhìn bằng `PCA 2D`. |
| **6. Bước `Morph Close (7×7)` rồi `Morph Open (5×5)` trong Otsu để làm gì?** | `Close` (giãn rồi co) để **vá lỗ đen nhỏ** bên trong phiến lá; `Open` (co rồi giãn) để **xóa đốm trắng nhiễu nhỏ** rải rác ngoài nền. |
| **7. Tại sao `Otsu` có ngưỡng $t^*$ rồi mà vẫn đục lỗ trên lá?** | Vì khi đổi sang ảnh xám ($0.299R + 0.587G + 0.114B$), vùng lá xanh sáng có độ sáng trùng với nền xám nên bị Otsu cắt nhầm sang nền — đó là lý do hệ thống dùng `BiRefNet_lite` làm mặc định. |
| **8. Tại sao lưu SQLite lại cần thêm file `feature_cache.npz`?** | SQLite 3NF dùng để quản trị dữ liệu bền vững, lọc/sắp xếp SQL và CRUD; còn `feature_cache.npz` giữ ma trận NumPy liên tục trên RAM để tính khoảng cách vector hóa cho 1.200 ảnh chỉ trong vài mili-giây (và tự động đồng bộ lại ngay mỗi khi Thêm/Xóa CRUD). |

---

## PHẦN 8: BẢNG TỔNG HỢP CÁC SIÊU THAM SỐ (HYPERPARAMETERS) TRONG CODE

### 8.1. Tiền xử lý & Tách nền (`src/feature_extractor.py`)

| Tham số | Giá trị | Vị trí | Lý do chọn ngắn gọn |
| :--- | :---: | :--- | :--- |
| `STANDARD_IMAGE_SIZE` | **`256`** (`256×256`) | `src/feature_extractor.py:75` | Chuẩn hóa mọi ảnh về cùng kích thước để đặc trưng (chu vi, LBP, GLCM) đồng nhất; đủ nét giữ gân/mép lá mà xử lý nhanh. |
| BiRefNet input resize | **`1024×1024`** | `src/feature_extractor.py:102` | Độ phân giải chuẩn khi huấn luyện của mô hình `BiRefNet_lite`. |
| Gaussian Blur kernel | **`(5, 5)`** | `src/feature_extractor.py:164` | Điểm cân bằng trên ảnh `256×256`: `3×3` khử nhiễu yếu (còn đốm & lỗ), `7×7` làm nhòe răng cưa mép lá; `5×5` là chuẩn khuyến nghị OpenCV cho Otsu. |
| Ngưỡng Saturation (`sat`) | **`25`** (trên `0..255`) | `src/feature_extractor.py:168` | Loại các vùng nền trắng/xám/bóng đổ ít màu (`S ≤ 25`), giữ lại phiến lá có sắc độ. |
| Morphology Close / Open | **`(7, 7)` / `(5, 5)`** (`MORPH_ELLIPSE`) | `src/feature_extractor.py:171–172` | Close `(7,7)` lấp lỗ thủng bên trong lá trước; Open `(5,5)` xóa đốm nhiễu nhỏ ngoài nền mà không ăn mòn cuống lá. |
| Diện tích contour tối thiểu | **`> 100` px** (lọc nhiễu) / **`>= 500` px** (Otsu) | `src/feature_extractor.py:152, 177` | Tránh nhận nhầm đốm bụi/nhiễu nhỏ là chiếc lá. |

### 8.2. Trích xuất Đặc trưng (`src/feature_extractor.py`)

| Nhóm | Tham số | Giá trị | Vị trí | Lý do chọn ngắn gọn |
| :--- | :--- | :---: | :--- | :--- |
| **Màu sắc** | `HUE_BINS` | **`180`** | `src/feature_extractor.py:83` | Khớp 1–1 với dải Hue `0..179` của OpenCV (mỗi bin = $2^\circ$), không gộp mất các tông xanh lục gần nhau giữa các loài lá. |
| **Màu sắc** | `RGB_BINS_PER_CHANNEL` | **`32`** (`32×3 = 96D`) | `src/feature_extractor.py:84` | Chia 256 mức thành 32 bin (mỗi bin rộng 8 mức) để giảm độ thưa và giảm nhạy với biến thiên sáng nhẹ. |
| **GLCM** | `GLCM_LEVELS` | **`32`** | `src/feature_extractor.py:77` | Lượng tử hóa 256 → 32 mức xám để ma trận GLCM `32×32` không quá thưa (`256×256` sẽ cực thưa và chậm). |
| **GLCM** | `GLCM_DISTANCES` | **`[1, 3]`** | `src/feature_extractor.py:78` | Bắt cả kết cấu mịn (bước 1 px) lẫn cấu trúc gân lá thô hơn (bước 3 px). |
| **GLCM** | `GLCM_ANGLES` | **`[0°, 45°, 90°, 135°]`** | `src/feature_extractor.py:79` | Trung bình 4 hướng chính để đặc trưng kết cấu **bất biến hơn với góc xoay**. |
| **LBP** | `LBP_POINTS`, `LBP_RADIUS` | **`P=8, R=1`** (`uniform` → 59 bins) | `src/feature_extractor.py:80–82` | Cấu hình kinh điển của Ojala (8 láng giềng trên vòng tròn bán kính 1 px); `uniform` gom 256 mẫu thành 59 bin chống nhiễu. |
| **HOG** | `HOG_TARGET_SIZE`, `orientations`, `pixels_per_cell`, `cells_per_block` | **`64×64`**, **`9` hướng**, **`(8, 8)`**, **`(2, 2)`** | `src/feature_extractor.py:76, 424–426` | Cấu hình chuẩn Dalal–Triggs; sinh đúng $7\times 7\times 2\times 2\times 9 = \mathbf{1764\text{D}}$ cân bằng chi tiết biên và tốc độ. |

### 8.3. Trọng số khối, PCA, Quy đổi độ tương đồng & OOD

| Tham số | Giá trị | Vị trí | Lý do chọn ngắn gọn |
| :--- | :---: | :--- | :--- |
| `DEFAULT_BLOCK_WEIGHTS` | VD `ext_pca_95`: Shape `0.20`, Texture `0.15`, Color `0.10`, LBP `0.25`, HOG `0.30` | `src/search_engine.py:41–46` | Ưu tiên **hình dạng & biên/kết cấu** (ổn định theo loài), hạ trọng số **màu sắc** (`0.10–0.20`) vì lá cùng loài vẫn có thể úa vàng hoặc lệch màu do ánh sáng. |
| PCA `n_components` | **`0.95`** (giữ 95% phương sai) | `extract_features.py:148` | Nén chiều vector Full 1839D xuống gọn hơn nhiều, lọc bỏ 5% nhiễu chiều thừa mà gần như không giảm độ chính xác. |
| Ngưỡng OOD | **Phân vị `P95`** (95th percentile) | `extract_features.py:73–92` | 95% ảnh hợp lệ trong CSDL có khoảng cách láng giềng gần nhất $\le P_{95}$; ảnh vượt ngưỡng này bị cảnh báo ngoài CSDL (Out-of-Distribution). |
| Hệ số scale `Sim(%)` | Euclidean `/ 1.0`, Manhattan `/ 0.9`, Chi-Square `/ 0.45` | `src/search_engine.py:312, 334` | Chỉ dùng để ánh xạ khoảng cách sang thang điểm `0–100%` dễ đọc trên giao diện, **không làm thay đổi thứ tự xếp hạng Top-K**. |
