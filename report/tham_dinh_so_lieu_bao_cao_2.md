# THẨM ĐỊNH SỐ LIỆU THỰC TẾ CSDL CHO BÁO CÁO LẦN 2

- **Nguồn dữ liệu kiểm chứng:** Truy vấn trực tiếp **1.200 bản ghi** (`150 lá/loài × 8 loài`) trong [`db/leaf_database.db`](../db/leaf_database.db), kết quả benchmark trong [`db/evaluation_results.json`](../db/evaluation_results.json) và truy vấn kiểm chứng trên `40` ảnh độc lập tại `data/test_queries/`.
- **Mục tiêu:** Đối chiếu **mọi nhận định mang tính khẳng định/so sánh giữa các loài** trong [`report/BAO_CAO_LAN_2_YEU_CAU_3_4_5.md`](./BAO_CAO_LAN_2_YEU_CAU_3_4_5.md) (và [`app.py`](../app.py) — `SPECIES_HIGHLIGHTS`) với số liệu đo thực tế để phân biệt rõ: câu nào **đúng 100%**, câu nào **đúng xu hướng nhưng dùng từ quá tay**, và câu nào **lệch so với CSDL cần sửa** trước khi nộp/bảo vệ.

---

## 1. Bảng số liệu trung bình thực tế toàn CSDL (1.200 lá, 150 lá/loài)

### 1.1. Nhóm Hình dạng (`Shape 4D` + `Eccentricity`)

| Mã | Loài cây | `Aspect Ratio` (Hạng) | `Circularity` (Hạng) | `Solidity` (Hạng) | `Extent` (Hạng) | `Eccentricity` (Hạng) |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: |
| `POTA` | Khoai tây | `0.9570 ± 0.0945` (`#2`) | **`0.6775 ± 0.0997` (`#1`)** | **`0.9452 ± 0.0650` (`#1`)** | `0.6471 ± 0.0843` (`#2`) | `0.6837 ± 0.1574` (`#3`) |
| `PEPP` | Ớt chuông | `0.9130 ± 0.0625` (`#5`) | **`0.6594 ± 0.0819` (`#2`)** | `0.9184 ± 0.0397` (`#3`) | `0.5979 ± 0.0515` (`#4`) | `0.5531 ± 0.1736` (`#6`) |
| `STRA` | Dâu tây | **`0.9704 ± 0.1116` (`#1`)** | `0.6157 ± 0.1236` (`#3`) | `0.9253 ± 0.0514` (`#2`) | **`0.6829 ± 0.0610` (`#1`)** | `0.5376 ± 0.1521` (`#7`) |
| `APPL` | Táo tây | `0.8850 ± 0.1272` (`#6`) | `0.5791 ± 0.1144` (`#4`) | `0.8971 ± 0.0700` (`#5`) | `0.5824 ± 0.0935` (`#5`) | `0.7275 ± 0.1679` (`#2`) |
| `CHER` | Anh đào | `0.9171 ± 0.0652` (`#4`) | `0.5693 ± 0.1131` (`#5`) | `0.9000 ± 0.0546` (`#4`) | `0.5412 ± 0.0952` (`#7`) | `0.6702 ± 0.2180` (`#4`) |
| `TOMA` | Cà chua | **`0.8526 ± 0.1277` (`#8`)** | `0.4763 ± 0.1294` (`#6`) | **`0.8517 ± 0.0769` (`#7 đồng hạng`)** | `0.5601 ± 0.0841` (`#6`) | `0.6551 ± 0.1557` (`#5`) |
| `GRAP` | Nho | `0.9513 ± 0.0833` (`#3`) | `0.4647 ± 0.0788` (`#7`) | **`0.8517 ± 0.0354` (`#7 đồng hạng`)** | `0.6331 ± 0.0501` (`#3`) | **`0.4216 ± 0.1099` (`#8`)** |
| `PEAC` | Đào | `0.8530 ± 0.1429` (`#7`) | **`0.4443 ± 0.1062` (`#8`)** | `0.8732 ± 0.0663` (`#6`) | **`0.4504 ± 0.1426` (`#8`)** | **`0.8844 ± 0.1107` (`#1`)** |

### 1.2. Nhóm Màu sắc (`HSV`) & Kết cấu (`GLCM`, `LBP`, `HOG`)

