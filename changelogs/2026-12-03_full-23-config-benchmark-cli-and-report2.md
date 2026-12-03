# 03/12/2026 — Benchmark đầy đủ 23 cấu hình (CLI + Web UI + Báo cáo lần 2)

## 1. Mục tiêu & Lý do thay đổi
- Bổ sung công cụ CLI độc lập `scripts/benchmark.py` để đánh giá toàn diện **23 cấu hình** (bộ đặc trưng × chế độ chuẩn hóa × độ đo khoảng cách) trên 40 ảnh truy vấn độc lập × 1.200 ảnh CSDL.
- Bổ sung nhóm đối chứng trực tiếp **Bộ 2C-Raw — Full (`1839D`, không PCA)** (`Block L2` với Cosine/Euclidean/Manhattan và `Z-Score thuần` với Cosine) để đối chứng hiệu quả nén chiều của **Bộ 2C — Full + PCA (`225D`)**, đồng thời bổ sung **Manhattan** cho Bộ 2A/2B và **Bhattacharyya** cho cả `Hue Histogram (180D)` và `RGB Histogram (96D)`.
- Đồng bộ đầy đủ 23 cấu hình lên `db/evaluation_results.json`, giao diện tab **Đánh giá & PCA**, ảnh chụp màn hình và file Word Báo cáo lần 2.

## 2. Chi tiết thay đổi theo từng file
- **`scripts/benchmark.py` (mới):** Script CLI hỗ trợ `--cache`, `--seg-method (birefnet|otsu)`, `--top-k`, `--sort-by (default|map|p1|latency)`, `--out`. Tính đầy đủ `P@1`, `P@3`, `P@5`, `mAP@5`, độ trễ trung bình (`ms/q`), bảng so sánh trực tiếp Full `1839D` vs PCA `225D`, và lưu `pca_vis_evr` / `pca_vis_cumulative` khi xuất JSON.
- **`extract_features.py`:** Gọi tái sử dụng `scripts.benchmark.run_cli_benchmark()` trong `run_benchmark()` để tránh trùng lặp logic và đảm bảo nguồn dữ liệu duy nhất.
- **`db/evaluation_results.json`:** Cập nhật từ 13 cấu hình lên đầy đủ **23 cấu hình** chạy thực tế bằng `BiRefNet_lite`.
- **`static/js/evaluation-view.js`:** Sửa điều kiện highlight dòng cao nhất từ `r.feature_set === best.feature_set && r.metric === best.metric` sang `r === best` để tránh trùng lặp khi cùng `feature_set` có 2 chế độ chuẩn hóa (`Block L2` vs `Z-Score thuần`).
- **`report/BAO_CAO_LAN_2_YEU_CAU_3_4_5.md`:** Cập nhật Mục `2.3.2` thành bảng đầy đủ 23 cấu hình (kèm cột số chiều), bổ sung phân tích đánh đổi **PCA (`225D`) vs Full không nén (`1839D`)** và phân tích **Bhattacharyya** trong Mục `2.3.3`.
- **`report/figures/report2/fig08a_eval_benchmark.png` & `report/Báo_cáo_CSDL_ĐPT_yêu_cầu_3_4_5_lop2_nhom1.docx`:** Chụp lại ảnh bảng Benchmark 23 cấu hình (Light mode, `1440px`) và xuất lại file Word (`8,241.2 KB`).

## 3. Kết quả kiểm chứng
- **CLI Benchmark (`.\venv\Scripts\python.exe scripts\benchmark.py --out db\evaluation_results.json`):**
  - Toàn bộ 13 cấu hình cũ khớp chính xác tới từng số thập phân.
  - `Bộ 2C-Raw — Full (1839D, không PCA) [Block L2] · Manhattan`: **`P@1 = 87.50%`, `P@3 = 79.17%`, `P@5 = 71.50%`, `mAP@5 = 86.94%`** (cao nhất toàn bảng).
  - `Bộ 2C-Raw — Full (1839D, không PCA) [Block L2] · Cosine/Euclidean`: `P@1 = 80.00%`, `P@5 = 69.50%`, `mAP@5 = 84.33%` (vượt `+6.00%` so với `Z-Score thuần = 78.33%`).
  - `Bộ 2C — Full + PCA (225D, 95% var) [Block L2]`: `Euclidean = 83.89%`, `Cosine = 82.76%` (`P@1 = 80.00%`, `P@5 = 71.00%`, giảm `87.8%` số chiều).
  - `Bhattacharyya`: `Hue 180D = 66.70%` (`P@1 = 62.50%`), `RGB 96D = 50.99%` (`P@1 = 45.00%`).
- **Kiểm tra giao diện thực tế (`http://localhost:5000`, Light mode, `1440px`):** Đủ 23 dòng, không tràn ngang, duy nhất 1 dòng `.best-row` được tô sáng, `#evalBestBadge` hiển thị đúng `86.94%`.
- **Token Gates & Test Suites:** `node scripts/check-token-gates.mjs` (`16/16` file CLEAN) và `.\venv\Scripts\python.exe test\verify_cblir.py` (All 9 suites passed).
