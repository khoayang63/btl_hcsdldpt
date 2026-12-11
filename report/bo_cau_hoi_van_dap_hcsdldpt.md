# Bộ Câu Hỏi & Câu Trả Lời Vấn Đáp Cuối Kỳ — Dự Án CBLIR (Ảnh Lá Cây)

> **Nguồn tổng hợp:** [CÂU HỎI HÓA CUỐI KỲ D22 REVIEW.pdf](file:///c:/Users/Administrator/Downloads/CÂU%20HỎI%20HÓA%20CUỐI%20KỲ%20D22%20REVIEW.pdf) & [Note hcsdldpt.docx](file:///c:/Users/Administrator/Downloads/Note%20hcsdldpt.docx)  
> **Đối chiếu 100% theo mã nguồn & CSDL thực tế của nhóm:** [app.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/app.py), [feature_extractor.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py), [database.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/database.py), [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py), [extract_features.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/extract_features.py), [leaf_database.db](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/db/leaf_database.db).

---

> [!IMPORTANT]
> **Quy tắc sống còn khi vấn đáp với thầy Nguyễn Đình Hóa (tổng hợp từ cả 2 file review):**
> 1. **Luật 15 giây:** Ngập ngừng hoặc im lặng quá 15 giây sẽ bị chuyển ngay sang thành viên khác. Mỗi câu hỏi bên dưới đều có phần **Trả lời nhanh (15s)** để mở lời ngay lập tức.
> 2. **Thứ tự hỏi 3 vòng (tổng ~10 phút):** Thành viên 1 → **Dữ liệu & Tách nền & Đặc trưng**; Thành viên 2 → **CSDL & Vector lưu trữ**; Thành viên 3 → **Tìm kiếm & Show code**. Tuy nhiên thầy mặc định **mỗi thành viên phải hiểu toàn bộ dự án**.
> 3. **Không tự đào hố:** Thầy không nhớ chi tiết báo cáo — bạn nhắc đến khái niệm/tham số nào thầy sẽ hỏi xoáy ngay vào đó. Chuẩn bị sẵn màn hình mở: thư mục `dataset/processed/` + `dataset/masks/`, DB Browser (hoặc Web UI Tab Quản trị CSDL), và VS Code mở sẵn 4 file code chính.

---

## PHẦN 1: DỮ LIỆU, TÁCH NỀN & CẢM TÍNH PHÂN BIỆT (VÒNG 1)

### Câu 1. Trình bày tổng quan dữ liệu của nhóm: có bao nhiêu ảnh, bao nhiêu loài, lấy ở đâu, định dạng và kích thước thế nào?

- **Trả lời nhanh (15s):**
  Dự án có **1.200 ảnh lá cây** thuộc **8 loài** (mỗi loài đúng **150 ảnh**, tỷ lệ cân bằng tuyệt đối `IR = 1.0`), cùng **40 ảnh kiểm thử độc lập** (8 loài × 5 ảnh) không trùng CSDL. Tất cả ảnh trong CSDL đã chuẩn hóa về cùng kích thước **256 × 256 px**, định dạng **JPEG**, chụp thẳng góc từ trên xuống, **mỗi ảnh đúng 1 chiếc lá duy nhất**.
- **Danh sách 8 loài bắt buộc thuộc lòng (theo bảng `species`):**

| Mã | Tên tiếng Việt | Tên tiếng Anh | Tên khoa học | Họ | Dạng lá & Mép lá đặc trưng |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `APPL` | Táo tây | Apple | *Malus domestica* | Rosaceae | Bầu dục/trứng, mép răng cưa nhỏ mịn |
| `CHER` | Anh đào | Cherry | *Prunus avium* | Rosaceae | Bầu dục thuôn dài, răng cưa kép nhỏ mịn, bề mặt bóng |
| `GRAP` | Nho | Grape | *Vitis vinifera* | Vitaceae | Gốc tim, xẻ thùy chân vịt 3–5 thùy, răng cưa to thô, gân chân vịt |
| `PEAC` | Đào | Peach | *Prunus persica* | Rosaceae | Mũi mác rất thon dài, mép răng cưa nhỏ mịn |
| `PEPP` | Ớt chuông | Pepper | *Capsicum annuum* | Solanaceae | Bầu dục thuôn đỉnh nhọn, **mép trơn nguyên 100%** |
| `POTA` | Khoai tây | Potato | *Solanum tuberosum* | Solanaceae | Trứng rộng/bầu dục, mép trơn hoặc lượn sóng nhẹ, bề mặt nhám lông |
| `STRA` | Dâu tây | Strawberry | *Fragaria × ananassa* | Rosaceae | Trứng ngược/thoi, **răng cưa to thô nhọn**, gân phụ nổi rất rõ |
| `TOMA` | Cà chua | Tomato | *Solanum lycopersicum* | Solanaceae | **Xẻ thùy sâu phức tạp**, khía răng nhọn |

- **Lưu ý khi thầy yêu cầu "Mở dữ liệu ra xem":**
  - **Chỉ mở thư mục đã chuẩn hóa** `dataset/processed/` (kèm `dataset/masks/` nếu thầy hỏi tách nền), **không mở `dataset/raw/`** chưa xử lý để tránh bị bắt bẻ ảnh nền/kích thước.
  - Nếu thầy chỉ đích danh một ảnh bất kỳ (ví dụ `LEAF_APPL_0001.jpg`) và hỏi *"Ảnh này có bao nhiêu vật?"* → Khẳng định luôn: **đúng 1 đối tượng (1 chiếc lá)**, được kiểm soát qua `_largest_contour_from_mask` giữ đúng 1 miền liên thông lớn nhất (Single Connected Component).

---

### Câu 2. Bằng cảm tính (mắt thường), các ảnh lá cây này có điểm gì GIỐNG nhau và KHÁC nhau? Từ đó tại sao chọn các đặc trưng này?

- **Trả lời nhanh (15s):**
  - **Giống nhau:** Đều có màu chủ đạo xanh diệp lục, đơn đối tượng chụp thẳng đứng, nhiều loài cùng họ có dáng bầu dục gần nhau (như Táo – Anh đào – Ớt chuông).
  - **Khác nhau (3 khía cạnh mắt thường phân biệt được):**
    1. **Hình dạng tổng thể & mép lá (mạnh nhất):** Lá thon dài mũi mác (Đào) vs lá trứng rộng (Khoai tây) vs xẻ thùy sâu (Nho, Cà chua); mép trơn (Ớt chuông) vs răng cưa thô to (Dâu tây, Nho) vs răng cưa mịn (Táo, Anh đào).
    2. **Bề mặt & hệ gân lá (kết cấu):** Bề mặt bóng mịn (Anh đào, Đào) vs nhám/gân phụ nổi gồ ghề (Dâu tây, Khoai tây); gân chân vịt (Nho) vs gân lông chim (các loài còn lại).
    3. **Sắc độ màu sắc:** Xanh đậm, xanh vàng nhạt, hay vùng đốm sắc tố trên phiến lá.
  - **Ánh xạ sang 3 nhóm đặc trưng:**
    - Hình dạng & mép lá → **Hình thái học 4D** (`Aspect Ratio, Circularity, Solidity, Extent`) + **HOG 1764D** (bắt hướng cạnh răng cưa).
    - Kết cấu & gân lá → **GLCM 6D** (độ tương phản/đồng nhất gân lá) + **Uniform LBP 59D** (vi kết cấu biểu bì trơn/nhám).
    - Màu sắc → **HSV Color Moments 6D**, **Hue Histogram 180D** (và **RGB Histogram 96D** để đối chứng).

---

### Câu 3. Làm sao biết đâu là lá, đâu là nền? Tại sao bắt buộc phải tách nền? Làm sao đảm bảo thuật toán/thư viện tách nền chạy đúng, không cắt lẹm lá hay dính nền?

- **Trả lời nhanh (15s):**
  Bắt buộc phải tách nền vì nếu không, các đặc trưng màu sắc/kết cấu sẽ bị nhiễu bởi phông nền và không thể tìm đường bao (contour) để tính hình dạng lá. Hệ thống tạo mặt nạ nhị phân (`binary_mask`: lá = 255, nền = 0) bằng 2 phương pháp trong [feature_extractor.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L148-L234): mặc định là **BiRefNet_lite** và dự phòng/tùy chọn là **Otsu + Saturation + Morphology**.
- **Trả lời xoáy: "Sao biết thư viện tách đúng, nhỡ tách sai ra nền hay cắt lẹm vào lá thì sao?"**
  1. **Kiểm chứng trực quan (Visual Inspection):** Toàn bộ 1.200 mặt nạ của CSDL đã được sinh trước, lưu thành file ảnh nhị phân tại `dataset/masks/` và kiểm tra trực quan (có thể mở ngay thư mục `dataset/masks/` hoặc Tab `1. Segmentation` trên Web UI cho thầy xem 4 ảnh: Ảnh gốc 256×256 → Binary Mask → Contour xanh → Leaf Cutout).
  2. **Ràng buộc hậu xử lý hình học trong code** ([_largest_contour_from_mask](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L148-L156)):
     - Chỉ lấy **đường bao ngoài cùng lớn nhất** (`cv2.RETR_EXTERNAL`, chọn `max(contours, key=cv2.contourArea)`) có diện tích `> 100 px²` (và `>= 500 px²` với Otsu) để loại bỏ nhiễu đốm rời rạc ngoài nền.
     - Dùng `cv2.drawContours(..., thickness=cv2.FILLED)` để tô kín các lỗ hổng bên trong phiến lá.
  3. **Tại sao dùng thêm `Saturation > 25` trong Otsu** ([_segment_otsu](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L159-L188)): Vì bóng đổ của lá trên nền xám có độ tối gần giống lá nhưng **độ bão hòa màu $S$ rất thấp (gần 0)**; giao `otsu_inv AND sat_mask` giúp loại sạch bóng đổ; sau đó dùng `MORPH_CLOSE` (nhân elip 7×7) lấp lỗ sáng và `MORPH_OPEN` (nhân elip 5×5) gọt nhiễu rìa.
  4. **Lý do nâng cấp lên BiRefNet_lite:** Thực nghiệm cho thấy Otsu dễ bị khuyết hình chữ C trên lá có đốm vàng sáng hoặc nền xám gần độ sáng lá; `BiRefNet_lite` tách sát mép răng cưa và cuống lá hơn.

---

### Câu 4. Tại sao chọn các con số tham số cố định trong bài toán? (Thầy rất hay hỏi kiểu: "Tại sao 256×256? Tại sao 1764 chiều? Tại sao 180 bin, 96 bin, 32 mức xám, 59 chiều?")

| Tham số | Giá trị trong dự án | Lý do lựa chọn (trả lời dứt khoát) |
| :--- | :--- | :--- |
| **Kích thước ảnh chuẩn** | `256 × 256 px` | Giữ đủ độ sắc nét của răng cưa mép lá và hệ gân phụ (nhỏ hơn như 64×64 làm mờ gân/LBP), nhưng vẫn đủ nhẹ để nạp 1.200 ảnh nhanh và đồng nhất tỷ lệ bằng **đệm màu trung vị 4 cạnh** thay vì kéo giãn méo hình ([normalize_leaf_image](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L116-L145)). |
| **Hue Histogram** | `180` bins | Trong OpenCV (`uint8`), kênh Hue nằm trong dải `[0, 179]` (mỗi đơn vị = 2° trên vòng tròn màu 360°), nên `180` bins khớp 1-1 độ phân giải gốc của kênh Hue không mất mát lượng tử hóa. |
| **RGB Histogram** | `96` bins (`32 × 3`) | Mỗi kênh R, G, B (0–255) chia 32 bins (mỗi bin rộng 8 mức sáng). Nếu để 256×3 = 768 bins thì vector quá thưa (nhiều số 0) và nhạy nhiễu ánh sáng; 32 bins/kênh vừa mịn vừa gọn. |
| **GLCM** | `32` mức xám, $d \in \{1, 3\}$, 4 góc | Ảnh xám 256 mức sẽ tạo ma trận $256 \times 256 = 65.536$ ô quá thưa và chậm. Nén về `32` mức (`roi // 8`) tạo ma trận $32 \times 32 = 1.024$ ô dày đặc, tính nhanh hơn **64 lần**. $d=1$ bắt vi kết cấu mịn, $d=3$ bắt độ nổi gân lá; 4 góc ($0^\circ, 45^\circ, 90^\circ, 135^\circ$) với `symmetric=True` phủ đủ 8 hướng giúp bất biến xoay. |
| **Uniform LBP** | `P = 8, R = 1` (khung `59` bins) | Xét 8 điểm lân cận bán kính 1 pixel xung quanh tâm (lân cận 3×3 cơ bản). Theo lý thuyết Ojala, với $P=8$ có $P(P-1)+2 = 58$ mẫu đồng nhất (tối đa 2 lần chuyển bit 0↔1) + 1 bin không đồng nhất = **59 bins**. *(Xem kỹ Câu 13 về 10 bin `riu2` của `skimage`!)* |
| **HOG** | `64 × 64`, cell `8×8`, block `2×2`, `9` hướng → `1764D` | $64 / 8 = 8 \times 8$ cells. Trượt block $2 \times 2$ bước 1 cell thu được $(8-2+1) \times (8-2+1) = 7 \times 7 = 49$ blocks. Mỗi block có $2 \times 2 \times 9 = 36$ giá trị. Tổng số chiều: **$49 \times 36 = 1.764$**. Ảnh 64×64 vừa giữ hình dáng tổng thể/mép lá vừa tránh bùng nổ số chiều (nếu dùng 256×256 sẽ lên tới >34.000 chiều). |
| **PCA nén chiều** | Giữ `95%` phương sai → `225D` | Giảm **87,8% số chiều** (từ 1.839D xuống 225D, gọn ~8 lần bộ nhớ & tính toán) mà vẫn bảo toàn 95% thông tin phương sai của dữ liệu, giữ nguyên `P@1 = 80.0%` và thậm chí tăng `P@5` từ 69.5% lên 71.0%. |

---

## PHẦN 2: ĐỊNH NGHĨA ĐẶC TRƯNG & BẢN CHẤT TOÁN HỌC ("KHÔNG DÙNG THƯ VIỆN!")

> [!WARNING]
> **Bẫy kinh điển của thầy Hóa:** *"Định nghĩa các đặc trưng đó? Code chạy như thế nào? Em gọi thư viện thì thầy cho thư viện điểm nhé!"*  
> **Cách xử lý:** Luôn nói **bản chất toán học + thuật toán chạy từng bước từ ma trận pixel** trước, rồi mới nói *"để tối ưu tốc độ trên 1.200 ảnh bằng C/Cython bên dưới, em cài đặt bằng hàm `...` của OpenCV/scikit-image"*.

### Câu 5. Trình bày định nghĩa, công thức toán học và cách tự tính (không cần thư viện) của 7 đặc trưng trong dự án?

#### 1. HSV Color Moments (6D cốt lõi) — [extract_color_moments](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L240-L274)
- **Ý nghĩa:** Tóm tắt màu sắc vùng lá bằng trung bình và độ phân tán trên 3 kênh Sắc độ ($H$), Độ bão hòa ($S$), Độ sáng ($V$). Tách màu ($H$) khỏi độ sáng ($V$) nên kháng sáng tốt hơn RGB.
- **Công thức** trên $N$ pixel thuộc lá ($\text{mask} > 0$), với từng kênh $c \in \{H, S, V\}$:
  $$\mu_c = \frac{1}{N} \sum_{i=1}^{N} p_{c,i}, \qquad \sigma_c = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (p_{c,i} - \mu_c)^2}$$