| Mã | Loài cây | `H_mean` (`H_std`) | `S_mean` | `V_mean` | `GLCM Contrast` (Hạng) | `GLCM Homog.` (Hạng) | `GLCM Corr.` (Hạng) | `LBP Entropy` | `HOG Mean` |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `STRA` | Dâu tây | `42.8` (`23.9`) | `124.8` | **`133.6` (`#1`)** | **`11.00` (`#1`)** | **`0.5629` (`#8`)** | `0.8928` (`#7`) | `3.270` (`#2`) | `0.1187` (`#2`) |
| `GRAP` | Nho | `45.1` (`11.7`) | `131.1` | `108.3` | `8.48` (`#2`) | `0.6236` (`#6`) | `0.8907` (`#8`) | **`3.271` (`#1`)** | **`0.1239` (`#1`)** |
| `POTA` | Khoai tây | `41.4` (`11.4`) | `100.9` | `120.5` | `8.29` (`#3`) | `0.6074` (`#7`) | `0.9120` (`#5`) | `3.267` (`#3`) | `0.1157` (`#3`) |
| `TOMA` | Cà chua | `46.9` (`9.1`) | `115.4` | `109.8` | `7.67` (`#4`) | `0.6869` (`#4`) | `0.9064` (`#6`) | `3.180` (`#7`) | `0.1016` (`#7`) |
| `PEPP` | Ớt chuông | `50.7` (`7.7`) | `113.6` | `115.0` | `6.21` (`#5`) | `0.6777` (`#5`) | `0.9332` (`#3`) | `3.242` (`#4`) | `0.1110` (`#4`) |
| `APPL` | Táo tây | **`59.1` (`#1`)** (`11.9`) | **`89.7` (`#8`)** | **`104.4` (`#8`)** | `6.09` (`#6`) | `0.6993` (`#3`) | `0.9180` (`#4`) | `3.238` (`#5`) | `0.1032` (`#6`) |
| `CHER` | Anh đào | `48.0` (**`6.1` `#8`**) | `111.4` | `124.8` | `4.99` (`#7`) | **`0.7473` (`#2`)** | **`0.9453` (`#1`)** | **`3.129` (`#8`)** | `0.1051` (`#5`) |
| `PEAC` | Đào | **`39.1` (`#8`)** (`9.4`) | **`140.5` (`#1`)** | `119.9` | **`4.67` (`#8`)** | **`0.7826` (`#1`)** | `0.9439` (`#2`) | `3.237` (`#6`) | **`0.0876` (`#8`)** |

---

## 2. Thẩm định từng câu khẳng định trong Báo cáo 2 (và Wiki `app.py`)

Quy ước mức độ đánh giá:
- **ĐÚNG 100%**: Khớp chặt chẽ với số liệu đo từ CSDL.
- **ĐÚNG XU HƯỚNG — CẦN CHỈNH CHỮ**: Ý chính đúng theo thực tế/thực vật học, nhưng câu chữ bị cường điệu hoặc thiếu 1 loài đồng hạng/vượt hạng.
- **CẦN SỬA / LƯU Ý KỸ THUẬT**: Có điểm sai lệch cụ thể so với dữ liệu thực tế hoặc cài đặt code.

### 2.1. Các nhận định về Hình học (Mục 1.3.2, dòng 235–238)

