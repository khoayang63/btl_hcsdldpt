# BÁO CÁO LẦN 2 — CƠ SỞ DỮ LIỆU ĐA PHƯƠNG TIỆN

**HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG**  
**KHOA CÔNG NGHỆ THÔNG TIN**

- **Đề tài:** Nghiên cứu, xây dựng hệ CSDL và tìm kiếm ảnh lá cây dựa trên nội dung (*Content-Based Leaf Image Retrieval — CBLIR*)
- **Phạm vi báo cáo lần 2:** Yêu cầu 3, Yêu cầu 4 (4a, 4b, 4c) và Yêu cầu 5 (Demo hệ thống)
- **Giảng viên hướng dẫn:** TS. Nguyễn Đình Hóa
- **Nhóm thực hiện:** Nhóm 1 — Lớp 02
  - Dương Đăng Khoa — `B23DCCN441`
  - Ngô Thanh Hải — `B23DCCN273`

---

## MỤC LỤC

1. [PHẦN I (YÊU CẦU 3): TRIỂN KHAI TRÍCH RÚT ĐẶC TRƯNG & XÂY DỰNG HỆ CSDL QUẢN TRỊ ĐẶC TRƯNG](#phần-i-yêu-cầu-3-triển-khai-trích-rút-đặc-trưng--xây-dựng-hệ-csdl-quản-trị-đặc-trưng)
2. [PHẦN II (YÊU CẦU 4): TRIỂN KHAI HỆ THỐNG TÌM KIẾM ẢNH TƯƠNG ĐỒNG TOP-5](#phần-ii-yêu-cầu-4-triển-khai-hệ-thống-tìm-kiếm-ảnh-tương-đồng-top-5)
   - [2.1. Sơ đồ khối, chức năng & dữ liệu vào/ra từng module (Yêu cầu 4a)](#21-sơ-đồ-khối-chức-năng--dữ-liệu-vàora-từng-module-yêu-cầu-4a)
   - [2.2. Minh họa kết quả trung gian của quá trình truy vấn (Yêu cầu 4b)](#22-minh-họa-kết-quả-trung-gian-của-quá-trình-truy-vấn-yêu-cầu-4b)
   - [2.3. Đánh giá các kết quả đã đạt được (Yêu cầu 4c)](#23-đánh-giá-các-kết-quả-đã-đạt-được-yêu-cầu-4c)
3. [PHẦN III (YÊU CẦU 5): DEMO HỆ THỐNG](#phần-iii-yêu-cầu-5-demo-hệ-thống)
4. [PHẦN IV: KẾT LUẬN & HƯỚNG PHÁT TRIỂN](#phần-iv-kết-luận--hướng-phát-triển)

---

# PHẦN I (YÊU CẦU 3): TRIỂN KHAI TRÍCH RÚT ĐẶC TRƯNG & XÂY DỰNG HỆ CSDL QUẢN TRỊ ĐẶC TRƯNG

## 1.1. Công cụ và công nghệ triển khai

Tiếp nối 7 đặc trưng thị giác đã thiết kế tại **Bảng 5 — Báo cáo lần 1** trên tập dữ liệu chuẩn **1.200 ảnh thuộc 8 loài** (`150 ảnh/loài`, `256 × 256 px`, `IR = 1.0`), nhóm triển khai toàn bộ hệ thống bằng **Python** với các thư viện chuẩn mực:

| Thành phần | Công cụ / Thư viện | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **Xử lý ảnh & Hình học** | `OpenCV (cv2)` | Chuẩn hóa ảnh, chuyển đổi không gian màu (`BGR → HSV / RGB / Gray`), lọc nhiễu, phân ngưỡng Otsu, phép hình thái học, tìm đường bao (`contour`) và tính histogram. |
| **Kết cấu & Biên dạng** | `scikit-image (skimage.feature)` | Tính ma trận đồng xuất hiện mức xám `graycomatrix / graycoprops` (GLCM), mẫu nhị phân cục bộ `local_binary_pattern` (Uniform LBP) và biểu đồ hướng gradient `hog`. |
| **Tách nền nâng cao** | `PyTorch + BiRefNet_lite` | Mô hình phân đoạn nền sâu (mặc định) tạo mặt nạ nhị phân sắc nét quanh mép răng cưa lá; tự động dự phòng về `Otsu + Morphology`. |
| **Toán học & Giảm chiều** | `NumPy`, `scikit-learn (PCA)` | Chuẩn hóa Z-Score, cân bằng trọng số khối Block L2-Norm, chiếu giảm chiều PCA (giữ 95% phương sai & trực quan 2D/3D), tính ma trận khoảng cách vector hóa. |
| **Hệ quản trị CSDL** | `SQLite3` + `NumPy (.npz)` | Lưu trữ quan hệ 3NF (Metadata + Vector BLOB/JSON + 17 cột thuộc tính đánh chỉ mục B-Tree) kết hợp cache ma trận trên RAM để truy vấn tức thời. |
| **Web Demo & Trực quan** | `Flask`, `Chart.js`, `KaTeX` | Cung cấp REST API, giao diện truy vấn, quản trị CRUD SQLite, đối chiếu Side-by-Side 4 tầng và biểu đồ đánh giá thực nghiệm. |

---

## 1.2. Tiền xử lý chuẩn hóa kích thước và Phân đoạn tách nền (Segmentation)

Trước khi trích đặc trưng, mọi ảnh đầu vào (cả ảnh nạp vào CSDL lẫn ảnh người dùng tải lên truy vấn) đều đi qua 2 bước bắt buộc nhằm bảo toàn tỷ lệ hình học và loại bỏ hoàn toàn nhiễu từ phông nền.

### 1.2.1. Chuẩn hóa ảnh về khung vuông `256 × 256` bảo toàn tỷ lệ

**Công thức tỷ lệ:** Với ảnh gốc kích thước $W \times H$ và cạnh đích $S = 256$:

$$s = \frac{S}{\max(W, H)}, \qquad W' = \text{round}(W \cdot s), \qquad H' = \text{round}(H \cdot s)$$

Phần còn thiếu của khung $256 \times 256$ được đệm bằng **màu nền trung vị dọc 4 cạnh ảnh** thay vì kéo giãn ảnh trực tiếp (tránh làm méo `Aspect Ratio` và `Circularity`).

**Code triển khai (`src/feature_extractor.py` — `normalize_leaf_image`):**

```python
def normalize_leaf_image(img_bgr, target_size=256):
    h, w = img_bgr.shape[:2]
    if h == target_size and w == target_size:
        return img_bgr.copy()

    scale = target_size / float(max(h, w))
    new_w, new_h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    resized = cv2.resize(img_bgr, (new_w, new_h), interpolation=interp)

    # Lấy màu nền trung vị dọc 4 cạnh ảnh để đệm tự nhiên
    border_pixels = np.concatenate([
        resized[0, :, :], resized[-1, :, :],
        resized[:, 0, :], resized[:, -1, :],
    ], axis=0)
    bg_color = np.median(border_pixels, axis=0).astype(np.uint8)

    canvas = np.empty((target_size, target_size, 3), dtype=np.uint8)
    canvas[:, :] = bg_color
    y_off, x_off = (target_size - new_h) // 2, (target_size - new_w) // 2
    canvas[y_off:y_off + new_h, x_off:x_off + new_w] = resized
    return canvas
```

**Giải thích từng bước hàm `cv2`:**
1. **`cv2.resize(img_bgr, (new_w, new_h), interpolation=interp)`**: Thu phóng ảnh theo đúng hệ số `scale`. Khi thu nhỏ (`scale < 1`) dùng **`cv2.INTER_AREA`** (lấy trung bình vùng pixel, chống răng cưa/aliasing tốt nhất); khi phóng to dùng **`cv2.INTER_LINEAR`** (nội suy song tuyến mượt).
2. **`np.median(border_pixels, axis=0)`**: Lấy giá trị trung vị (median) của các pixel viền ngoài cùng làm màu nền đệm, tránh hiện tượng tạo đường biên giả giữa ảnh gốc và phần đệm.
3. **Đặt ảnh vào chính giữa `canvas`**: Căn giữa theo `x_off, y_off` để phiến lá nằm trọn trung tâm khung `256 × 256`.

### 1.2.2. Phân đoạn tách phiến lá khỏi nền (`Otsu + Morphology` & `BiRefNet_lite`)

Hệ thống triển khai song song **2 phương pháp tách nền** trả về bộ ba `(binary_mask, largest_contour, used_method)`:

#### a) Phương pháp truyền thống `Otsu + Saturation + Morphology` (theo Mục III Báo cáo 1)

**Nguyên lý Otsu:** Tìm ngưỡng xám $t^* \in [0, 255]$ cực đại hóa phương sai giữa 2 lớp nền và vật thể:

$$t^* = \arg\max_{t} \;\omega_0(t)\,\omega_1(t)\,\big(\mu_0(t) - \mu_1(t)\big)^2$$

**Code triển khai (`src/feature_extractor.py` — `_segment_otsu` & `_largest_contour_from_mask`):**

```python
def _largest_contour_from_mask(binary_mask, h, w):
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) > 100:
            clean = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(clean, [largest], -1, 255, thickness=cv2.FILLED)
            return clean, largest
    return None, None

def _segment_otsu(img_bgr):
    h, w = img_bgr.shape[:2]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, otsu_inv = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    sat = hsv[:, :, 1]
    _, sat_mask = cv2.threshold(sat, 25, 255, cv2.THRESH_BINARY)
    combined = cv2.bitwise_and(otsu_inv, sat_mask)

    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel_close)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel_open)
    return _largest_contour_from_mask(cleaned, h, w)
```

**Giải thích từng hàm `cv2` xử lý:**
1. **`cv2.GaussianBlur(gray, (5, 5), 0)`**: Làm mịn ảnh xám bằng bộ lọc Gaussian $5 \times 5$ để khử nhiễu hạt trước khi phân ngưỡng.
2. **`cv2.threshold(..., cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)`**: Tự động tìm ngưỡng tối ưu $t^*$; cờ `BINARY_INV` đảo trắng/đen để lá (tối hơn nền trắng/xám) mang giá trị `255` (trắng) và nền mang `0` (đen).
3. **`cv2.bitwise_and(otsu_inv, sat_mask)`**: Kết hợp thêm điều kiện độ bão hòa màu $S > 25$ để loại các mảng bóng đổ xám (bóng đổ tối nhưng có độ bão hòa $S \approx 0$).
4. **`cv2.morphologyEx(..., MORPH_CLOSE)`** (nhân elip $7 \times 7$) rồi **`MORPH_OPEN`** (nhân elip $5 \times 5$): Phép *đóng* lấp các lỗ thủng nhỏ bên trong mặt lá (đốm sáng/phản quang); phép *mở* gọt bỏ các chấm nhiễu rời rạc ngoài nền.
5. **`cv2.findContours(..., RETR_EXTERNAL, CHAIN_APPROX_SIMPLE)`**: Chỉ trích các đường bao ngoài cùng (`RETR_EXTERNAL`), nén đoạn thẳng dư thừa (`CHAIN_APPROX_SIMPLE`), chọn đúng **1 đường bao có diện tích `cv2.contourArea` lớn nhất** và tô kín bằng `cv2.drawContours(..., thickness=cv2.FILLED)` để bảo đảm tính đơn đối tượng (Single Connected Component).

#### b) Phương pháp nâng cấp mặc định `BiRefNet_lite`

Trong quá trình thực nghiệm trên 1.200 ảnh thực tế, thuật toán Otsu dễ bị lỗi trên các mẫu lá có đốm vàng sáng hoặc nền xám gần độ sáng của lá (tạo mặt nạ bị khuyết hình chữ C làm sai lệch mạnh `Circularity` và `Solidity`). Do đó hệ thống nâng cấp tách nền mặc định bằng mô hình phân đoạn **`ZhengPeng7/BiRefNet_lite`** (suy luận không huấn luyện lại ở kích thước $1024 \times 1024$, lấy xác suất `sigmoid > 0.5` rồi đưa qua `_largest_contour_from_mask`), đồng thời vẫn giữ `Otsu` làm tùy chọn thứ 2 trên Web UI và cơ chế dự phòng (`otsu_fallback`). Toàn bộ 1.200 mặt nạ trong `dataset/masks/` được tạo sẵn bằng `BiRefNet_lite`.

![Hình 1: Kết quả phân đoạn tách nền (Tab 1. Segmentation) hiển thị 4 khung: Ảnh chuẩn hóa 256×256, Binary Mask, Contour xanh lá và Leaf Cutout](./figures/report2/fig01_tab1_segmentation.png)

---

## 1.3. Triển khai trích rút 7 đặc trưng (Công thức, Code & Giải thích từng bước)

Toàn bộ 7 đặc trưng thuộc 3 nhóm (**Màu sắc, Hình dạng, Kết cấu**) được cài đặt tập trung trong `src/feature_extractor.py`, bám sát 100% **Bảng 5 — Báo cáo lần 1**.

### 1.3.1. Nhóm đặc trưng Màu sắc (Color Features)

#### (1) HSV Color Moments — 6 chiều cốt lõi (Bộ 1)

**Công thức toán học:** Trên tập $N$ pixel thuộc vùng lá (`mask > 0`) của từng kênh màu $c \in \{H, S, V\}$ trong không gian HSV ($H \in [0, 180)$, $S, V \in [0, 255]$ theo chuẩn OpenCV):

$$\mu_c = \frac{1}{N}\sum_{i=1}^{N} p_{c,i}, \qquad \sigma_c = \sqrt{\frac{1}{N}\sum_{i=1}^{N} (p_{c,i} - \mu_c)^2}$$

*(Mô-men bậc 3 Skewness $s_c = \text{sign}(m_3)\cdot |m_3|^{1/3}$ với $m_3 = \frac{1}{N}\sum (p_{c,i}-\mu_c)^3$ cũng được tính để hiển thị tham khảo).*

Vector đưa vào Bộ 1 gồm 6 chiều: $f_{\text{Color}} = [\mu_H, \sigma_H, \mu_S, \sigma_S, \mu_V, \sigma_V] \in \mathbb{R}^6$.

**Code triển khai (`extract_color_moments`):**

```python
def extract_color_moments(img_bgr, mask=None):
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    pixels = hsv[mask > 0].astype(np.float32) if (mask is not None and np.count_nonzero(mask) > 0) else hsv.reshape(-1, 3).astype(np.float32)

    h, s, v = pixels[:, 0], pixels[:, 1], pixels[:, 2]
    h_mean, h_std = float(np.mean(h)), float(np.std(h))
    s_mean, s_std = float(np.mean(s)), float(np.std(s))
    v_mean, v_std = float(np.mean(v)), float(np.std(v))

    moments_6d = np.array([h_mean, h_std, s_mean, s_std, v_mean, v_std], dtype=np.float32)
    return moments_6d, detail
```

**Giải thích từng bước:**
1. **`cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)`**: Đổi hệ màu từ BGR sang HSV để tách riêng sắc độ thuần (`H`) khỏi cường độ sáng (`V`).
2. **`hsv[mask > 0]`**: Chỉ lấy đúng các pixel nằm bên trong phiến lá; toàn bộ pixel nền bị loại bỏ hoàn toàn nên màu nền không làm lệch màu trung bình của lá.
3. **`np.mean` / `np.std`**: Tính nhanh kỳ vọng và độ lệch chuẩn trên từng cột `H, S, V` và đóng gói thành mảng `float32` 6 chiều.

---

#### (2) Hue Histogram — 180 chiều & RGB Histogram — 96 chiều

**Công thức chuẩn hóa L1:** Với số pixel rơi vào bin thứ $b$ là $h(b)$ và tổng số bin là $B$:

$$\hat{h}(b) = \frac{h(b)}{\sum_{k=0}^{B-1} h(k)}, \qquad \sum_{b=0}^{B-1} \hat{h}(b) = 1$$

- **Hue Histogram (`180D`)**: Chia kênh Hue thành $B = 180$ bins (mỗi bin ứng với $2^\circ$ trên vòng tròn màu $0^\circ\text{–}360^\circ$).
- **RGB Histogram (`96D`)**: Chia mỗi kênh R, G, B (dải `0–255`) thành $32$ bins (mỗi bin rộng $8$ mức sáng), nối liên tiếp thành $32 \times 3 = 96$ bins (`R1..R32 | G1..G32 | B1..B32`) và chuẩn hóa tổng toàn vector bằng $1.0$.

**Code triển khai (`extract_hue_histogram` & `extract_rgb_histogram_96d`):**

```python
def extract_hue_histogram(img_bgr, mask=None, bins=180):
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0], mask, [bins], [0, bins]).flatten().astype(np.float32)
    total = float(np.sum(hist))
    if total > 0:
        hist /= total
    return hist

def extract_rgb_histogram_96d(img_bgr, mask=None, bins_per_channel=32):
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    parts = []
    for ch in range(3):
        h_ch = cv2.calcHist([rgb], [ch], mask, [bins_per_channel], [0, 256]).flatten().astype(np.float32)
        if np.sum(h_ch) > 0:
            h_ch /= float(np.sum(h_ch))
        parts.append(h_ch)
    combined = np.concatenate(parts, axis=0)
    combined /= float(np.sum(combined))
    return combined.astype(np.float32)
```

**Giải thích hàm `cv2.calcHist`:**
- Tham số `[hsv]` là ảnh đầu vào; `[0]` chỉ định tính trên kênh 0 (kênh Hue); `mask` giới hạn chỉ đếm pixel trong phiến lá; `[180]` là số bin; `[0, 180]` là miền giá trị.
- Phép chia `hist /= total` chuyển số đếm tuyệt đối thành **phân bố xác suất (tổng = 1)**, giúp lá to và lá nhỏ so sánh công bằng với nhau bằng `Chi-Square`, `Histogram Intersection` và `Bhattacharyya`.

---

### 1.3.2. Nhóm đặc trưng Hình dạng & Mép lá (Shape Features)

#### (3) Bộ 4 chỉ số Hình thái học cốt lõi (Bộ 1) + Eccentricity tham khảo

**Công thức toán học:** Gọi $A$ là diện tích phiến lá, $P$ là chu vi đường bao, $A_{\text{hull}}$ là diện tích bao lồi (Convex Hull), $W_b, H_b$ là rộng/cao của hình chữ nhật bao ngoài (Bounding Box), và $a, b$ là bán trục lớn/nhỏ của elip khớp đường bao:

$$\text{Aspect Ratio} = \frac{W_b}{H_b}, \qquad \text{Circularity} = \frac{4\pi A}{P^2}, \qquad \text{Solidity} = \frac{A}{A_{\text{hull}}}, \qquad \text{Extent} = \frac{A}{W_b \cdot H_b}$$

$$\text{Eccentricity (tham khảo)} = \sqrt{1 - \left(\frac{b}{a}\right)^2}$$

**Ý nghĩa trực quan (đối chứng trên 1.200 ảnh trong CSDL SQLite, 150 lá/loài):**
- `Aspect Ratio` ($W_b/H_b$) đạt giá trị trung bình cao ở nhóm lá bầu rộng (*Dâu tây* `0.970`, *Khoai tây* `0.957`, *Nho* `0.951`) và thấp hơn ở nhóm lá thon dài hoặc xẻ không đều (*Đào* `0.853`, *Cà chua* `0.853`). Tuy nhiên do khung bao `cv2.boundingRect` thẳng đứng nhạy với góc đặt lá nghiêng, chỉ số `Eccentricity` (*Đào* `0.884` cao nhất vs *Nho* `0.422` thấp nhất) và `Extent` (*Đào* `0.450` thấp nhất) phản ánh rõ hơn độ thon dài của phiến lá.
- `Circularity` đạt giá trị trung bình cao nhất ở nhóm lá bầu, mép trơn hoặc ít khía (*Khoai tây* `0.678`, *Ớt chuông* `0.659`), giảm mạnh xuống `0.44–0.48` khi lá xẻ thùy sâu (*Cà chua* `0.476`, *Nho* `0.465`) hoặc quá thon dài (*Đào* `0.444`) do chu vi $P$ tăng lớn so với diện tích $A$.
- `Solidity` phát hiện các vết lõm/xẻ thùy sâu (*Cà chua* và *Nho* đồng hạng thấp nhất với `0.852` vì nhiều khe trống giữa đường bao và bao lồi, so với *Khoai tây* `0.945`, *Dâu tây* `0.925` và *Ớt chuông* `0.918`).
- `Extent` đo mức độ phiến lá lấp đầy khung bao chữ nhật (cao nhất ở *Dâu tây* `0.683`, *Khoai tây* `0.647`; thấp nhất ở *Đào* `0.450`).

**Code triển khai (`extract_geometric_morphology`):**

```python
def extract_geometric_morphology(contour):
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    circularity = float(4.0 * np.pi * area / (perimeter * perimeter + 1e-6))

    hull = cv2.convexHull(contour)
    hull_area = float(cv2.contourArea(hull))
    solidity = float(area / (hull_area + 1e-6))

    _, _, bw, bh = cv2.boundingRect(contour)
    aspect_ratio = float(bw / float(bh)) if bh > 0 else 1.0
    extent = float(area / (float(bw * bh) + 1e-6))

    eccentricity = 0.0
    if len(contour) >= 5:
        ellipse = cv2.fitEllipse(contour)
        major, minor = max(ellipse[1]), min(ellipse[1])
        if major > 0:
            ratio = min(minor / major, 1.0)
            eccentricity = float(np.sqrt(max(0.0, 1.0 - ratio * ratio)))

    vec_4d = np.array([aspect_ratio, circularity, solidity, extent], dtype=np.float32)
    return vec_4d, detail
```

**Giải thích từng hàm `cv2`:**
1. **`cv2.contourArea(contour)`**: Tính diện tích $A$ bên trong đa giác đường bao bằng công thức Green.
2. **`cv2.arcLength(contour, True)`**: Tính chu vi $P$ của đường cong khép kín (`closed=True`).
3. **`cv2.convexHull(contour)`**: Tìm đa giác lồi nhỏ nhất bọc kín toàn bộ lá (như sợi dây thun căng quanh mép lá) để tính $A_{\text{hull}}$.
4. **`cv2.boundingRect(contour)`**: Tìm hình chữ nhật thẳng đứng nhỏ nhất bao quanh lá, trả về `(x, y, bw, bh)`.
5. **`cv2.fitEllipse(contour)`**: Khớp hình elip gần nhất bằng bình phương tối thiểu (yêu cầu tối thiểu 5 điểm trên đường bao) để tính `Eccentricity` tham khảo.

---

#### (4) HOG — Histogram of Oriented Gradients (`1764` chiều — Bộ 2B & 2C)

**Công thức toán học:** Tại mỗi pixel $(x, y)$ trên ảnh xám $I$ kích thước $64 \times 64$, tính đạo hàm không gian theo hai trục, độ lớn và góc hướng gradient:

$$G_x(x,y) = I(x+1,y) - I(x-1,y), \qquad G_y(x,y) = I(x,y+1) - I(x,y-1)$$

$$M(x,y) = \sqrt{G_x^2 + G_y^2}, \qquad \theta(x,y) = \arctan\!\left(\frac{G_y}{G_x}\right) \bmod 180^\circ$$

- Ảnh $64 \times 64$ được chia thành $8 \times 8$ ô (**cell** kích thước $8 \times 8$ px); mỗi cell tích lũy độ lớn $M$ vào **9 bins góc** ($0^\circ\text{–}180^\circ$, mỗi bin $20^\circ$).
- Gộp $2 \times 2$ cell thành 1 khối (**block** gồm $4 \times 9 = 36$ giá trị), trượt bước 1 cell thu được $7 \times 7 = 49$ khối.
- Mỗi vector khối $v$ được chuẩn hóa **L2-Hys** (chuẩn L2 rồi cắt ngưỡng $0.2$ chống biên quá chói và chuẩn hóa L2 lại):

$$\hat{v} = \frac{v}{\sqrt{\|v\|_2^2 + \varepsilon^2}}$$

- **Tổng số chiều:** $7 \times 7 \times 2 \times 2 \times 9 = \mathbf{1764}$ **chiều**.

**Code triển khai (`extract_hog_features`):**

```python
def extract_hog_features(gray_img, mask=None, target_size=(64, 64)):
    leaf_only = cv2.bitwise_and(gray_img, gray_img, mask=mask) if (mask is not None and np.count_nonzero(mask) > 50) else gray_img
    resized = cv2.resize(leaf_only, target_size, interpolation=cv2.INTER_AREA)
    feats = hog(
        resized,
        orientations=9,
        pixels_per_cell=(8, 8),
        cells_per_block=(2, 2),
        block_norm="L2-Hys",
    )
    return feats.astype(np.float32)
```

**Giải thích từng bước:**
1. **`cv2.bitwise_and(gray_img, gray_img, mask=mask)`**: Đưa toàn bộ nền về màu đen tuyệt đối (`0`), nhờ đó gradient $M$ chỉ nổi mạnh đúng tại **đường viền mép lá** và **hệ gân chính**, triệt tiêu gradient nhiễu từ phông nền.
2. **`cv2.resize(..., (64, 64), cv2.INTER_AREA)`**: Đưa về đúng kích thước $64 \times 64$ để đảm bảo số chiều cố định `1764D`.
3. **`skimage.feature.hog(...)`**: Tự động thực hiện tính đạo hàm sai phân trung tâm `[-1, 0, 1]`, gán độ lớn gradient vào 9 bin góc rời `[0°–20°), [20°–40°), ..., [160°–180°)` của từng cell, trượt khối $2 \times 2$ và chuẩn hóa `L2-Hys` (chặn trần `0.2` chống viền quá chói rồi chuẩn hóa L2 lại).

---

### 1.3.3. Nhóm đặc trưng Kết cấu & Gân lá (Texture Features)

#### (5) GLCM — Ma trận đồng xuất hiện mức xám (`6` chiều cốt lõi — Bộ 1)

**Công thức toán học:** Ảnh xám vùng lá được lượng tử hóa từ 256 mức về **$G = 32$ mức xám** (`0..31`). Với khoảng cách $d \in \{1, 3\}$ và 4 trục góc đối xứng $\theta \in \{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$ (tương đương xét đủ **8 hướng xung quanh pixel** nhờ `symmetric=True`), phần tử $P(i, j)$ là xác suất xuất hiện cặp pixel lân cận có mức xám $(i, j)$:

$$\text{Contrast} = \sum_{i,j=0}^{G-1} (i - j)^2 P(i,j), \qquad \text{Dissimilarity} = \sum_{i,j=0}^{G-1} |i - j|\,P(i,j)$$

$$\text{Homogeneity} = \sum_{i,j=0}^{G-1} \frac{P(i,j)}{1 + (i - j)^2}, \qquad \text{ASM} = \sum_{i,j=0}^{G-1} P(i,j)^2, \qquad \text{Energy} = \sqrt{\text{ASM}}$$

$$\text{Correlation} = \sum_{i,j=0}^{G-1} \frac{(i - \mu_i)(j - \mu_j)}{\sigma_i \sigma_j}\,P(i,j)$$

**Code triển khai (`extract_glcm_features`):**

```python
def extract_glcm_features(gray_img, mask=None):
    if mask is not None and np.count_nonzero(mask) > 50:
        masked_gray = cv2.bitwise_and(gray_img, gray_img, mask=mask)
        ys, xs = np.where(mask > 0)
        roi = masked_gray[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    else:
        roi = gray_img

    gray_quant = (roi // 8).astype(np.uint8)  # 256 mức -> 32 mức xám (0..31)
    glcm = graycomatrix(
        gray_quant, distances=[1, 3],
        angles=[0.0, np.pi/4, np.pi/2, 3*np.pi/4],
        levels=32, symmetric=True, normed=True,
    )
    props = [float(graycoprops(glcm, p).mean()) for p in
             ("contrast", "dissimilarity", "homogeneity", "ASM", "energy", "correlation")]
    return np.array(props, dtype=np.float32)
```

**Giải thích từng bước:**
1. **Cắt khung bao ROI (`roi = masked_gray[ys.min():ys.max()+1, ...]`)**: Thu gọn vùng tính toán về đúng khung bao lá, giảm tối đa số cặp nền đen `(0, 0)` làm nhiễu chỉ số `Homogeneity` và `ASM`.
2. **`roi // 8`**: Nén 256 mức xám về 32 mức (`GLCM_LEVELS = 32`) để ma trận $32 \times 32$ đủ dày (tránh thưa dữ liệu) và tính nhanh gấp ~64 lần so với $256 \times 256$.
3. **`graycomatrix(..., symmetric=True, normed=True)`**: Tạo tensor kích thước `(32, 32, 2, 4)` gồm **8 ma trận** (`2` khoảng cách × `4` trục đối xứng = đủ 8 hướng trên/dưới/trái/phải/chéo).
4. **`graycoprops(glcm, p).mean()`**: Tính từng chỉ số trên mỗi ma trận rồi lấy trung bình cộng 8 giá trị, giúp vector GLCM 6D **bất biến tốt với góc xoay của lá**. *(Khi trực quan hóa heatmap trên UI, hệ thống loại hàng/cột `0` và áp dụng thang logarit $\ln(1 + 1000\cdot P(i,j))$ + bảng màu `INFERNO` để làm nổi rõ dải gân lá).*

---

#### (6) Uniform LBP — Mẫu nhị phân cục bộ đồng nhất (`59` chiều — Bộ 2A & 2C)

**Công thức toán học:** So sánh mức xám tâm $g_c$ với $P = 8$ láng giềng cách bán kính $R = 1$:

$$\text{LBP}_{8,1}(x_c, y_c) = \sum_{p=0}^{7} s(g_p - g_c)\cdot 2^p, \qquad s(u) = \begin{cases} 1, & u \ge 0 \\ 0, & u < 0 \end{cases}$$

Một mã nhị phân 8-bit được gọi là **đồng nhất (Uniform)** nếu có **tối đa 2 lần chuyển bit** $0 \leftrightarrow 1$ trên vòng tròn 8 bit (tương ứng các cấu trúc cơ bản: đốm, cạnh phẳng, góc, viền gân). Theo định nghĩa gốc không bất biến xoay (`nri_uniform`), có $P(P-1) + 2 = 58$ mẫu đồng nhất cộng `1` bin gom mẫu không đồng nhất $\Rightarrow$ khung vector chuẩn **`59` bins**. Trong triển khai thực tế bằng `skimage.feature.local_binary_pattern(..., method="uniform")`, thư viện áp dụng biến thể **Uniform bất biến xoay (`riu2`)** chỉ sinh đúng **$P + 2 = 10$ mã nguyên (`0..9`)** (bin `0..8` phân loại theo số bit `1`, bin `9` gom toàn bộ mẫu không đồng nhất); vector `59D` lưu trong SQLite chứa toàn bộ phân bố xác suất ở `10` bin đầu (`sum(bin 0..9) = 1.0`, các bin `10..58` bằng `0`).

**Code triển khai (`extract_lbp_features`):**

```python
def extract_lbp_features(gray_img, mask=None, P=8, R=1, method="uniform"):
    lbp_map = local_binary_pattern(gray_img, P=P, R=R, method=method)
    num_bins = P * (P - 1) + 3  # 59 bins
    vals = lbp_map[mask > 0] if (mask is not None and np.count_nonzero(mask) > 0) else lbp_map.flatten()
    hist, _ = np.histogram(vals, bins=num_bins, range=(0, num_bins))
    hist = hist.astype(np.float32)
    if np.sum(hist) > 0:
        hist /= float(np.sum(hist))
    return hist, lbp_map
```

**Giải thích từng bước:**
1. **`local_binary_pattern(gray_img, P=8, R=1, method="uniform")`**: Sinh bản đồ mã kết cấu `lbp_map` gồm 10 mã đồng nhất bất biến xoay (`0..9`) tại từng pixel. Vì chỉ so sánh dấu lớn hơn/nhỏ hơn (`g_p >= g_c`), LBP **bất biến hoàn toàn với sự tăng/giảm độ sáng đơn điệu và góc xoay của lá**.
2. **`lbp_map[mask > 0]` + `np.histogram(..., bins=59)`**: Chỉ thống kê phân bố vi kết cấu trên bề mặt biểu bì lá, chuẩn hóa L1 về tổng `1.0` trên khung 59 chiều.

---

### 1.3.4. Ghép bộ vector, Chuẩn hóa Z-Score, Cân bằng khối Block L2-Norm & Giảm chiều PCA

Từ 7 đặc trưng trên, hệ thống hỗ trợ đầy đủ 6 không gian truy vấn theo Báo cáo:
- **Bộ 1 (`core_16d`, 16D):** `[Color 6D, Shape 4D, GLCM 6D]`
- **Bộ 2A (`ext_lbp_75d`, 75D):** `[Core 16D + Uniform LBP 59D]`
- **Bộ 2B (`ext_hog_1780d`, 1780D):** `[Core 16D + HOG 1764D]`
- **Bộ 2C (`ext_pca_95`, 225D):** Hợp nhất cả 5 khối (`16 + 59 + 1764 = 1839D`) trên không gian cân bằng khối rồi chiếu PCA giữ **95% tổng phương sai** (từ 1.200 ảnh DB, PCA tự động giữ đúng **`225` thành phần chính**).
- **Histogram độc lập:** `Hue Histogram (180D)` và `RGB Histogram (96D)`.

**Vấn đề thực tế & Giải pháp Cân bằng khối (Block L2-Norm):**
Nếu chỉ chuẩn hóa Z-Score thông thường ($z_j = \frac{x_j - \mu_j}{\sigma_j}$) rồi ghép thẳng, riêng khối `HOG (1764D)` chiếm tới **95.9%** tổng số chiều của Bộ 2C (`1764 / 1839`) và **99.1%** của Bộ 2B, làm lu mờ hoàn toàn `Shape (4D)` (`0.2%`) và `GLCM (6D)` (`0.3%`). Do đó hệ thống áp dụng **Block L2-Normalization**:

$$\hat{f}_k = \frac{z_k}{\|z_k\|_2 + \varepsilon}, \qquad f_{\text{weighted}} = \Big[\sqrt{w_1}\,\hat{f}_1,\;\sqrt{w_2}\,\hat{f}_2,\;\dots,\;\sqrt{w_M}\,\hat{f}_M\Big], \qquad \sum_{k=1}^{M} w_k = 1$$

Khi tính tích vô hướng Cosine hoặc bình phương khoảng cách Euclidean giữa hai vector đã cân bằng khối, đóng góp của khối $k$ luôn bằng đúng trọng số $w_k$ bất kể khối đó có `4` chiều hay `1764` chiều:

$$\|f_{\text{weighted}}^{(1)} - f_{\text{weighted}}^{(2)}\|_2^2 = \sum_{k=1}^{M} w_k\,\|\hat{f}_k^{(1)} - \hat{f}_k^{(2)}\|_2^2$$

**Trọng số mặc định tập trung tại `src/search_engine.py` (`DEFAULT_BLOCK_WEIGHTS`):**
- `Bộ 1 (16D)`: Shape `45%` · GLCM `35%` · Color `20%`
- `Bộ 2A (75D)`: LBP `35%` · Shape `30%` · GLCM `20%` · Color `15%`
- `Bộ 2B (1780D)`: HOG `40%` · Shape `25%` · GLCM `20%` · Color `15%`
- `Bộ 2C (Full + PCA 225D)`: HOG `30%` · LBP `25%` · Shape `20%` · GLCM `15%` · Color `10%`

```python
def l2_normalize_block(arr):
    arr = np.asarray(arr, dtype=np.float32)
    if arr.ndim == 1:
        norm = float(np.linalg.norm(arr))
        return arr / norm if norm > 1e-8 else arr
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms < 1e-8] = 1.0
    return arr / norms

def compose_block_weighted(blocks, weights):
    parts = [l2_normalize_block(blocks[k]) * np.sqrt(float(w)) for k, w in weights.items()]
    return np.concatenate(parts, axis=(0 if parts[0].ndim == 1 else 1)).astype(np.float32)
```

---

## 1.4. Thiết kế & Xây dựng Hệ CSDL Quản trị Đặc trưng (SQLite 3NF + Cache NumPy)

Thay vì lưu bảng phẳng Excel dư thừa dữ liệu, nhóm thiết kế CSDL quan hệ chuẩn hóa **3NF** trong **SQLite** (`db/leaf_database.db`, dung lượng `14.57 MB`) gắn chặt với mô hình **Đối tượng Ảnh lá (Leaf Object)** của Mục 1.2.4 Báo cáo 1, kết hợp kho ảnh vật lý `dataset/` và bộ nhớ đệm ma trận chỉ mục `db/feature_cache.npz` (`13.67 MB`).

### 1.4.1. Sơ đồ quan hệ thực thể (ERD)

```mermaid
erDiagram
    SPECIES ||--o{ LEAVES : "has (1:N)"
    LEAVES ||--|| LEAF_FEATURES : "describes (1:1)"

    SPECIES {
        TEXT code PK "Mã 4 ký tự: APPL..TOMA"
        TEXT name_vi "Tên tiếng Việt"
        TEXT name_en "Tên tiếng Anh"
        TEXT scientific_name "Tên khoa học"
        TEXT family "Họ thực vật"
        TEXT leaf_shape "Dạng phiến lá"
        TEXT margin_type "Kiểu mép lá"
        TEXT venation_type "Hệ gân lá"
    }

    LEAVES {
        TEXT leaf_id PK "Khóa chính: LEAF_APPL_0001"
        TEXT new_name "Tên file chuẩn hóa"
        TEXT original_name "Tên file nguồn Roboflow"
        TEXT species_code FK "Tham chiếu SPECIES.code"
        TEXT source "Nguồn dữ liệu"
        INTEGER width_px "256"
        INTEGER height_px "256"
        TEXT file_format "JPEG"
        TEXT image_path "processed/01_Apple/..."
        TEXT mask_path "masks/01_Apple/..."
        TEXT created_at "ISO-8601 UTC"
    }

    LEAF_FEATURES {
        TEXT leaf_id PK,FK "ON DELETE CASCADE"
        TEXT core_16d_json "JSON dễ đọc (16D)"
        TEXT lbp_59d_json "JSON dễ đọc (59D)"
        TEXT hue_hist_180d_json "JSON (180D)"
        TEXT rgb_hist_96d_json "JSON (96D)"
        TEXT hog_stats_json "Thống kê HOG 1764D"
        BLOB core_16d_blob "Float32 nhị phân (64B)"
        BLOB lbp_59d_blob "Float32 nhị phân (236B)"
        BLOB hog_1764d_blob "Float32 nhị phân (7056B)"
        BLOB hue_hist_180d_blob "Float32 nhị phân (720B)"
        BLOB rgb_hist_96d_blob "Float32 nhị phân (384B)"
        REAL pca_x "Tọa độ PCA trục 1"
        REAL pca_y "Tọa độ PCA trục 2"
        REAL pca_z "Tọa độ PCA trục 3"
        REAL core_17_columns "16 cột Bộ 1 + eccentricity"
    }
```

### 1.4.2. Chiến lược lưu trữ đa dạng (Hybrid BLOB + JSON + B-Tree Index)

Mã khởi tạo lược đồ tại `src/database.py` (`init_db`):
- **Tách bảng `species` (3NF):** Loại bỏ việc lặp lại 150 lần tên khoa học, họ thực vật, dạng phiến/mép/gân cho mỗi loài; ràng buộc `PRAGMA foreign_keys = ON` và `ON DELETE CASCADE` bảo đảm tính toàn vẹn tham chiếu khi xóa bản ghi.
- **Lưu song song 3 biểu diễn trong `leaf_features`:**
  1. **5 cột `BLOB` (`float32` nhị phân, ~`8.46 KB/ảnh`):** Nạp thẳng thành mảng NumPy bằng `np.frombuffer(blob, dtype=np.float32)` với tốc độ mili-giây khi xây dựng chỉ mục tìm kiếm.
  2. **5 cột `JSON`:** Cho phép thanh tra trực tiếp từng giá trị vector trong công cụ DB Browser hoặc Modal *Chi tiết* trên Web UI.
  3. **17 cột `REAL` tách rời** (16 chỉ số Bộ 1 + `eccentricity`) + **3 chỉ mục B-Tree**:
     ```sql
     CREATE INDEX IF NOT EXISTS idx_leaves_species ON leaves(species_code);
     CREATE INDEX IF NOT EXISTS idx_features_circ ON leaf_features(circularity);
     CREATE INDEX IF NOT EXISTS idx_features_hue ON leaf_features(color_h_mean);
     ```
     Phục vụ lọc, tìm kiếm và sắp xếp trực tiếp bằng SQL trên giao diện Quản lý CSDL.
- **Đồng bộ tự động với Cache tìm kiếm (`db/feature_cache.npz`):** Script `extract_features.py` nạp trọn vẹn 1.200 ảnh vào SQLite chỉ trong **`25.6 giây`** (`46.9 ảnh/giây`), đồng thời gọi `rebuild_cache_from_db()` để tính Z-Score, ma trận Block L2-Norm, mô hình PCA 2D/3D/95% và ngưỡng P95 OOD. Khi người dùng **Thêm** hoặc **Xóa** ảnh qua Web UI (CRUD), hệ thống tự động gọi lại `rebuild_cache_from_db()` và `engine.reload()` để chỉ mục tìm kiếm luôn đồng bộ tức thời với SQLite.

![Hình 2a: Giao diện Quản trị CSDL SQLite hiển thị thống kê và bảng 1.200 đối tượng ảnh lá](./figures/report2/fig02a_db_table.png)

![Hình 2b: Modal Chi tiết đối tượng lá hiển thị Metadata, bảng 16 đặc trưng cốt lõi và JSON Vector lưu trong SQLite](./figures/report2/fig02b_db_detail_modal.png)

---

# PHẦN II (YÊU CẦU 4): TRIỂN KHAI HỆ THỐNG TÌM KIẾM ẢNH TƯƠNG ĐỒNG TOP-5

## 2.1. Sơ đồ khối, chức năng & dữ liệu vào/ra từng module (Yêu cầu 4a)

### 2.1.1. Sơ đồ khối kiến trúc tổng thể hệ thống CBLIR

Hệ thống gồm **2 luồng xử lý tách biệt**: **Luồng Offline** (xây dựng CSDL & chỉ mục từ 1.200 ảnh) và **Luồng Online** (nhận ảnh mới — cả loài đã có lẫn ngoài CSDL — trích rút, tính độ tương đồng, phát hiện OOD và xếp hạng Top-5).

```mermaid
flowchart TD
    subgraph OFFLINE["LUỒNG OFFLINE — XÂY DỰNG CSDL & CHỈ MỤC"]
        D1["Kho ảnh 1.200 lá (8 loài)<br/>+ Metadata_CSDL_AnhLaCay.json"]
        M1["Khối 1: Tiền xử lý & Tách nền<br/>(normalize 256×256 + BiRefNet_lite/Otsu)"]
        M2["Khối 2: Trích rút 7 Đặc trưng<br/>(Color 6D/180D/96D, Shape 4D/HOG 1764D, Texture GLCM 6D/LBP 59D)"]
        M3["Khối 3: Hệ QTCSDL SQLite 3NF<br/>(species, leaves, leaf_features)"]
        M4["Khối 4: Chuẩn hóa & Lập chỉ mục<br/>(Z-Score, Block L2-Norm, PCA 225D & 3D, Ngưỡng P95 OOD)"]
        C1[("Cache chỉ mục RAM<br/>db/feature_cache.npz")]
        D1 --> M1 --> M2 --> M3 --> M4 --> C1
    end

    subgraph ONLINE["LUỒNG ONLINE — TRUY VẤN ẢNH TƯƠNG ĐỒNG TOP-5"]
        Q1["Ảnh lá đầu vào mới<br/>(Upload / Mẫu kiểm thử / Ảnh DB)<br/>Thuộc 8 loài HOẶC ngoài CSDL"]
        M5["Khối 1 & 2 tái sử dụng:<br/>Chuẩn hóa 256×256 + Tách nền + Trích rút đặc trưng"]
        M6["Khối 5: Bộ máy So khớp & Xếp hạng Top-K<br/>(Áp dụng Z-Score/Block L2/PCA từ Cache + 6 độ đo khoảng cách)"]
        M7["Khối 6: Đánh giá Độ tin cậy & Phát hiện OOD<br/>(So khoảng cách với P95 thực nghiệm + Đồng thuận Top-K)"]
        M8["Khối 7: Trình diễn Web UI & Đối chiếu 4 tầng<br/>(Top-5 giảm dần, Cảnh báo OOD, 6 Tab trung gian, Side-by-Side)"]
        Q1 --> M5 --> M6
        C1 -. "Tham số μ, σ, PCA, Ma trận DB, P95" .-> M6
        M6 --> M7 --> M8
    end
```

### 2.1.2. Bảng đặc tả chức năng và dữ liệu Vào / Ra của từng khối (Module)

| STT | Khối / Module | Tệp mã nguồn | Dữ liệu đầu vào (Input) | Chức năng xử lý chính | Dữ liệu đầu ra (Output) |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Tiền xử lý & Phân đoạn nền** | `src/feature_extractor.py` | Ảnh RGB/BGR kích thước bất kỳ; tùy chọn `birefnet` hoặc `otsu` | Đưa về chuẩn `256 × 256` có đệm nền bảo toàn tỷ lệ; tách phiến lá khỏi phông nền, trích đúng 1 đường bao kín lớn nhất. | Ảnh chuẩn `256×256` (`uint8`), `binary_mask` (`0/255`), `largest_contour`. |
| **2** | **Trích rút đặc trưng nội dung** | `src/feature_extractor.py` | Ảnh `256×256`, `binary_mask`, `contour` | Tính đủ 7 đặc trưng Bảng 5: HSV Moments 6D, Hue 180D, RGB 96D, Morphology 4D, HOG 1764D, GLCM 6D, Uniform LBP 59D. | Dict chứa các vector `float32` (`core_16d`, `lbp_59d`, `hog_1764d`, `hue_180d`, `rgb_96d`) và `lbp_map`. |
| **3** | **Quản trị CSDL SQLite 3NF** | `src/database.py` | Metadata 15 trường + gói vector đặc trưng từ Khối 2 | Lưu trữ bền vững vào 3 bảng `species`, `leaves`, `leaf_features` (BLOB + JSON + 17 cột `REAL`), hỗ trợ truy vấn SQL, lọc, phân trang và CRUD. | Tệp `db/leaf_database.db`, danh sách đối tượng lá, thống kê `IR`. |
| **4** | **Chuẩn hóa, PCA & Lập chỉ mục** | `extract_features.py` | Ma trận đặc trưng toàn bộ $N$ lá lấy từ SQLite | Fit tham số Z-Score ($\mu, \sigma$), lập ma trận Block L2-Norm, huấn luyện PCA 95% (`225D`) & PCA 3D, tính phân vị `P95` Leave-One-Out cho OOD. | Tệp chỉ mục `db/feature_cache.npz` & cập nhật tọa độ `(pca_x, pca_y, pca_z)` vào SQLite. |
| **5** | **Bộ máy So khớp & Xếp hạng** | `src/search_engine.py` | Vector ảnh Query + cấu hình (`feature_set`, `metric`, `weight_mode`, `top_k`) + Cache | Áp dụng cùng phép biến đổi ($\mu, \sigma$, Block L2, PCA) lên Query; tính khoảng cách với toàn bộ $N$ lá bằng 1 trong 6 độ đo; sắp xếp `argsort` tăng dần theo khoảng cách (giảm dần % tương đồng); tính thêm 5 khoảng cách thành phần (`Shape, GLCM, Color, LBP, HOG`). | Danh sách Top-K (mặc định 5 ảnh) xếp giảm dần độ tương đồng + gói 9 ảnh trung gian trực quan. |
| **6** | **Phát hiện loài ngoài CSDL (OOD)** | `src/search_engine.py` (`_assess_ood`) | Khoảng cách Top-1 `d_min`, độ lệch thô `Core 16D`, ngưỡng `P95`, danh sách loài Top-K | So sánh tỷ số $r = \max(d_{\min}/\text{P95}_{\text{active}},\, d_{\text{core\_raw}}/\text{P95}_{\text{core\_raw}})$ và tỷ lệ đồng thuận loài trong Top-K để phân loại `known` / `uncertain` / `out_of_distribution`. | Trạng thái tin cậy, nhãn cảnh báo, giải thích, `confidence_pct`. |
| **7** | **Giao diện Web & REST API** | `app.py`, `templates/`, `static/` | Yêu cầu HTTP (upload ảnh, đổi tham số, đối chiếu, CRUD) | Điều phối REST API (`/api/search`, `/api/compare`, `/api/db/*`, `/api/evaluation`, `/api/wiki`), hiển thị Top-5, 6 tab trung gian và modal đối chiếu Side-by-Side 4 tab. | Giao diện Web tương tác & phản hồi JSON. |

### 2.1.3. Quy trình tính độ tương đồng (6 độ đo) & Cơ chế xử lý loài ngoài CSDL (OOD)

#### a) 6 độ đo khoảng cách & quy đổi về phần trăm tương đồng (`src/search_engine.py`)

Với vector đặc trưng $u, v \in \mathbb{R}^D$ (cho Bộ 1, 2A, 2B, 2C) và biểu đồ chuẩn hóa $H_1, H_2$ (cho Hue 180D, RGB 96D):

| Độ đo | Công thức khoảng cách $d$ | Quy đổi độ tương đồng `Sim (%)` | Phạm vi áp dụng |
| :--- | :--- | :--- | :--- |
| **Cosine** | $d_{\text{cos}} = 1 - \frac{u \cdot v}{\|u\|_2 \|v\|_2}$ | $\text{clip}(\cos\theta \times 100,\; 0,\; 100)$ | Bộ 1, 2A, 2B, 2C |
| **Euclidean (L2)** | $d_{L2} = \|u - v\|_2$ *(hoặc chia $\sqrt{D}$ nếu Z-Score thuần)* | $100 \cdot e^{-d_{L2} / \tau}$ ($\tau = 1.1$ hoặc $1.5$) | Bộ 1, 2A, 2B, 2C |
| **Manhattan (L1)** | $d_{L1} = \sum_k w_k \frac{\|\hat{u}_k - \hat{v}_k\|_1}{\sqrt{d_k}}$ | $100 \cdot e^{-d_{L1} / 0.9}$ | Bộ 1, 2A, 2B, 2C |
| **Chi-Square ($\chi^2$)** | $d_{\chi^2} = \frac{1}{2}\sum_b \frac{(H_1(b) - H_2(b))^2}{H_1(b) + H_2(b) + \varepsilon}$ | $100 \cdot e^{-d_{\chi^2} / 0.45}$ | Hue 180D, RGB 96D |
| **Histogram Intersection** | $d_{\text{int}} = 1 - \sum_b \min(H_1(b), H_2(b))$ | $\sum_b \min(H_1(b), H_2(b)) \times 100$ | Hue 180D, RGB 96D |
| **Bhattacharyya** | $d_B = \sqrt{1 - \sum_b \sqrt{H_1(b) H_2(b)}}$ | $\left(\sum_b \sqrt{H_1(b) H_2(b)}\right) \times 100$ | Hue 180D, RGB 96D |

#### b) Quy trình phát hiện ảnh thuộc loài KHÔNG CÓ trong CSDL (OOD Detection)

Một điểm quan trọng của Yêu cầu 4 là hệ thống phải xử lý tốt **cả lá thuộc 8 loài đã có lẫn lá thuộc loài chưa từng có trong CSDL**:
1. **Hiệu chuẩn ngưỡng thực nghiệm không hardcode (`_compute_nn_p95_thresholds`):** Ở pha Offline, với mỗi ảnh $i$ trong 1.200 ảnh DB, hệ thống tìm khoảng cách đến láng giềng gần nhất $d_{\text{NN}}(i) = \min_{j \ne i} d(i, j)$ (Leave-One-Out) rồi lấy **phân vị thứ 95 (`P95`)** làm bán kính biên của dữ liệu hợp lệ.
2. **Kiểm tra kép tại pha Online (`_assess_ood`):** Tính tỷ số vượt ngưỡng $r = \max\!\left(\frac{d_{\min}}{\text{P95}_{\text{active}}},\; \frac{d_{\text{core\_raw}}}{\text{P95}_{\text{core\_raw}}}\right)$ kết hợp tỷ lệ đồng thuận loài `consensus` trong Top-5:
   - **`out_of_distribution` (Cảnh báo loài ngoài CSDL):** Khi $r > 1.25$ hoặc ($r > 1.0$ và `consensus` $\le 40\%$). Hệ thống hiển thị banner cảnh báo đỏ kèm tỷ lệ vượt ngưỡng $r$, **đồng thời vẫn xuất đủ 5 ảnh có hình thái gần nhất** xếp giảm dần theo độ tương đồng đúng yêu cầu đề bài.
   - **`uncertain` (Cần kiểm tra):** Khi $0.90 < r \le 1.25$ hoặc `consensus` $\le 40\%$.
   - **`known` (Khớp tin cậy):** Khi $r \le 0.90$ và `consensus` $> 40\%$.
   - *(Lưu ý kỹ thuật: Kiểm tra kép thêm độ lệch `Core 16D` thô tránh hiện tượng chuẩn hóa L2 kéo một ảnh ngoại lai màu/hình thái cực dị về trên mặt cầu đơn vị).*

---

## 2.2. Minh họa kết quả trung gian của quá trình truy vấn (Yêu cầu 4b)

Để minh họa đầy đủ cả hai trường hợp của Yêu cầu 4, nhóm trình bày **số liệu trung gian trích xuất trực tiếp từ hệ thống** trên cấu hình tối ưu nhất: **Bộ 2C — Full + PCA (`225D`) [Block L2-Norm] · Cosine · `BiRefNet_lite`**.

### 2.2.1. Trường hợp 1: Ảnh lá thuộc loài ĐÃ CÓ trong CSDL (`Khoai tây — POTA`)

- **Ảnh đầu vào (tập kiểm thử độc lập, không nằm trong 1.200 ảnh DB):** `query_potato_291_JPG.rf.0a237be2abada3f7abf21b8dbb1cd32e.jpg`

#### Bước 1 — Tiền xử lý, Tách nền & Chỉ số hình học cơ bản
- Kích thước chuẩn hóa: `256 × 256 px` · Phương pháp tách nền: **`birefnet`**
- Diện tích phiến lá `Area`: **`36,882.5 px²`** · Chu vi `Perimeter`: **`762.4 px`** · `Eccentricity` (tham khảo): **`0.5583`**

![Hình 3: Kết quả trích rút hình dạng & biên dạng HOG (Tab 2. Shape & HOG) của ảnh truy vấn query_potato_291](./figures/report2/fig03_tab2_shape_hog.png)

#### Bước 2 — Bảng giá trị 16 đặc trưng cốt lõi (Raw → Z-Score) & Thống kê LBP/HOG

| # | Đặc trưng | Nhóm | Giá trị thô (`Raw`) | Trung bình DB ($\mu$) | Độ lệch chuẩn DB ($\sigma$) | Chuẩn hóa `Z-Score` |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | `H Mean` | Color | `52.6290` | `46.6367` | `11.3664` | `+0.5272` |
| 2 | `H Std` | Color | `20.3726` | `11.4013` | `9.7648` | `+0.9187` |
| 3 | `S Mean` | Color | `66.3418` | `115.9213` | `31.4607` | `-1.5759` |
| 4 | `S Std` | Color | `31.6645` | `38.2915` | `10.1158` | `-0.6551` |
| 5 | `V Mean` | Color | `97.9611` | `117.0300` | `23.6156` | `-0.8075` |
| 6 | `V Std` | Color | `23.5714` | `31.1614` | `8.7282` | `-0.8696` |
| 7 | `Aspect Ratio` | Shape | `1.0526` | `0.9124` | `0.1141` | `+1.2292` |
| 8 | `Circularity` | Shape | `0.7975` | `0.5608` | `0.1364` | `+1.7357` |
| 9 | `Solidity` | Shape | `0.9712` | `0.8953` | `0.0672` | `+1.1296` |
| 10 | `Extent` | Shape | `0.6740` | `0.5869` | `0.1105` | `+0.7883` |
| 11 | `GLCM Contrast` | Texture | `5.8592` | `7.1747` | `3.1435` | `-0.4185` |
| 12 | `GLCM Dissimilarity` | Texture | `1.3817` | `1.2384` | `0.4411` | `+0.3250` |
| 13 | `GLCM Homogeneity` | Texture | `0.5972` | `0.6735` | `0.0937` | `-0.8135` |
| 14 | `GLCM ASM` | Texture | `0.0997` | `0.1711` | `0.1010` | `-0.7069` |
| 15 | `GLCM Energy` | Texture | `0.3157` | `0.3990` | `0.1086` | `-0.7678` |
| 16 | `GLCM Correlation` | Texture | `0.9037` | `0.9178` | `0.0334` | `-0.4221` |

- **Nhận xét nhanh:** Lá Khoai tây có dạng trứng rộng, mép trơn nên `Circularity = 0.7975` (`Z = +1.74`) và `Solidity = 0.9712` (`Z = +1.13`) đều cao nổi bật so với trung bình 8 loài; bề mặt nhám lông tơ làm `GLCM Homogeneity` thấp hơn trung bình (`Z = -0.81`).
- **Thống kê mở rộng:**
  - **Uniform LBP (`59D`):** `Entropy = 3.2751`, đỉnh tần suất tại `Bin 9` (`0.1467`).
  - **HOG (`1764D`):** `Mean = 0.1265`, `Std = 0.1085`, `Max = 0.9107`, tổng năng lượng $\sum h_i^2 = 49.0000$ (đúng bằng 49 block chuẩn L2).

![Hình 4a: Kết quả phân tích phổ màu HSV Color Moments, Hue Histogram (180D) và RGB Histogram (96D) tại Tab 3. Color](./figures/report2/fig04a_tab3_color.png)

![Hình 4b: Bản đồ nhiệt ma trận đồng xuất hiện GLCM và biểu đồ phân bố Uniform LBP tại Tab 4. Texture](./figures/report2/fig04b_tab4_texture.png)

![Hình 4c: Bảng đối chiếu 16 đặc trưng cốt lõi từ giá trị thô (Raw) sang chuẩn hóa Z-Score tại Tab 5. Vector 16D](./figures/report2/fig04c_tab5_vector16d.png)

#### Bước 3 — Cân bằng khối Block L2-Norm & Chiếu PCA 225D
5 khối Z-Score được chuẩn hóa L2 từng khối về độ dài đơn vị `1.0`, sau đó nhân $\sqrt{w_k}$ theo trọng số: `HOG 30%` (thay vì `95.9%` nếu để thô) · `LBP 25%` (`3.2%` thô) · `Shape 20%` (`0.2%` thô) · `GLCM 15%` (`0.3%` thô) · `Color 10%` (`0.3%` thô), rồi chiếu qua ma trận PCA đã huấn luyện từ `1839D → 225D`.

#### Bước 4 — Tính toán độ tương đồng, Khoảng cách thành phần & Đánh giá OOD

| Hạng | `Leaf_ID` | Loài cây | `Cosine Dist` (Chính) | `D_Shape` (4D) | `D_GLCM` (6D) | `D_Color` (6D) | `D_LBP` (59D) | `D_HOG` (1764D) | **Tương đồng** |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | `LEAF_POTA_0044` | **Khoai tây (`POTA`)** | **`0.3200`** | `0.1753` | `0.2255` | `0.6200` | `0.0885` | `1.1869` | **`68.00%`** |
| **#2** | `LEAF_POTA_0060` | **Khoai tây (`POTA`)** | **`0.3394`** | `0.6655` | `0.3092` | `0.6979` | `0.0989` | `1.0086` | **`66.06%`** |
| **#3** | `LEAF_POTA_0083` | **Khoai tây (`POTA`)** | **`0.3419`** | `0.9805` | `0.2724` | `0.1830` | `0.0708` | `1.0469` | **`65.81%`** |
| **#4** | `LEAF_POTA_0049` | **Khoai tây (`POTA`)** | **`0.3672`** | `0.4286` | `0.0991` | `0.6277` | `0.1578` | `1.1028` | **`63.28%`** |
| **#5** | `LEAF_POTA_0143` | **Khoai tây (`POTA`)** | **`0.3997`** | `0.4829` | `0.2055` | `0.6271` | `0.1450` | `1.1936` | **`60.03%`** |

*(Ghi chú: 5 khoảng cách thành phần `D_Shape, D_GLCM, D_Color, D_LBP, D_HOG` là khoảng cách Euclidean chuẩn hóa RMSE $\sqrt{\frac{1}{d}\sum(z_1-z_2)^2}$ giúp giải thích mức độ giống/khác khách quan trên từng nhóm).*

- **Kết quả đánh giá độ tin cậy OOD:**
  - `nearest_distance = 0.3200` < ngưỡng nội bộ `P95 = 0.3755` (trung vị `0.2548`, tỷ lệ `0.852×`).
  - Mức đồng thuận Top-5: **`100%` (`5/5` đều là `POTA`)** → Trạng thái: **`known` — Khớp tin cậy với loài trong CSDL**.

![Hình 5: Phân bổ trọng số khối Block L2-Norm và bảng khoảng cách thành phần Top-5 tại Tab 6. Similarity & Distances](./figures/report2/fig05_tab6_similarity.png)

![Hình 6: Modal Đối chiếu Side-by-Side (Tab 1. Tổng quan & Hình học) giữa ảnh truy vấn query_potato_291 và kết quả #1 LEAF_POTA_0044](./figures/report2/fig06_compare_tab1.png)

---

### 2.2.2. Trường hợp 2: Ảnh đầu vào thuộc loài KHÔNG CÓ trong CSDL (Kiểm chứng OOD)

Khi tải lên một ảnh **lá Phong đỏ (*Acer palmatum*)** — loài không tồn tại trong 8 loài đã lưu, mang sắc đỏ thẫm (`H Mean = 167.72`, độ lệch `Z = +10.65σ`) và dáng 7 thùy chân vịt xẻ sâu (`Solidity = 0.4397`, `Z = -6.78σ`; `Circularity = 0.0892`, `Z = -3.46σ`):
- **Khoảng cách đánh giá OOD (kiểm tra kép Core 16D thô):** `nearest_distance = 2.9017` vượt xa ngưỡng nội bộ `P95 = 0.5946` (**tỷ lệ `4.88×`**), `Tin cậy ước lượng = 30%`. Dù khoảng cách trên không gian PCA-Cosine chuẩn hóa L2 vẫn hội tụ về một loài (`100% APPL`), lớp kiểm tra kép `Core 16D` thô đã chặn đứng hiện tượng kéo ngoại lai về mặt cầu đơn vị và phát hiện chính xác loài ngoài CSDL.
- **Phản hồi hệ thống:** Bật banner cảnh báo đỏ **`out_of_distribution — Cảnh báo: Khả năng thuộc loài ngoài CSDL`**, đồng thời **vẫn trả đầy đủ 5 ảnh gần nhất** theo thứ tự giảm dần độ tương đồng:
  1. `LEAF_APPL_0115` (`68.70%`, `Dist 0.3130`)
  2. `LEAF_APPL_0030` (`66.36%`, `Dist 0.3364`)
  3. `LEAF_APPL_0046` (`65.88%`, `Dist 0.3412`)
  4. `LEAF_APPL_0009` (`65.42%`, `Dist 0.3458`)
  5. `LEAF_APPL_0033` (`63.29%`, `Dist 0.3671`)

![Hình 7: Kiểm chứng truy vấn loài ngoài CSDL (lá Phong đỏ Acer palmatum) — Hệ thống bật banner cảnh báo đỏ OOD (tỷ lệ 4.88× ngưỡng P95) và vẫn xuất đủ Top-5 mẫu lá gần nhất](./figures/report2/fig07_ood_maple_leaf.png)

---

## 2.3. Đánh giá các kết quả đã đạt được (Yêu cầu 4c)

### 2.3.1. Kịch bản đánh giá định lượng & Các chỉ số

- **Tập truy vấn kiểm thử:** `40` ảnh truy vấn độc lập (`data/test_queries/`, **8 loài × 5 ảnh/loài**, không trùng với 1.200 ảnh trong SQLite).
- **4 chỉ số đánh giá chuẩn CBIR:**
  - **`P@1`, `P@3`, `P@5` (Precision@K):** Tỷ lệ ảnh đúng loài trong Top-1, Top-3, Top-5 kết quả trả về.
  - **`mAP@5` (Mean Average Precision @ 5):** Đo đồng thời độ chính xác và chất lượng **thứ tự xếp hạng** (thưởng điểm cao hơn khi ảnh đúng nằm ở hạng `#1, #2`):

$$\text{AP@5}(q) = \frac{1}{\min(5, R_q)} \sum_{k=1}^{5} P_q@k \cdot \text{rel}_q(k), \qquad \text{mAP@5} = \frac{1}{|Q|}\sum_{q \in Q} \text{AP@5}(q)$$

### 2.3.2. Kết quả đối sánh toàn diện 13 cấu hình (trích từ `db/evaluation_results.json`)

| STT | Bộ đặc trưng & Chế độ chuẩn hóa | Độ đo | `P@1` | `P@3` | `P@5` | **`mAP@5`** |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| **1** | **Bộ 2C — Full + PCA (`225D`, 95% var) `[Block L2]`** | **Cosine** | **`80.0%`** | **`75.83%`** | **`71.0%`** | **`82.76%`** |
| **2** | **Bộ 2B — Core + HOG (`1780D`) `[Block L2]`** | **Cosine** | `75.0%` | `70.00%` | `66.0%` | **`82.22%`** |
| **3** | Bộ 2B — Core + HOG (`1780D`) `[Block L2]` | Euclidean | `75.0%` | `70.00%` | `66.0%` | `82.22%` |
| **4** | Bộ 2A — Core + LBP (`75D`) `[Z-Score thuần]` | Cosine | `75.0%` | `73.33%` | `72.5%` | `81.40%` |
| **5** | Bộ 2B — Core + HOG (`1780D`) `[Z-Score thuần]` | Cosine | `75.0%` | `70.00%` | `66.0%` | `78.41%` |
| **6** | Bộ 2A — Core + LBP (`75D`) `[Block L2]` | Cosine | `65.0%` | `68.33%` | `66.5%` | `75.25%` |
| **7** | Bộ 2A — Core + LBP (`75D`) `[Block L2]` | Euclidean | `65.0%` | `68.33%` | `66.5%` | `75.25%` |
| **8** | Bộ 1 — Core (`16D`) `[Block L2]` | Cosine | `65.0%` | `65.00%` | `60.5%` | `73.91%` |
| **9** | Bộ 1 — Core (`16D`) `[Block L2]` | Euclidean | `65.0%` | `65.00%` | `60.5%` | `73.91%` |
| **10** | Bộ 1 — Core (`16D`) `[Block L2]` | Manhattan | `62.5%` | `62.50%` | `59.5%` | `72.25%` |
| **11** | Hue Histogram (`180D`) | Chi-Square | `60.0%` | `49.17%` | `44.5%` | `66.73%` |
| **12** | Hue Histogram (`180D`) | Intersection | `52.5%` | `42.50%` | `43.0%` | `63.09%` |
| **13** | RGB Histogram (`96D`) | Chi-Square | `42.5%` | `32.50%` | `34.5%` | `49.45%` |

### 2.3.3. Phân tích sâu các phát hiện thực nghiệm

1. **Chứng minh tính đúng đắn của thiết kế Báo cáo 1 (HSV vượt trội RGB; Đa đặc trưng vượt trội đơn đặc trưng):**
   - `Hue Histogram (180D)` đạt `mAP@5 = 66.73%`, cao hơn **`+17.28%`** so với `RGB Histogram (96D)` (`49.45%`) nhờ tách sắc tố diệp lục khỏi biến thiên ánh sáng.
   - `Bộ 1 Core (16D)` gọn nhẹ đã đạt `73.91%`, còn khi kết hợp đầy đủ 3 nhóm màu sắc + hình dạng + kết cấu (`Bộ 2C Full + PCA 225D`) đạt đỉnh **`mAP@5 = 82.76%`** và **`P@1 = 80.0%`** (vượt `RGB Histogram` tới `+33.31%`).
2. **Hiệu quả rõ rệt của Cân bằng trọng số khối (`Block L2-Norm`):**
   - Với **Bộ 2C (`Full + PCA 95%`)**: So với Z-Score thuần trước nâng cấp (`394D · P@1 = 72.5% · P@5 = 66.0% · mAP@5 = 77.95%`), áp dụng Block L2-Norm giúp tăng **`+4.81% mAP@5`** (`→ 82.76%`), **`+7.5% P@1`** (`→ 80.0%`), **`+5.0% P@5`** (`→ 71.0%`), đồng thời nén gọn số chiều PCA từ **`394D` xuống `225D`** (giảm `87.8%` kích thước so với vector gốc `1839D`) vì PCA không còn bị 1764 chiều HOG áp đảo.
   - Với **Bộ 2B (`Core + HOG 1780D`)**: `mAP@5` tăng **`+3.81%`** (`78.41% → 82.22%`).
   - *Ghi nhận toán học:* Trên vector chuẩn hóa Block L2 có độ dài đơn vị $\|u\|_2 = 1$, $\|u-v\|_2^2 = 2(1 - \cos\theta)$ nên **Cosine và Euclidean cho thứ tự xếp hạng Top-K hoàn toàn tương đương nhau** (khớp 100% số liệu bảng trên).
3. **Lý do giữ nguyên tư thế ảnh chuẩn hóa (không xoay trục chính bằng PCA):**
   - Đối với các loài lá gần tròn hoặc xẻ thùy rộng (*Nho* `Ecc = 0.422`, *Dâu tây* `0.538`, *Ớt chuông* `0.553`), hai bán trục chính chênh lệch nhỏ nên hướng trục chính PCA dễ bị đảo chiều ngẫu nhiên $90^\circ/180^\circ$, đồng thời phép nội suy xoay ảnh làm mờ chi tiết mép răng cưa. Do các đặc trưng `HSV Color`, `GLCM` (trung bình 8 hướng), `Uniform LBP` (bất biến xoay `riu2`), `Circularity` và `Solidity` đã có tính bất biến xoay tốt, hệ thống giữ nguyên ảnh chuẩn hóa sắc nét kết hợp `Block L2-Norm`.

### 2.3.4. Đánh giá chi tiết `P@5` theo từng loài (Cấu hình tốt nhất Bộ 2C — `225D · Cosine`)

| Loài lá cây | Mã | `P@5` | Phân tích nguyên nhân hình thái (kèm số liệu trung bình 1.200 lá DB) |
| :--- | :---: | :---: | :--- |
| **Khoai tây (Potato)** | `POTA` | **`92.0%`** | Dáng trứng rộng (`Circularity = 0.678` `#1`, `Solidity = 0.945` `#1`) kết hợp bề mặt nhám (`GLCM Contrast = 8.29` `#3`, `Homogeneity = 0.607` `#7`) tạo cụm tách biệt rõ trên Shape, GLCM và LBP. |
| **Nho (Grape)** | `GRAP` | **`84.0%`** | Phiến lá xòe rộng xẻ thùy chân vịt (`Eccentricity = 0.422` `#8`, `Solidity = 0.852` đồng hạng thấp nhất, `Circularity = 0.465` `#7`) và độ biến thiên biên mạnh (`HOG Mean = 0.124` `#1`, `GLCM Contrast = 8.48` `#2`). |
| **Ớt chuông (Pepper)** | `PEPP` | **`80.0%`** | Mép lá trơn nguyên (`Entire margin`), đường bao mượt và ổn định (`Circularity = 0.659` `#2`, `Solidity = 0.918 ± 0.040` `#3`). |
| **Anh đào (Cherry)** | `CHER` | **`76.0%`** | Bề mặt bóng mịn và đồng đều màu sắc (`GLCM Homogeneity = 0.747` `#2`, `Correlation = 0.945` `#1`, `LBP Entropy = 3.13` và `H_std = 6.07` thấp nhất 8 loài). |
| **Dâu tây (Strawberry)** | `STRA` | **`76.0%`** | Răng cưa bản rộng và hệ gân phụ nổi cộm rõ rệt nhất 8 loài (`GLCM Contrast = 11.00` `#1`, `Homogeneity = 0.563` `#8`, `HOG Mean = 0.119` `#2`). |
| **Cà chua (Tomato)** | `TOMA` | **`72.0%`** | Lá xẻ thùy sâu phức tạp (`Solidity = 0.852` đồng hạng thấp nhất cùng `GRAP`, `Circularity = 0.476` `#6`, `Aspect Ratio = 0.853` `#8`). |
| **Đào (Peach)** | `PEAC` | **`68.0%`** | Dáng mũi mác rất thuôn dài và bề mặt mịn (`Eccentricity = 0.884` `#1`, `Extent = 0.450` `#8`, `Homogeneity = 0.783` `#1`); tuy nhiên `82.6%` (`90/109`) mẫu lá rất dài trong DB đặt nghiêng làm `boundingRect Aspect Ratio > 0.75`, gây nhầm chủ yếu sang `APPL` (`7/25` kết quả Top-5). |
| **Táo tây (Apple)** | `APPL` | **`20.0%`** | **Điểm nghẽn chính:** Các chỉ số hình học và kết cấu đều nằm ở vùng trung tính giữa bảng (`AR #6`, `Circ #4`, `Solid #5`, `GLCM Cont #6`, `Homog #3`), dẫn tới trùng lặp mạnh nhất với **`Cherry` (`8/25` kết quả Top-5)** và **`Peach` (`6/25` kết quả Top-5)** (cùng họ *Rosaceae*). |

### 2.3.5. Đánh giá hiệu năng thời gian & lưu trữ

- **Thời gian nạp toàn bộ CSDL Offline:** `25.6 giây` cho 1.200 ảnh (`46.9 ảnh/giây`, mặt nạ đã tạo sẵn).
- **Độ trễ truy vấn Online (bao gồm cả trích rút đặc trưng, tìm kiếm Top-5, tính OOD và vẽ 9 ảnh trực quan base64 cho UI):**
  - Với **`Otsu + Morphology`**: **`185.4 ms/query`** (< 0.2 giây).
  - Với **`BiRefNet_lite`** (trên GPU RTX 4060 sau khi nạp model): **`402.0 ms/query`** (~0.4 giây).
- **Dung lượng lưu trữ:** SQLite `db/leaf_database.db` = **`14.57 MB`**; Cache chỉ mục `db/feature_cache.npz` = **`13.67 MB`**; PCA 95% nén vector truy vấn từ `1839D` còn **`225D`** (tiết kiệm **`87.8%`** dung lượng tìm kiếm).

![Hình 8a: Biểu đồ đối sánh Benchmark 13 cấu hình (P@1, P@3, P@5, mAP@5) và biểu đồ P@5 theo 8 loài trên tab Đánh giá & PCA](./figures/report2/fig08a_eval_benchmark.png)

![Hình 8b: Bản đồ phân cụm 1.200 lá trong không gian PCA và đường cong phương sai tích lũy](./figures/report2/fig08b_eval_pca.png)

### 2.3.6. Tổng kết ưu điểm và hạn chế

- **Ưu điểm:** Hệ thống minh bạch hoàn toàn (*Explainable CBIR*), mọi đặc trưng đều giải thích được về mặt thực vật học; độ chính xác cao (`mAP@5 = 82.76%`, `P@1 = 80.0%`); phát hiện tin cậy loài ngoài CSDL (OOD); quản trị CRUD SQLite đồng bộ chỉ mục tức thì; tốc độ truy vấn dưới `0.5 giây`.
- **Hạn chế:** Các loài cùng họ *Rosaceae* có dáng bầu dục trung tính và răng cưa mịn (đặc biệt là `Apple`, `P@5 = 20%`, nhầm chủ yếu sang `Cherry` và `Peach`) khó phân tách chỉ bằng đặc trưng thủ công ở độ phân giải `64×64` của HOG; các lá thuôn dài đặt nghiêng (như `Peach`, nơi `82.6%` mẫu lá rất dài có `boundingRect Aspect Ratio > 0.75`) làm khung bao thẳng đứng `cv2.boundingRect` giảm khả năng phân biệt độ thon dài.

---

# PHẦN III (YÊU CẦU 5): DEMO HỆ THỐNG

## 3.1. Cài đặt, Khởi chạy & Kiểm thử tự động

```powershell
# 1. (Tùy chọn) Tạo lại CSDL SQLite, cache chỉ mục và chạy benchmark 40 truy vấn
.\venv\Scripts\python.exe extract_features.py

# 2. Chạy bộ kiểm thử tích hợp tự động 7 nhóm chức năng (DB, Search, OOD, Compare, CRUD, Eval)
.\venv\Scripts\python.exe test\verify_cblir.py

# 3. Khởi chạy Web Demo Flask tại http://localhost:5000
.\venv\Scripts\python.exe app.py
```

Kết quả kiểm thử tự động (`test/verify_cblir.py`): **ALL 8 VERIFICATION SUITES PASSED** (xác nhận 1.200 ảnh, 8 loài, `IR = 1.0`, 9 cấu hình truy vấn, phát hiện OOD, API đối chiếu 9 ảnh trực quan, thêm/xóa CRUD `1200 → 1201 → 1200`, 13 cấu hình benchmark và Pipeline Debugger 6 bước).

## 3.2. Các phân hệ giao diện Web Demo & Danh mục REST API

Hệ thống Web được xây dựng theo kiến trúc Single-Page App Shell gồm **6 phân hệ điều hướng** (hỗ trợ cả giao diện Sáng / Tối):

| Phân hệ trên Web Demo | API phục vụ (`app.py`) | Chức năng chính khi trình diễn |
| :--- | :--- | :--- |
| **1. Truy vấn & Phân tích** | `POST /api/search`<br/>`POST /api/compare` | Tải ảnh mới (kéo–thả), chọn 1 trong 40 mẫu kiểm thử hoặc chọn từ CSDL; tùy chỉnh Bộ đặc trưng (6 bộ), Độ đo (6 độ đo), Tách nền (`BiRefNet/Otsu`), Trọng số (`Block L2 / Z-Score / Preset / Custom slider`), `Top-K (5/10/15/20)`; xem Top-K, Banner OOD, **6 Tab Kết quả trung gian** và **Modal Đối chiếu Side-by-Side 4 Tab**. |
| **2. Quản trị CSDL** | `GET /api/db/stats`<br/>`GET/POST /api/db/leaves`<br/>`GET/DELETE /api/db/leaves/<id>` | Xem thống kê CSDL, tìm kiếm/lọc theo loài, sắp xếp theo thuộc tính hình thái SQL; mở Modal **Chi tiết** xem Metadata, ảnh, mask, bảng 16D, JSON vector (có nút `Trước / Sau`); **Thêm ảnh lá mới** hoặc **Xóa** với tự động cập nhật chỉ mục tìm kiếm. |
| **3. Pipeline Debugger** | `POST /api/pipeline/init`<br/>`POST /api/pipeline/step` | Gỡ lỗi & chạy **từng bước độc lập (Bước 1 → Bước 6)** theo yêu cầu: chỉ khi nhấn nút mới thực thi bước đó, đo thời gian thực (`ms`), xem trọn bộ **7 ảnh trung gian OpenCV** (Otsu) hoặc **Probability Map** (`BiRefNet_lite`), đổi tham số trực tiếp tại từng bước và profiling thời gian tổng. |
| **4. Đánh giá & PCA** | `GET /api/evaluation` | Biểu đồ đối sánh 13 cấu hình (`P@1, P@3, P@5, mAP@5`), biểu đồ `P@5` theo 8 loài, biểu đồ phân cụm PCA 2D/3D của 1.200 ảnh (hiển thị vị trí ảnh Query vừa tìm) và đường cong phương sai tích lũy PCA. |
| **5. Kiến trúc hệ thống** | Tĩnh (`templates/index.html`) | Trình bày sơ đồ pipeline 2 luồng Offline/Online, lược đồ 3 bảng SQLite và ánh xạ mã nguồn từng module. |
| **6. Wiki** | `GET /api/wiki` | Tra cứu hình thái 8 loài lá kèm ảnh mẫu + 12 công thức toán học hiển thị bằng KaTeX (bấm xem chi tiết từng bước tính). |

## 3.3. Kịch bản trình diễn (Demo Script)

1. **Demo Truy vấn loài ĐÃ CÓ trong CSDL:** Chọn ảnh kiểm thử Khoai tây / Cà chua / Nho → chọn `Bộ 2C (Full + PCA 225D)` + `Cosine` + `Block L2-Norm` → nhấn **Tìm kiếm**. Chỉ rõ Top-5 xếp giảm dần độ tương đồng, banner `Khớp tin cậy`, duyệt qua 6 tab kết quả trung gian và bấm **Đối chiếu** trên kết quả `#1` để xem Modal Side-by-Side 4 tab (`Tổng quan & Hình học`, `Segmentation`, `Color`, `Texture`).
2. **Demo So sánh chế độ Trọng số:** Chuyển từ `Block L2-Norm` sang `Z-Score thuần` (hoặc kéo thanh trượt `Custom`) trên cùng ảnh Cà chua để thấy trực tiếp thay đổi phân bổ trọng số và thứ hạng Top-5.
3. **Demo Truy vấn loài KHÔNG CÓ trong CSDL (OOD):** Tải lên 1 ảnh lá ngoài 8 loài (ví dụ lá Xoài, lá Phong hoặc lá Bàng) → hệ thống bật cảnh báo `Khả năng thuộc loài ngoài CSDL` kèm tỷ lệ vượt ngưỡng `P95` và vẫn hiển thị 5 mẫu lá giống nhất về hình thái.
4. **Demo Quản trị CSDL SQLite (CRUD):** Chuyển sang tab `Quản lý CSDL` → lọc loài, mở **Chi tiết** 1 đối tượng kiểm tra vector JSON → nhấn **+ Thêm ảnh lá vào CSDL** để thấy tổng số ảnh tăng `1200 → 1201` và truy vấn tìm thấy ngay ảnh vừa thêm → sau đó nhấn **Xóa** để khôi phục sạch về `1200`.
5. **Demo Đánh giá & PCA:** Mở tab `Đánh giá & PCA` trình bày bảng 13 cấu hình và bản đồ phân cụm 1.200 lá trong không gian PCA.

![Hình 9: Toàn cảnh giao diện chính Tab Truy vấn & Phân tích hiển thị ảnh truy vấn, banner Khớp tin cậy và Top-5 kết quả xếp giảm dần độ tương đồng](./figures/report2/fig09_search_main_top5.png)

![Hình 10a: Modal Đối chiếu Side-by-Side ở Tab 3. Color (chồng phổ Hue 180D và RGB 96D giữa Query và kết quả #1)](./figures/report2/fig10a_compare_tab3_color.png)

![Hình 10b: Modal Đối chiếu Side-by-Side ở Tab 4. Texture (so sánh bản đồ GLCM Heatmap và phân bố Uniform LBP giữa Query và kết quả #1)](./figures/report2/fig10b_compare_tab4_texture.png)

![Hình 11: Chức năng Thêm ảnh lá mới vào CSDL SQLite (CRUD tự động trích rút đặc trưng và đồng bộ chỉ mục tìm kiếm)](./figures/report2/fig11_db_add_modal.png)

---

# PHẦN IV: KẾT LUẬN & HƯỚNG PHÁT TRIỂN

## 4.1. Tổng kết kết quả đạt được

Báo cáo lần 2 đã hoàn thiện trọn vẹn 3 yêu cầu còn lại của đề tài **CBLIR**:
- **Yêu cầu 3:** Cài đặt đầy đủ và chính xác 7 đặc trưng thị giác (theo Bảng 5 Báo cáo 1) cùng hệ quản trị CSDL quan hệ **SQLite 3NF** (`1.200` đối tượng ảnh lá, `5` loại vector BLOB/JSON, `17` cột thuộc tính, `3` chỉ mục B-Tree) đồng bộ tức thời với chỉ mục tìm kiếm trên RAM.
- **Yêu cầu 4:** Xây dựng hoàn chỉnh hệ thống tìm kiếm ảnh tương đồng Top-5 hỗ trợ 6 không gian đặc trưng × 6 độ đo khoảng cách, nâng cấp **Cân bằng trọng số khối Block L2-Norm** đạt đỉnh **`mAP@5 = 82.76%`**, **`P@1 = 80.0%`**, **`P@5 = 71.0%`** trên 40 truy vấn độc lập; tích hợp cơ chế phát hiện **loài ngoài CSDL (OOD)** bằng ngưỡng thực nghiệm `P95`.
- **Yêu cầu 5:** Hoàn thiện ứng dụng Web Demo trực quan, dễ thao tác, minh họa đầy đủ mọi kết quả trung gian và đối chiếu Side-by-Side 4 tầng.

## 4.2. Hướng phát triển tiếp theo

1. **Cải thiện phân biệt các loài họ *Rosaceae* (`Apple` vs `Cherry/Peach`):** Bổ sung đặc trưng biên răng cưa cục bộ độ phân giải cao (như *Fourier Descriptors* hoặc *Multi-scale Curvature*) và sử dụng khung bao xoay tối thiểu (`cv2.minAreaRect`) thay cho khung bao thẳng đứng để `Aspect Ratio` hoàn toàn bất biến xoay.
2. **Tăng tốc tìm kiếm cho quy mô hàng trăm nghìn ảnh:** Thay thế tìm kiếm tuyến tính (Linear Scan trên ma trận NumPy) bằng chỉ mục láng giềng gần đúng **FAISS (IVF-PQ / HNSW)** khi mở rộng tập dữ liệu vượt mức 100.000 ảnh.
3. **Kết hợp truy vấn đa phương thức:** Cho phép kết hợp lọc theo siêu dữ liệu thực vật học (kiểu mép lá, hệ gân lá trong SQLite) kết hợp xếp hạng tương đồng vector nội dung (Hybrid SQL + Vector Search).