- **Tự tính không dùng thư viện:** Chuyển RGB → HSV từng pixel ($V = \max(R,G,B)$, $S = (V - \min)/V$, $H$ theo góc kênh lớn nhất), duyệt pixel có `mask[y,x] > 0`, cộng dồn tính tổng và tổng bình phương → ra ngay 6 số `[H_mean, H_std, S_mean, S_std, V_mean, V_std]`.

#### 2. Hue Histogram (180D) & RGB Histogram (96D) — [extract_hue_histogram](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L277-L284), [extract_rgb_histogram_96d](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L287-L302)
- **Công thức chuẩn hóa L1:**
  $$h_k = \frac{n_k}{\sum_{j=0}^{B-1} n_j}, \qquad \sum_{k=0}^{B-1} h_k = 1$$
- **Tự tính không dùng thư viện:** Khởi tạo mảng 0 độ dài $B$ (180 cho Hue; 32×3 cho RGB). Duyệt từng pixel trong mask: với Hue tăng `hist[H] += 1`; với RGB tăng `hist[val // 8] += 1`. Cuối cùng chia tất cả phần tử cho tổng số pixel để lá to và lá nhỏ so sánh công bằng (bất biến tỷ lệ diện tích).

#### 3. Hình thái học 4D (+ Eccentricity tham khảo) — [extract_geometric_morphology](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L367-L408)
Gọi $A$ là diện tích lá (số pixel trong đường bao / công thức Shoelace-Green), $P$ là chu vi đường bao (tổng khoảng cách Euclid giữa các điểm biên liên tiếp), $A_{\text{hull}}$ là diện tích bao lồi (Convex Hull — tìm bằng thuật toán Graham Scan / Andrew's Monotone Chain), $W, H$ là rộng/cao khung chữ nhật bao ngoài ($\max x - \min x$, $\max y - \min y$), và $a, b$ là bán trục lớn/nhỏ của elip khớp đường bao:
1. **Aspect Ratio (Tỷ lệ khung bao):** $\text{AR} = \dfrac{W}{H}$ — đo độ rộng/thon của khung bao.
2. **Circularity (Độ tròn / Hệ số đẳng chu vi):** $C = \dfrac{4\pi A}{P^2} \in (0, 1]$ — hình tròn lý tưởng bằng 1; lá xẻ thùy sâu hoặc răng cưa dày làm chu vi $P$ tăng mạnh nên $C$ giảm mạnh (Khoai tây 0.678 vs Đào 0.444, Nho 0.465).
3. **Solidity (Độ đặc lồi / Độ đặc chắc):** $S = \dfrac{A}{A_{\text{hull}}} \in (0, 1]$ — phát hiện vết lõm/xẻ thùy sâu (Nho & Cà chua thấp nhất 0.852 vs Khoai tây 0.945).
4. **Extent (Độ lấp đầy khung bao):** $E = \dfrac{A}{W \cdot H} \in (0, 1]$ — đo tỷ lệ lá chiếm khung chữ nhật (Đào thấp nhất 0.450, Dâu tây cao nhất 0.683).
5. **Eccentricity (Độ lệch tâm — lưu tham khảo):** $e = \sqrt{1 - (b/a)^2} \in [0, 1)$ — tiến gần 0 là hình tròn (Nho 0.422), tiến gần 1 là hình thuôn dài (Đào 0.884).

*(Lưu ý đối chiếu với đoạn cuối `Note hcsdldpt.docx`: Dự án sử dụng trực tiếp **Circularity / Hệ số đẳng chu vi**, **Solidity / Độ đặc chắc**, **Aspect Ratio**, **Extent** và **Eccentricity / Độ lệch tâm**. Còn **Độ kéo dài (Elongation)**, **Tính lồi ngẫu nhiên**, **Độ sâu lõm cực đại**, **Tính dạng thùy Fourier** là các chỉ số hình dạng nâng cao trong lý thuyết — có thể nhắc như hướng phát triển ở Phần III nếu thầy hỏi mở rộng.)*

#### 4. HOG — Histogram of Oriented Gradients (1764D) — [extract_hog_features](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L411-L429)
- **Bản chất toán học (cách tự tính từ ảnh xám 64×64 đã áp mask):**
  1. **Tính đạo hàm không gian (gradient)** tại mỗi pixel $(x, y)$ bằng sai phân trung tâm $[-1, 0, 1]$:
     $$G_x(x,y) = I(x+1,y) - I(x-1,y), \qquad G_y(x,y) = I(x,y+1) - I(x,y-1)$$
  2. **Độ lớn & Góc hướng không dấu** $\theta \in [0^\circ, 180^\circ)$:
     $$M(x,y) = \sqrt{G_x^2 + G_y^2}, \qquad \theta(x,y) = \arctan\!\left(\frac{G_y}{G_x}\right) \bmod 180^\circ$$
  3. **Tích lũy theo Cell (8×8 px):** Chia ảnh thành $8 \times 8$ cells; mỗi cell có 9 bins góc (mỗi bin $20^\circ$), cộng dồn độ lớn $M(x,y)$ vào bin tương ứng.
  4. **Chuẩn hóa theo Block (2×2 cells) bằng L2-Hys:** Trượt cửa sổ 2×2 cells (bước 1 cell → $7 \times 7 = 49$ blocks, mỗi block $4 \times 9 = 36$ phần tử), chia chuẩn L2: $v \leftarrow \dfrac{v}{\sqrt{\|v\|_2^2 + \varepsilon^2}}$, cắt trần mọi phần tử $> 0.2$ (tránh cạnh quá chói lấn át), rồi chuẩn hóa L2 lại lần nữa. Nối 49 blocks thu được **$49 \times 36 = 1.764$ chiều**.

#### 5. GLCM — Gray-Level Co-occurrence Matrix (6D) — [extract_glcm_features](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L309-L340)
- **Bản chất toán học (cách tự tính):**
  1. Cắt ROI khung bao lá đã áp mask, lượng tử hóa ảnh xám từ 256 về $L = 32$ mức (`val // 8`).
  2. Với mỗi khoảng cách $d \in \{1, 3\}$ và 4 góc $\theta \in \{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$, đếm tần suất cặp pixel cách nhau $(\Delta x, \Delta y)$ có mức xám $(i, j)$ (đối xứng hóa $M \leftarrow M + M^T$), rồi chia tổng số cặp để được ma trận xác suất đồng xuất hiện $P(i, j)$ kích thước $32 \times 32$.
  3. Tính 6 chỉ số trên từng ma trận rồi lấy trung bình cộng qua 8 ma trận (2 khoảng cách × 4 góc):
     - **Contrast:** $\sum_{i,j} P(i,j)(i-j)^2$ — độ nổi gân lá (Dâu tây cao nhất 11.00, Đào thấp nhất 4.67).
     - **Dissimilarity:** $\sum_{i,j} P(i,j)|i-j|$ — độ chênh lệch mức xám tuyến tính.
     - **Homogeneity:** $\sum_{i,j} \dfrac{P(i,j)}{1 + (i-j)^2}$ — độ mịn/đồng nhất bề mặt (Đào 0.783, Anh đào 0.747 cao nhất).
     - **ASM:** $\sum_{i,j} P(i,j)^2$ — mức độ trật tự/lặp lại của bề mặt.
     - **Energy:** $\sqrt{\text{ASM}}$ — năng lượng kết cấu.
     - **Correlation:** $\sum_{i,j} P(i,j) \dfrac{(i-\mu_i)(j-\mu_j)}{\sigma_i \sigma_j}$ — độ tương quan tuyến tính dọc hướng gân.

#### 6. Uniform LBP — Local Binary Pattern (59D) — [extract_lbp_features](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L343-L360)
- **Bản chất toán học (cách tự tính):**
  Tại mỗi pixel tâm $g_c$, lấy $P=8$ điểm láng giềng trên đường tròn bán kính $R=1$, so sánh nhị phân:
  $$\text{LBP}_{8,1}(x_c, y_c) = \sum_{p=0}^{7} s(g_p - g_c) \cdot 2^p, \qquad s(u) = \begin{cases} 1 & u \ge 0 \\ 0 & u < 0 \end{cases}$$
  Đếm số lần chuyển bit $0 \leftrightarrow 1$ trên vòng tròn 8 bit ($U$): mẫu có $U \le 2$ là mẫu **đồng nhất (uniform)** (biểu diễn điểm phẳng, cạnh, góc, đầu gân); mẫu $U > 2$ gom vào 1 bin nhiễu. Thống kê histogram trên vùng `mask > 0` và chuẩn hóa L1 về tổng = 1. Do chỉ xét dấu $g_p \ge g_c$, LBP bất biến với sự thay đổi độ sáng đơn điệu.

---

## PHẦN 3: CƠ SỞ DỮ LIỆU, MÔ HÌNH DỮ LIỆU & PHÂN TÍCH VECTOR (VÒNG 2)

### Câu 6. Mô hình cơ sở dữ liệu của nhóm là gì? Cấu trúc bảng và quan hệ liên kết giữa các bảng như thế nào?

- **Trả lời nhanh (15s — tuyệt đối không ngập ngừng!):**
  Hệ thống sử dụng **Mô hình Cơ sở dữ liệu Quan hệ (Relational Data Model)** cài đặt trên **SQLite3** ([leaf_database.db](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/db/leaf_database.db), 14.57 MB), chuẩn hóa đạt **dạng chuẩn 3NF** gồm **3 bảng** liên kết chặt chẽ bằng khóa ngoại (`PRAGMA foreign_keys = ON`):
  1. **`species`** (8 bản ghi — khóa chính `code`): Lưu danh mục loài và đặc điểm sinh học (`name_vi`, `name_en`, `scientific_name`, `family`, `leaf_shape`, `margin_type`, `venation_type`).
  2. **`leaves`** (1.200 bản ghi — khóa chính `leaf_id`, khóa ngoại `species_code` → `species.code`): Lưu siêu dữ liệu đối tượng ảnh lá và đường dẫn tệp ảnh vật lý trên ổ đĩa (`image_path`, `mask_path`, `width_px`, `height_px`, `file_format`, `new_name`, `original_name`, `source`, `created_at`).
  3. **`leaf_features`** (1.200 bản ghi — khóa chính kiêm khóa ngoại `leaf_id` → `leaves.leaf_id`, `ON DELETE CASCADE`): Lưu toàn bộ 5 bộ vector đặc trưng (dạng `BLOB float32` + `JSON`), 3 tọa độ `pca_x/y/z`, và 17 cột số thực `REAL` (16 chỉ số Bộ 1 + `eccentricity`).
- **Quan hệ giữa các bảng:**
  - `species` **1 — N** `leaves` (1 loài có 150 ảnh lá).
  - `leaves` **1 — 1** `leaf_features` (mỗi ảnh lá có đúng 1 bộ vector đặc trưng; xóa 1 dòng ở `leaves` tự động xóa vector ở `leaf_features` nhờ `ON DELETE CASCADE`).
- **Chỉ mục B-Tree đã tạo** ([database.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/database.py#L112-L114)):
  `idx_leaves_species(species_code)`, `idx_features_circ(circularity)`, `idx_features_hue(color_h_mean)`.

---

### Câu 7. Tại sao lại tách thành 3 bảng mà không gộp thành 1 bảng? Tại sao dùng SQLite mà không dùng file CSV, MySQL hay Vector DB (như Qdrant)?

- **Tại sao không gộp thành 1 bảng?**
  1. **Tách `species` khỏi `leaves` (đạt 3NF):** Nếu gộp, tên khoa học, họ thực vật, kiểu mép lá, hệ gân của mỗi loài sẽ bị **lặp lại 150 lần**, gây dư thừa dữ liệu và **dị thường cập nhật (Update Anomaly)** khi sửa thông tin loài.
  2. **Tách `leaf_features` khỏi `leaves` (Vertical Partitioning — phân mảnh dọc):** Bảng `leaves` rất nhẹ (chỉ chứa metadata + đường dẫn) nên khi duyệt danh sách 1.200 ảnh, phân trang, lọc theo loài hay thống kê sẽ không phải đọc qua ~8.5 KB dữ liệu nhị phân BLOB/JSON nặng của mỗi ảnh trong `leaf_features`. Ngoài ra, một ảnh có thể tái trích rút đặc trưng bằng thuật toán khác mà không đụng bảng metadata gốc.
- **Tại sao không dùng file CSV?**
  - CSV là tệp văn bản phẳng: không có khóa chính/khóa ngoại kiểm tra toàn vẹn dữ liệu, không có chỉ mục B-Tree để lọc/sắp xếp SQL (`WHERE circularity > 0.6 ORDER BY color_h_mean`), không hỗ trợ giao dịch an toàn (ACID) khi Thêm/Xóa ảnh trực tiếp trên Web UI, và lưu vector 1.764 chiều dạng text trong CSV sẽ cồng kềnh và đọc chậm hơn nhiều lần so với `BLOB float32`.
- **Tại sao chọn SQLite (thay vì MySQL server hay Qdrant) — có hợp lý với quy mô bài toán không?**
  - **Hoàn toàn hợp lý với quy mô 1.200 ảnh (~15 MB):** SQLite là HQTCSDL quan hệ chuẩn SQL đầy đủ (khóa ngoại, B-Tree index, transaction ACID), nhưng **không cần cài đặt server riêng (serverless)**, đóng gói trọn trong 1 file duy nhất, dễ triển khai demo và sao lưu.
  - Với $N = 1.200$, quét ma trận NumPy trên RAM mất `< 15 ms/query` (chính xác tuyệt đối 100% — Exact Nearest Neighbor), trong khi cài Vector DB phân tán như Qdrant/Milvus (HNSW tìm kiếm xấp xỉ) là dư thừa tài nguyên ở quy mô này và chỉ cần khi mở rộng lên >100.000 ảnh.

---

### Câu 8. Tại sao trong CSDL lại lưu dữ liệu dư thừa / dữ liệu dẫn xuất? (BLOB + JSON + 17 cột REAL + file `feature_cache.npz`?)

> [!TIP]
> Đây là câu hỏi "chém" trực diện rất hay gặp (Thẻ 6 — Nhóm 16: *"tại sao lại lưu dữ liệu dư thừa (dữ liệu dẫn xuất)?"*). Cần trả lời rành mạch theo góc độ **kỹ thuật tối ưu truy vấn CSDL đa phương tiện (Phi chuẩn hóa có kiểm soát — Controlled Denormalization)**.

- **Trả lời nhanh (15s):**
  Nhóm chủ động áp dụng **lưu trữ đa biểu diễn (Hybrid Storage)** để đánh đổi một lượng nhỏ dung lượng đĩa (~14 MB) lấy **tốc độ truy vấn mili-giây** và **khả năng thanh tra trực quan**, cụ thể:
  1. **5 cột `BLOB (float32)` (~8.46 KB/ảnh):** Nạp trực tiếp thành mảng NumPy bằng `np.frombuffer(blob, dtype=np.float32)` mà không tốn chi phí parse chuỗi text.
  2. **5 cột `JSON`:** Cho phép mở DB Browser hoặc Web UI xem trực tiếp giá trị số của từng vector để kiểm chứng (BLOB nhìn bằng mắt chỉ ra ký tự nhị phân).
  3. **17 cột `REAL` tách rời (16 chỉ số Bộ 1 + `eccentricity`):** Phục vụ **đánh chỉ mục B-Tree** và chạy trực tiếp câu lệnh SQL `WHERE / ORDER BY` (ví dụ lọc lá có `circularity > 0.65`) — điều mà cột BLOB không thể đánh index được.
  4. **File `db/feature_cache.npz` (13.67 MB):** Đóng vai trò **Index / Materialized Cache trên RAM** lưu các ma trận đã chuẩn hóa Z-Score, tham số $(\mu, \sigma)$, ma trận chiếu PCA và ngưỡng P95 OOD. Khi người dùng Thêm/Xóa ảnh trong SQLite, hệ thống tự động gọi `rebuild_cache_from_db()` và `engine.reload()` để đảm bảo **đồng bộ 100%, không bao giờ lệch dữ liệu**.
- **Chú ý thêm về thuộc tính trong `leaves`:** Nếu thầy hỏi về cột `original_name`, `source`, `created_at` → giải thích gọn: dùng để **truy xuất nguồn gốc dữ liệu (Data Provenance)** khi ánh xạ ngược từ mã chuẩn `LEAF_APPL_0001.jpg` về tệp gốc ban đầu và ghi nhận thời điểm nạp khi thêm ảnh mới qua CRUD. Không có cột dư thừa như `species_name` trong bảng `leaves` (đã tách chuẩn sang `species`).

---

### Câu 9. Nơi lưu trữ dữ liệu trong máy tổ chức như thế nào? Tại sao không lưu thẳng file ảnh vào trong SQLite?

- **Trả lời nhanh:**
  Hệ thống lưu theo mô hình **Hybrid (tách tệp đa phương tiện nặng ra Hệ thống tệp — File System, lưu đường dẫn + metadata + vector trong SQLite)**:
  - **Ảnh đã chuẩn hóa 256×256:** `dataset/processed/01_Apple/LEAF_APPL_0001.jpg` ... đến `08_Tomato/` (1.200 ảnh).
  - **Mặt nạ nhị phân đã tách nền:** `dataset/masks/01_Apple/LEAF_APPL_0001_mask.png` ... (1.200 mask).
  - **Ảnh kiểm thử độc lập:** `data/test_queries/` (40 ảnh).
  - **CSDL SQLite:** `db/leaf_database.db` (lưu đường dẫn tương đối `image_path`, `mask_path` + metadata + vector).
  - **Cache chỉ mục tìm kiếm:** `db/feature_cache.npz`.
- **Tại sao không nhét file ảnh gốc dạng BLOB vào SQLite?**
  Vì ảnh là tệp nhị phân lớn; nếu nhét vào SQLite sẽ làm phình to trang dữ liệu (B-Tree pages), chậm thao tác quét bảng và khiến Web Server (Flask) không thể phục vụ ảnh tĩnh trực tiếp qua `send_from_directory` hoặc cache trình duyệt hiệu quả.

---

### Câu 10. Các con số trong vector biểu diễn thông tin gì? Số liệu cuối đã chuẩn hóa chưa? Tại sao có số âm hoặc số rất lớn?

- **Trả lời nhanh (15s):**
  Trong SQLite lưu **vector thô (Raw)** để bảo toàn ý nghĩa vật lý gốc; còn khi đưa vào so khớp tìm kiếm, hệ thống luôn chuẩn hóa bằng **Z-Score** rồi áp dụng **Cân bằng khối Block L2-Norm** (và chiếu **PCA 225D** với Bộ 2C).
- **Ý nghĩa từng vị trí trong Bộ 1 — Core 16D** (ví dụ thực tế của `LEAF_APPL_0001`):
  - **Vị trí `0..5` (Color HSV — 6D):** `H_mean=61.59`, `H_std=18.98`, `S_mean=51.43`, `S_std=22.45`, `V_mean=113.87`, `V_std=21.55`.
    *(Giải đáp câu thầy hay hỏi: "Sao Color Moment lại to đùng ~113 thế kia?" → Vì OpenCV lưu `S` và `V` trong thang `[0, 255]` và `H` trong `[0, 179]`. Đó chính là lý do bắt buộc phải **chuẩn hóa Z-Score** trước khi tính khoảng cách, nếu không các chiều Color có thang 0–255 sẽ đè bẹp hoàn toàn Shape có thang 0–1!)*
  - **Vị trí `6..9` (Shape — 4D):** `Aspect Ratio=0.656`, `Circularity=0.701`, `Solidity=0.952`, `Extent=0.647` (miền giá trị gọn quanh `[0, 1]`).
  - **Vị trí `10..15` (Texture GLCM — 6D):** `Contrast=5.133`, `Dissimilarity=0.844`, `Homogeneity=0.744`, `ASM=0.123`, `Energy=0.351`, `Correlation=0.939`.
- **Tại sao có giá trị ÂM trong vector chuẩn hóa / vector PCA?**
  - **Vector thô (Raw):** Tất cả đặc trưng (`core_raw`, `lbp_raw`, `hog_raw`, `hue_hist`, `rgb_hist`) đều **không âm ($\ge 0$)** (chỉ duy nhất `GLCM Correlation` về lý thuyết có thể nằm trong `[-1, 1]`, nhưng trên lá thực tế đều dương ~0.9).
  - **Vector chuẩn hóa Z-Score (`core_norm`, `lbp_norm`, `hog_norm`):** Tính theo $z = \dfrac{x - \mu}{\sigma}$, nên mọi ảnh có đặc trưng **nhỏ hơn trung bình toàn CSDL** ($\mu$) đều mang **giá trị âm** (ví dụ `z = -1.58` nghĩa là thấp hơn trung bình 1.58 độ lệch chuẩn).
  - **Vector PCA 225D (`ext_pca_95`):** Là tọa độ chiếu trên các trục thành phần chính sau khi trừ tâm dữ liệu (`mean-centered`), nên giá trị phân bố đối xứng âm và dương (miền thực tế `[-0.85, +0.81]`).

---

### Câu 11. Vector có bị thưa (nhiều số 0) không? Nếu bị thưa thì có làm sai lệch độ đo (metric) không?

> [!CAUTION]
> **Câu hỏi cực hay từ `Note hcsdldpt.docx`!** Dưới đây là **số liệu đo thực tế từ `db/feature_cache.npz`** của chính dự án bạn để trả lời không thể bắt bẻ:

| Vector | Kích thước | Tỷ lệ số 0 thực tế | Miền giá trị | Giải thích sắc bén khi thầy hỏi |
| :--- | :---: | :---: | :---: | :--- |
| **`core_raw` / `core_norm`** | `16D` | **0.0%** | Raw `[0.03, 218.4]` / Z `[-9.17, 7.06]` | **Hoàn toàn dày đặc (dense)**, không có bất kỳ phần tử 0 nào. |
| **`ext_pca_95` (Mặc định)** | `225D` | **0.0%** | `[-0.85, +0.81]` | **Hoàn toàn dày đặc (0% số 0)** và miền giá trị cực kỳ ổn định quanh `[-0.85, 0.81]` → **Cosine / Euclidean hoạt động cực chính xác.** |
| **`rgb_hist`** | `96D` | `21.5%` | `[0, 0.154]` | Rất ít thưa, phân bố đều. |
| **`hog_raw` → `hog_norm`** | `1764D` | `30.9%` → **0.0%** | Raw `[0, 1]` | Các ô 0 nằm ở góc nền đen ngoài phiến lá sau khi áp mask. Khi qua Z-Score (`hog_norm`) và chiếu PCA 225D, các chiều nền cố định bị nén gọn (phương sai $\approx 0$). |
| **`hue_hist`** | `180D` | `59.9%` | `[0, 0.439]` | **Bản chất sinh học bắt buộc:** Lá cây tập trung sắc xanh lục/vàng (Hue ~25–85), hầu như không có sắc tím/xanh dương/đỏ nên các bin màu khác bằng 0. Do đó hệ thống **KHÔNG dùng Euclidean** cho Hue Histogram mà dùng **Chi-Square ($\chi^2$), Histogram Intersection và Bhattacharyya** — các độ đo chuyên trị phân bố xác suất có bin 0 (Chi-Square chia $H_1+H_2+\varepsilon$ bỏ qua cặp 0-0). |
| **`lbp_raw` (`59D`)** | `59D` | `83.1%` *(chỉ 10 bin 0..9 khác 0)* | `[0, 0.416]` | **Điểm kỹ thuật cần chủ động giải thích rõ nếu thầy mở JSON LBP:** Hàm `skimage.feature.local_binary_pattern(..., method="uniform")` cài đặt biến thể Uniform bất biến xoay (`riu2`) chỉ sinh đúng **10 mã nguyên (0..9)** (bin 0..8 theo số bit 1, bin 9 gom mẫu non-uniform), nên 100% xác suất nằm ở 10 bin đầu (`sum = 1.0`), các bin 10..58 bằng 0. Trong tính toán, vì độ lệch chuẩn `std` của bin 10..58 bằng 0 (`std[std < 1e-6] = 1.0`), sau Z-Score chúng bằng **0 cố định ở mọi ảnh** → đóng góp **0** vào tích vô hướng Cosine, chuẩn L2, hay khoảng cách Euclidean/Manhattan, **hoàn toàn không làm sai lệch metric**! |

---

## PHẦN 4: LUỒNG TÌM KIẾM, CÔNG THỨC TƯƠNG ĐỒNG & SHOW CODE (VÒNG 3)

### Câu 12. File hệ thống hoạt động ra sao? Hãy chỉ chính xác từng dòng code cho toàn bộ luồng tìm kiếm (từ nhận ảnh Input → trích đặc trưng → load DB → so sánh → sắp xếp → trả Top-5)?

> [!TIP]
> Mở sẵn 4 tab trong VS Code theo đúng thứ tự dưới đây. Khi thầy chỉ hỏi *"Dòng nào load DB? Dòng nào tính công thức tương đồng?"*, bấm `Ctrl + G` nhảy thẳng tới đúng dòng trong vòng 3 giây!

| Bước trong luồng Online | File mã nguồn | Hàm & Dòng code chính xác | Giải thích ngắn gọn |
| :--- | :--- | :--- | :--- |
| **1. Nhận Input (Upload / Sample / DB)** | [app.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/app.py#L125-L176) | `api_search()` — **dòng 125–176** | Nhận ảnh qua `request.files["query_image"]` (lưu tạm vào `static/uploads/query_upload.png`), đọc `feature_set`, `metric`, `seg_method`, `weight_mode`, `top_k=5`, gọi `engine.search(...)`. |
| **2. Tiền xử lý & Tách nền** | [feature_extractor.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L436-L462) | `extract_leaf_features()` — **dòng 453–462** | `cv2.imread` → `normalize_leaf_image` (**dòng 116–145**) chuẩn hóa 256×256 → `segment_leaf` (**dòng 190–233**) tách nền trả `(mask, contour)`. |
| **3. Trích rút 7 đặc trưng** | [feature_extractor.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/feature_extractor.py#L464-L476) | `extract_leaf_features()` — **dòng 464–476** | Gọi tuần tự: `extract_color_moments` (6D), `extract_hue_histogram` (180D), `extract_rgb_histogram_96d` (96D), `extract_geometric_morphology` (4D), `extract_hog_features` (1764D), `extract_glcm_features` (6D), `extract_lbp_features` (59D) và ghép `core_16d`, `ext_lbp_75d`, `ext_hog_1780d`. |
| **4. Load CSDL & Cache vector** | [database.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/database.py#L217-L250) & [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L339-L398) | `get_all_feature_matrices()` (**dòng 217–250**) → `LeafSearchEngine.reload()` (**dòng 343–398**) | Pha Offline đọc SQLite (`JOIN leaves, species, leaf_features`), chuyển BLOB → NumPy bằng `np.frombuffer`, tính Z-Score + PCA + P95 lưu `db/feature_cache.npz` ([rebuild_cache_from_db](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/extract_features.py#L107-L206)). Khi khởi động Flask, `LeafSearchEngine.reload()` nạp toàn bộ ma trận lên RAM bằng `np.load`. |
| **5. Chuẩn hóa & Chiếu Query** | [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L400-L424) | `_normalize_query()` — **dòng 400–424** | Áp đúng tham số $(\mu, \sigma)$ của DB lên ảnh query (`(x - mean) / std`), cân bằng khối `compose_block_weighted` (**dòng 141–152**), và chiếu PCA 225D: `(ext_full_bal - pca_95_mean) @ pca_95_components.T`. |
| **6. Tính khoảng cách & % tương đồng** | [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L278-L336) | `_compute_vector_distances()` (**dòng 278–301**), `_compute_block_manhattan()` (**dòng 304–313**), `_compute_histogram_distances()` (**dòng 316–335**) | Tính vector hóa khoảng cách giữa Query và toàn bộ 1.200 ảnh DB cùng lúc theo 1 trong 6 độ đo và quy đổi về thang `[0%, 100%]`. |
| **7. Sắp xếp & Lấy Top-5** | [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L605-L627) | `search_from_extracted()` — **dòng 605–627** | `top_indices = np.argsort(total_dists)[:top_k]` lấy 5 chỉ số có khoảng cách nhỏ nhất (tương đồng cao nhất giảm dần) và gắn thông tin loài + 5 khoảng cách thành phần. |
| **8. Kiểm tra loài ngoài CSDL (OOD)** | [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L458-L531) | `_assess_ood()` — **dòng 458–531** | So sánh khoảng cách Top-1 và khoảng cách thô `Core 16D` với ngưỡng thực nghiệm **P95** + mức đồng thuận Top-5 để gắn cờ `known` / `uncertain` / `out_of_distribution`. |

---

### Câu 13. So sánh 2 ảnh / 2 vector bằng những độ đo nào? Công thức tính khoảng cách và quy đổi phần trăm tương đồng ra sao?

Hệ thống cài đặt **6 độ đo** trong [search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L278-L335):

| Độ đo | Công thức khoảng cách $d(u, v)$ | Quy đổi `%` tương đồng $\text{Sim}$ | Áp dụng cho |
| :--- | :--- | :--- | :--- |
| **Cosine** | $d_{\cos} = 1 - \dfrac{u \cdot v}{\|u\|_2 \|v\|_2}$ | $\text{clip}(\cos\theta \times 100,\ 0,\ 100)$ | Bộ 1, 2A, 2B, 2C |
| **Euclidean (L2)** | $d_{L2} = \|u - v\|_2$ *(hoặc chia $\sqrt{D}$ nếu Z-Score thuần)* | $100 \cdot e^{-d_{L2}/\tau}$ ($\tau = 1.1$ hoặc $1.5$) | Bộ 1, 2A, 2B, 2C |
| **Manhattan (L1)** | $d_{L1} = \sum_k w_k \dfrac{\|u_k - v_k\|_1}{\sqrt{d_k}}$ *(Block L1)* hoặc $\dfrac{\|u-v\|_1}{D}$ | $100 \cdot e^{-d_{L1}/0.9}$ *(hoặc $/1.2$)* | Bộ 1, 2A, 2B, 2C |
| **Chi-Square ($\chi^2$)** | $d_{\chi^2} = \dfrac{1}{2} \sum_b \dfrac{(H_1(b) - H_2(b))^2}{H_1(b) + H_2(b) + \varepsilon}$ | $100 \cdot e^{-d_{\chi^2}/0.45}$ | Hue 180D, RGB 96D |
| **Histogram Intersection** | $d_{\text{int}} = 1 - \sum_b \min(H_1(b), H_2(b))$ | $\left(\sum_b \min(H_1(b), H_2(b))\right) \times 100$ | Hue 180D, RGB 96D |
| **Bhattacharyya** | $d_B = \sqrt{1 - \sum_b \sqrt{H_1(b) H_2(b)}}$ | $\left(\sum_b \sqrt{H_1(b) H_2(b)}\right) \times 100$ | Hue 180D, RGB 96D |

- **Tại sao phải có Cân bằng trọng số khối (`Block L2-Norm`)?** ([compose_block_weighted](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L141-L152))
  - Nếu ghép thẳng Z-Score 5 khối (1.839D), riêng HOG (1.764D) chiếm **95.9% số chiều**, đè bẹp hoàn toàn Shape 4D (0.2%) và GLCM 6D (0.3%).
  - Giải pháp: Chuẩn hóa L2 từng khối về độ dài đơn vị $\|\hat{f}_k\|_2 = 1$, rồi nhân $\sqrt{w_k}$ (với $\sum w_k = 1$; mặc định Bộ 2C: HOG 30%, LBP 25%, Shape 20%, GLCM 15%, Color 10%). Khi đó đóng góp của khối $k$ vào tích vô hướng Cosine và $\|u-v\|_2^2$ luôn bằng **đúng $w_k$**, bất kể khối đó có 4 chiều hay 1.764 chiều!
  - Hiệu quả thực nghiệm: Nâng `mAP@5` của Full 1839D (Cosine) từ **78.33% → 84.33% (+6.00%)** và giảm chiều PCA 95% từ 394D xuống **225D**.

---

### Câu 14. Thuật toán sắp xếp lấy Top-5 chạy như thế nào? Nếu thầy hỏi "Dùng `np.argsort` là gọi thư viện, không dùng thư viện thì em viết thuật toán sắp xếp thế nào?"

- **Trả lời ngay:**
  1. Trong code ([search_engine.py](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L605)), dòng `top_indices = np.argsort(total_dists)[:top_k]` sử dụng thuật toán **IntroSort** (kết hợp QuickSort + HeapSort + InsertionSort trong C) có độ phức tạp thời gian $O(N \log N)$ để sắp xếp 1.200 khoảng cách tăng dần rồi cắt 5 phần tử đầu.
  2. **Nếu tự cài đặt không dùng thư viện để lấy Top-$K$ ($K=5$) tối ưu hơn cả `argsort`:**
     - **Cách tối ưu nhất — Max-Heap kích thước $K=5$** (độ phức tạp **$O(N \log K)$**, bộ nhớ phụ $O(K)$): Duyệt qua $N=1.200$ ảnh DB, giữ một cây nhị phân Max-Heap gồm đúng 5 khoảng cách nhỏ nhất hiện tại. Với mỗi ảnh mới, nếu `dist < heap[0]` (nhỏ hơn phần tử lớn nhất trong Top-5 hiện tại) thì thay gốc và vun đống (`sift-down` tốn $\log_2 5 \approx 3$ phép so sánh). Cuối cùng sắp xếp 5 phần tử trong heap là ra Top-5 giảm dần tương đồng.
     - **Hoặc QuickSelect** ($O(N)$ trung bình): Phân hoạch mảng theo phần tử chốt (pivot) đến khi tách đúng 5 phần tử nhỏ nhất bên trái, rồi InsertionSort 5 phần tử đó.

---

### Câu 15. Hệ thống xử lý trường hợp ảnh lá thuộc loài KHÔNG CÓ trong CSDL như thế nào? (Yêu cầu 4)

- **Trả lời nhanh (15s):**
  Hệ thống phát hiện ảnh ngoài phân phối (**OOD — Out-of-Distribution**) hoàn toàn **không hardcode ngưỡng thủ công** ([_compute_nn_p95_thresholds](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/extract_features.py#L60-L104) & [_assess_ood](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/src/search_engine.py#L458-L531)):
  1. **Pha Offline:** Với mỗi ảnh trong 1.200 ảnh DB, tìm khoảng cách tới láng giềng gần nhất của chính nó (Leave-One-Out, đặt đường chéo = $\infty$). Lấy **phân vị thứ 95 (`P95`)** làm bán kính biên của dữ liệu hợp lệ.
  2. **Pha Online:** Tính tỷ số $\text{ratio} = d_{\min} / P_{95}$ (có kiểm tra kép thêm khoảng cách `Core 16D` thô chưa ép lên mặt cầu đơn vị để tránh chuẩn hóa L2 kéo ngoại lai lại gần) kết hợp **độ đồng thuận loài `consensus`** trong Top-5:
     - `out_of_distribution` (cảnh báo đỏ): khi $\text{ratio} > 1.25$ hoặc ($\text{ratio} > 1.0$ và $\text{consensus} \le 40\%$).
     - `uncertain` (cảnh báo vàng): khi $\text{ratio} > 0.90$ hoặc $\text{consensus} \le 40\%$.
     - `known` (khớp tin cậy — xanh): các trường hợp còn lại.
  3. **Đầu ra đúng yêu cầu đề bài:** Dù cảnh báo ảnh thuộc loài ngoài CSDL (ví dụ thử nghiệm với **lá Phong đỏ** cho `ratio = 4.88×` ngưỡng P95), hệ thống **vẫn trả về đủ Top-5 mẫu lá gần nhất về hình thái** xếp thứ tự giảm dần.

---

### Câu 16. Kết quả đánh giá hệ thống đạt được bao nhiêu? Tại sao loài Táo tây (`APPL`) lại có độ chính xác thấp nhất?

- **Số liệu thực nghiệm chuẩn trên 40 ảnh truy vấn độc lập** ([evaluation_results.json](file:///c:/Users/Administrator/Documents/GitHub/btl_hcsdldpt/db/evaluation_results.json)):
  - **Cấu hình đạt điểm cao nhất (không nén PCA):** Bộ 2C-Raw Full `1839D` [Block L2] · Manhattan → **`P@1 = 87.50%`**, **`P@3 = 79.17%`**, **`P@5 = 71.50%`**, **`mAP@5 = 86.94%`**.
  - **Cấu hình vận hành mặc định (cân bằng tốc độ & bộ nhớ):** Bộ 2C Full + PCA 95% (`225D`, giảm 87.8% số chiều) [Block L2] · Cosine → **`P@1 = 80.00%`**, **`P@3 = 75.83%`**, **`P@5 = 71.00%`**, **`mAP@5 = 82.76%`** (Euclidean đạt `mAP@5 = 83.89%`).
  - **Đối chứng Baseline màu sắc:** RGB Histogram (`96D`) thấp nhất (`mAP@5 = 46.88%–50.99%`) do nhạy sáng và không mang thông tin hình dạng/gân lá; Hue Histogram (`180D`) cao hơn hẳn (`63.09%–66.73%`, tăng ~16%).
  - **Thời gian phản hồi:** Quét DB chỉ mất ~`6–12 ms`; toàn bộ luồng truy vấn Online (kể cả tách nền + vẽ 9 ảnh trực quan UI) mất `< 0.2s` với Otsu và `~0.4s` với BiRefNet trên GPU.
- **Tại sao `APPL` (Táo tây) thấp nhất (`P@5 = 20%` ở 225D Cosine, `48%` ở 1839D Manhattan)?**
  - Vì Táo tây, Anh đào (`CHER`) và Đào (`PEAC`) **cùng họ Hoa hồng (Rosaceae)**; các chỉ số hình thái và GLCM của Táo tây nằm đúng vùng trung tính giữa bảng (không quá tròn như Khoai tây, không xẻ thùy như Nho/Cà chua, không quá nhám như Dâu tây), còn răng cưa mịn của nó dễ bị mờ khi HOG thu nhỏ về `64×64` → dễ nhầm sang Anh đào và Đào.
  - Ngoài ra, `cv2.boundingRect` là khung chữ nhật thẳng đứng nên nhạy khi lá thon dài (Đào) nằm nghiêng → hướng cải tiến là dùng **khung bao xoay tối thiểu `cv2.minAreaRect`** và bổ sung đặc trưng biên răng cưa độ phân giải cao (Fourier Descriptors).

---

## PHẦN 5: CHECKLIST CHUẨN BỊ TRƯỚC KHI VÀO PHÒNG VẤN ĐÁP (3 PHÚT)

1. **Mở sẵn 4 cửa sổ trên máy tính:**
   - **Cửa sổ 1 (File Explorer):** Mở sẵn `dataset/processed/` và `dataset/masks/` (KHÔNG mở `dataset/raw/`).
   - **Cửa sổ 2 (DB Browser for SQLite hoặc Web UI Tab Quản trị CSDL):** Mở sẵn `db/leaf_database.db` hiển thị 3 bảng `species`, `leaves`, `leaf_features` và mở sẵn 1 bản ghi (`LEAF_APPL_0001`) cho thấy rõ các con số vector cụ thể.
   - **Cửa sổ 3 (VS Code):** Mở sẵn đúng 4 file đặt con trỏ tại hàm chính:
     - `app.py` (dòng 125 — `api_search`)
     - `src/feature_extractor.py` (dòng 436 — `extract_leaf_features`)
     - `src/database.py` (dòng 40 — `init_db`, dòng 217 — `get_all_feature_matrices`)
     - `src/search_engine.py` (dòng 278 — `_compute_vector_distances`, dòng 343 — `reload`, dòng 605 — `argsort`)
   - **Cửa sổ 4 (Trình duyệt):** Chạy sẵn `.\venv\Scripts\python.exe app.py`, mở http://localhost:5000 (chạy trước 1 truy vấn mẫu để sẵn kết quả trung gian 6 tab nếu kịp show UI).
2. **Phân vai trả lời chính (nhưng cả 2 bạn đều phải học thuộc cả 3 phần):**
   - **Phần 1 (Dữ liệu + Tách nền + 7 đặc trưng):** Câu 1 → Câu 5.
   - **Phần 2 (CSDL 3NF + Hybrid Storage + Vector/Sparsity):** Câu 6 → Câu 11.
   - **Phần 3 (Show code tìm kiếm + Công thức Metric + OOD + Đánh giá):** Câu 12 → Câu 16.