| STT | Câu khẳng định gốc trong Báo cáo | Kết luận | Bằng chứng thực tế từ 1.200 ảnh DB | Đề xuất viết lại cho chuẩn 100% |
| :-: | :--- | :---: | :--- | :--- |
| **1** | *"Circularity gần 1 với lá tròn mép trơn (Ớt chuông), tụt mạnh khi mép răng cưa sâu hoặc xẻ thùy (Cà chua, Nho) vì chu vi P tăng vọt."* | **ĐÚNG XU HƯỚNG — CẦN CHỈNH CHỮ** | - Không có loài nào trung bình "gần 1": cao nhất là **`POTA` (`0.6775`, max `0.82`)**, ngay sau là **`PEPP` (`0.6594`, max `0.82`)**.<br>- Đúng là `TOMA` (`0.4763`, `#6`) và `GRAP` (`0.4647`, `#7`) tụt mạnh do xẻ thùy/răng cưa sâu.<br>- Tuy nhiên **`PEAC` (`0.4443`, `#8`) mới thấp nhất**, không phải vì xẻ thùy mà vì phiến lá quá thon dài (`Ecc = 0.8844`). | *"Circularity đạt giá trị cao nhất ở các loài lá bầu, mép trơn/ít khía (**Khoai tây `0.68`, Ớt chuông `0.66`**), giảm mạnh xuống `0.44–0.48` khi lá bị xẻ thùy sâu (**Cà chua `0.48`, Nho `0.46`**) hoặc quá thon dài (**Đào `0.44`**) do chu vi $P$ tăng lớn so với diện tích $A$."* |
| **2** | *"Solidity phát hiện các vết lõm/xẻ thùy sâu (Cà chua có Solidity thấp nhất vì nhiều khe trống giữa đường bao và bao lồi)."* | **ĐÚNG XU HƯỚNG — CẦN CHỈNH CHỮ** | **`TOMA` (`0.8517`)** đúng là thấp nhất, **nhưng đồng hạng với `GRAP` (`0.8517`)** (cả 2 đều xẻ thùy sâu). Cao nhất là `POTA` (`0.9452`), `STRA` (`0.9253`), `PEPP` (`0.9184`). | *"Solidity phát hiện các vết lõm/xẻ thùy sâu (**Cà chua và Nho đồng hạng thấp nhất với `0.852`** vì nhiều khe trống giữa đường bao và bao lồi, so với **Khoai tây `0.945`** và **Ớt chuông `0.918`**)."* |
| **3** | *"Aspect Ratio phân biệt lá thuôn dài (Đào) với lá bầu rộng (Khoai tây, Nho)."* | **ĐÚNG XU HƯỚNG — CẦN CHỈNH CHỮ** | Đúng thứ tự: `STRA (0.970) > POTA (0.957) > GRAP (0.951)` cao hơn `PEAC (0.853, #7)` và `TOMA (0.853, #8)`. Nhưng **độ chênh khá hẹp** vì `cv2.boundingRect` thẳng đứng làm lá Đào đặt chéo có `AR` gần `1`: trong `109/150` lá Đào rất dài (`Ecc > 0.85`), có tới **`90/109` (`82.6%`) bị `AR > 0.75`**! Chính **`Eccentricity`** (`PEAC = 0.884 #1` vs `GRAP = 0.422 #8`) và **`Extent`** (`PEAC = 0.450 #8`) mới tách Đào rõ rệt nhất. | *"Aspect Ratio (`W_b/H_b`) cho giá trị cao ở các lá bầu rộng (**Dâu tây `0.97`, Khoai tây `0.96`, Nho `0.95`**) và thấp hơn ở nhóm lá dài/xẻ không đều (**Đào `0.85`, Cà chua `0.85`**); tuy nhiên do khung bao thẳng đứng nhạy với góc nghiêng, chỉ số `Eccentricity` (**Đào `0.88` `#1`** vs **Nho `0.42` `#8`**) và `Extent` (**Đào `0.45` `#8`**) phản ánh độ thon dài rõ hơn."* |

### 2.2. Các nhận định về 8 loài ở Bảng đánh giá `P@5` (Mục 2.3.4, dòng 701–708)

| STT | Loài (`P@5`) & Nhận định gốc | Kết luận | Bằng chứng thực tế từ CSDL & 40 truy vấn | Đề xuất chỉnh sửa |
| :-: | :--- | :---: | :--- | :--- |
| **4** | **Khoai tây (`POTA`, `92.0%`):** *"Bề mặt sần nhám có lông tơ + dáng trứng rộng tạo cụm rất tách biệt về LBP & GLCM."* | **ĐÚNG 100%** | `#1` `Circularity` (`0.678`), `#1` `Solidity` (`0.945`), `#2` `AR` (`0.957`), `#2` `GLCM Dissim.` (`1.51`), `#3` `GLCM Contrast` (`8.29`), `#7` `GLCM Homog.` (`0.607`), `#3` `LBP Entropy` (`3.267`). | Giữ nguyên, có thể gắn thêm số liệu (`Circ = 0.68`, `Solid = 0.95`, `Homog = 0.61`). |
| **5** | **Nho (`GRAP`, `84.0%`):** *"Lá xẻ thùy chân vịt + răng cưa tam giác to bản giúp HOG và Circularity nhận diện cực rõ."* | **ĐÚNG 100%** | `#1` `HOG Mean` (`0.1239`), `#1` `LBP Entropy` (`3.271`), `#8` `Eccentricity` (`0.422`), `#7` `Circularity` (`0.465`), `#7` đồng hạng `Solidity` (`0.852`), `#2` `GLCM Contrast` (`8.48`). | Giữ nguyên, rất chuẩn. |
| **6** | **Ớt chuông (`PEPP`, `80.0%`):** *"Mép lá trơn nguyên 100% (`Entire margin`), đường bao mượt khác hẳn các loài răng cưa."* | **ĐÚNG 100%** | `#2` `Circularity` (`0.659`), `#3` `Solidity` (`0.918 ± 0.040` — độ ổn định hình học rất cao). | Giữ nguyên, có thể trích kèm `(Circ = 0.66, Solid = 0.92)`. |
| **7** | **Anh đào (`CHER`, `76.0%`):** *"Bề mặt bóng sáp (`Homogeneity` cao) + răng cưa kép nhỏ mịn."* | **ĐÚNG 100%** | `#2` `GLCM Homogeneity` (`0.747`, chỉ sau `PEAC = 0.783`), `#1` `GLCM Correlation` (`0.945`), `#7` `GLCM Contrast` (`4.99`), `#8` `LBP Entropy` (`3.129` — thấp nhất 8 loài!), `#8` `H_std` (`6.07` — đồng màu nhất!). | Giữ nguyên, có thể trích kèm `(Homog = 0.75 #2, LBP Entropy thấp nhất 3.13)`. |
| **8** | **Dâu tây (`STRA`, `76.0%`):** *"Răng cưa bản rộng sắc + gân phụ nổi cộm rõ rệt trên GLCM và HOG."* | **ĐÚNG 100%** | **`#1` `GLCM Contrast` (`11.00`, vượt xa hạng #2 `8.48`)**, **`#8` `GLCM Homogeneity` (`0.563`, thấp nhất 8 loài)**, `#2` `HOG Mean` (`0.1187`), `#2` `LBP Entropy` (`3.270`). | Giữ nguyên — đây là khẳng định được số liệu chứng minh mạnh nhất! |
| **9** | **Cà chua (`TOMA`, `72.0%`):** *"Xẻ thùy sâu phức tạp (`Solidity` thấp nhất); tăng vọt từ `44% → 72%` nhờ Block L2-Norm."* | **ĐÚNG XU HƯỚNG — CẦN LƯU Ý** | - `Solidity = 0.8517` **đồng hạng thấp nhất cùng `GRAP` (`0.8517`)**.<br>- **Lưu ý số `44%`:** Con số `72.0%` có trong `db/evaluation_results.json`, còn số `44%` của phiên bản Z-Score `394D` cũ trước nâng cấp hiện không còn lưu trong `evaluation_results.json` (chỉ còn lưu tổng `P@5 = 66.0% → 71.0%` và `mAP@5 = 77.95% → 82.76%` trong changelog `2026-11-29_block-weight-balancing.md`). | Chỉnh thành *"đồng hạng `Solidity` thấp nhất (`0.852`)"*; nếu không cần nhắc con số cũ chưa có bảng lưu lại thì bỏ vế `44% → 72%` (hoặc giữ lại nếu bạn đã ghi nhận trực tiếp lúc chạy đối chứng trước đó). |
| **10** | **Đào (`PEAC`, `68.0%`):** *"Dáng mũi mác thuôn dài dễ nhận diện; một số mẫu đặt chéo làm `Aspect Ratio` bị nhiễu."* | **ĐÚNG 100%** | **`#1` `Eccentricity` (`0.884`)**, **`#8` `Extent` (`0.450`)**. Đặc biệt kiểm chứng trên 150 ảnh Đào DB cho thấy **`82.6%` (`90/109`) mẫu lá rất thuôn dài (`Ecc > 0.85`) bị đặt nghiêng làm `boundingRect Aspect Ratio > 0.75`**! Trên 5 truy vấn test, `17/25` slot đúng `PEAC`, `7/25` nhầm sang `APPL`, `1/25` nhầm `CHER`. | Giữ nguyên — thậm chí nên trích số `82.6%` lá Đào đặt nghiêng khi bảo vệ! |
| **11** | **Táo tây (`APPL`, `20.0%`):** *"Dáng bầu dục cân đối + răng cưa nhỏ mịn + gân lông chim rất trung tính, trùng lặp vùng hình thái với `Cherry`, `Peach` và `Strawberry` (cùng họ Rosaceae)."* | **ĐÚNG PHẦN LỚN — CHỈNH NHẸ** | - Đúng là các chỉ số hình học & kết cấu của `APPL` nằm ngay giữa bảng (`AR #6`, `Circ #4`, `Solid #5`, `Ext #5`, `GLCM Cont #6`, `Homog #3`).<br>- Thực tế trên `5` truy vấn `APPL` (`25` slot Top-5): **`CHER` chiếm `8/25` (`32%`)**, **`PEAC` chiếm `6/25` (`24%`)**, `APPL` đúng `5/25` (`20%`), còn `TOMA` (`2`), `PEPP` (`2`), `STRA` (`1`), `POTA` (`1`). Tức là **chủ yếu nhầm với `Cherry` và `Peach` (`56%`), hầu như KHÔNG nhầm với `Strawberry` (`1/25 = 4%`)** vì `STRA` nhám hơn nhiều (`Contrast 11.00` vs `6.09`). | Chỉnh thành: *"...trùng lặp mạnh nhất với **`Cherry` (`8/25` kết quả Top-5) và `Peach` (`6/25`)** (cùng họ Rosaceae)."* |

### 2.3. Hai phát hiện kỹ thuật quan trọng khác tìm thấy trong quá trình thẩm định

| STT | Vị trí | Nội dung gốc | Thực tế đo từ Code & CSDL | Khuyến nghị |
| :-: | :--- | :--- | :--- | :--- |
| **12** | **Mục 1.3.3 (6) — Uniform LBP**, dòng 364 & 381 | *"Số mẫu đồng nhất là $P(P-1) + 2 = 58$, cộng thêm 1 bin mẫu không đồng nhất $\Rightarrow$ đúng 59 bins... Sinh bản đồ `lbp_map` mang giá trị nguyên `0..58`."* | Trong `scikit-image`, `local_binary_pattern(..., P=8, R=1, method="uniform")` là **Rotation-Invariant Uniform LBP (`riu2`)**, thực tế chỉ trả về **$P + 2 = 10$ giá trị (`0..9`)** (bin `0..8` là các mẫu đồng nhất theo số bit `1`, bin `9` gom mẫu không đồng nhất). Trong CSDL hiện tại: **100% giá trị nằm ở bin `0..9` (`sum = 1.0000`), còn bin `10..58` đều bằng `0.0`**! *(Muốn ra đủ 59 bin khác 0 phải dùng `method="nri_uniform"`).* | **Rất nên ghi chú rõ hoặc sửa lời giải thích trong Báo cáo 2** (nếu không đổi code để giữ nguyên CSDL/benchmark): giải thích rằng `skimage` với `method="uniform"` trả về 10 mã đồng nhất bất biến xoay (`0..9`), được lưu trong khung chuẩn 59 bins để tương thích cấu trúc vector thiết kế của Báo cáo 1 (bin `10..58` bằng `0`). |
| **13** | **[`app.py`](../app.py) dòng 435** (`SPECIES_HIGHLIGHTS["TOMA"]` trên tab Wiki) | *"Thùy lá xẻ sâu ngoằn ngoèo bất đối xứng, Solidity và Circularity thấp nhất."* | `TOMA` đúng là **đồng hạng thấp nhất về `Solidity` (`0.852`)**, nhưng về `Circularity` (`0.476`) chỉ đứng **`#6/8`** (sau `GRAP = 0.465` và `PEAC = 0.444`). | Sửa thành *"Solidity thấp nhất (cùng Nho) và Circularity thuộc nhóm thấp nhất"* để khớp 100% dữ liệu thực tế. |

---

## 3. Tổng kết nhanh

- **Các nhận định trong báo cáo KHÔNG phải "bịa hoàn toàn"**: Phần lớn dựa trên đặc điểm thực vật học chuẩn của 8 loài (đã ghi ở Báo cáo 1) và **có tới 7/11 nhận định về loài trùng khớp hoàn toàn với số liệu thực tế trong SQLite** (nổi bật nhất là `STRA` đứng `#1` về độ nhám GLCM `11.00`, `POTA` đứng `#1` về `Circularity` & `Solidity`, `CHER` đứng `#2` về `Homogeneity` và `#8` thấp nhất về `LBP Entropy`, `PEAC` đứng `#1` về `Eccentricity` với `82.6%` mẫu đặt chéo gây nhiễu `AR`, `GRAP` đứng `#1` về `HOG Mean`).
- **Trạng thái xử lý:** Toàn bộ các điểm cần chỉnh/loại bỏ nhận định chưa chắc chắn ở trên (Mục `1.3.2`, `1.3.3 (6)`, `2.3.3`, `2.3.4`, `2.3.6` của Báo cáo 2, tệp `doi_chieu_dong_bo_bao_cao_1_va_2.md`, và `SPECIES_HIGHLIGHTS` trong `app.py`) **đã được cập nhật lại bằng số liệu thực tế trích từ 1.200 ảnh SQLite** và xuất lại tệp Word.
