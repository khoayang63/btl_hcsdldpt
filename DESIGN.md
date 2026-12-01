# CBLIR — Leaf CBIR Design Principles

Tài liệu nguồn sự thật (source of truth) cho mọi quyết định giao diện của hệ thống **Cơ sở dữ liệu & Tìm kiếm ảnh lá cây dựa trên nội dung (CBLIR)**, áp dụng chuẩn thiết kế từ `paperclip-design-kit`.

## 1. Triết lý sản phẩm (Operational Clarity)

- Hệ thống là một bảng điều khiển phân tích & truy vấn dữ liệu đa phương tiện. Mỗi màn hình phải giúp người vận hành trả lời nhanh theo đúng thứ tự:
  1. *Đang truy vấn / hiển thị dữ liệu gì?* (Ảnh truy vấn, bộ đặc trưng, độ đo, trạng thái CSDL)
  2. *Kết quả có đáng tin cậy không?* (Top-5 xếp hạng giảm dần, cảnh báo loài ngoài CSDL — OOD, độ lệch đặc trưng)
  3. *Tôi cần kiểm tra hoặc thao tác gì tiếp theo?* (So sánh Side-by-Side, phân tích trung gian, thêm/xóa bản ghi CSDL)
- Ưu tiên **mật độ thông tin rõ ràng** thay vì khung viền hay nền trang trí.

## 2. Một nguồn Token duy nhất (Single Token Layer)

- Toàn bộ giá trị trực quan nằm tập trung tại **`static/css/tokens.css`** (import `static/css/motion-tokens.css`):
  1. **Semantic tier (OKLCH, Light/Dark):** `--background`, `--background-alt`, `--foreground`, `--card`, `--popover`, `--primary`, `--secondary`, `--muted`, `--muted-alt`, `--muted-highlight`, `--muted-foreground`, `--accent`, `--destructive`, `--border`, `--input`, `--ring`, `--sidebar-*`, `--chart-1..5`.
  2. **Status tier (WCAG-tuned):** `--status-idle`, `--status-running`, `--status-paused`, `--status-review`, `--status-done`, `--status-error` (dùng thống nhất cho trạng thái khớp loài, cảnh báo OOD, đang tách nền, hoàn tất).
  3. **Typography, Spacing & Radius tier:** `InterVariable` cho UI, `Paper Mono` (`--font-mono`) cho mọi dữ liệu máy móc (`Leaf_ID`, vector số, khoảng cách, tỉ lệ `%`, kích thước `256×256`); radius dẫn xuất từ một biến `--radius` duy nhất.

## 3. 8 Nguyên tắc cốt lõi

1. **Một thành phần cho một việc:** dùng chung `.btn`, `.card`, `.badge`, `.data-table`, `.empty-state`, `.modal`, phân biệt bằng class variant.
2. **Chỉ dùng Token, cấm Hardcode:** không viết mã màu hex/rgb/oklch hay `font-size` thô bên ngoài `static/css/tokens.css`. Kiểm soát tự động bằng `node scripts/check-token-gates.mjs`.
3. **Nhịp điệu khoảng cách nhất quán:** dùng `gap` thống nhất trong flex/grid container; không trộn `margin` và `gap` trên phần tử anh em.
4. **Phân cấp bằng bố cục, không lạm dụng trang trí:** ưu tiên vị trí, cỡ chữ (`--text-sm`, `--text-xs`, `--text-nano`) và hai mức độ đậm (`400` normal và `600` semibold) thay vì thêm border/shadow thừa.
5. **Trạng thái nhất quán toàn app:** xanh dương (`--status-running`) cho đang xử lý, xanh lá (`--status-done`) cho khớp loài tin cậy, hổ phách (`--status-paused`) cho cảnh báo cần kiểm tra, đỏ (`--status-error`) cho loài ngoài CSDL hoặc lỗi thực thi.
6. **Dữ liệu máy móc mang diện mạo monospace:** toàn bộ `Leaf_ID`, tọa độ PCA, giá trị 16D/LBP/HOG, khoảng cách và `Precision@K` dùng `--font-mono` (`Paper Mono`) kèm `font-variant-numeric: tabular-nums`.
7. **Ngôn ngữ nhất quán theo Báo cáo:** dùng đúng thuật ngữ Báo cáo (`Leaf_ID`, `Bộ 1 — Core 16D`, `Bộ 2A — Extended LBP 75D`, `Bộ 2B — Extended HOG 1780D`, `Otsu`, `BiRefNet_lite`). Nút bấm gọi đúng hành động (*"Tìm Top-5 tương đồng"*, *"Lưu vào CSDL"*).
8. **Thân thiện với bảo trì & kiểm chứng:** tách rõ CSS/JS theo màn hình, không file nào vượt 1.000 dòng, mọi thay đổi màu/font/radius đi qua `static/css/tokens.css`.

## 4. Quy chuẩn Form, Layout & Motion

- **App Shell:** Sidebar trái cố định (`240px`, bề mặt `--muted`, đường kẻ `--border`), khung nội dung chính (`--background`) với tiêu đề cố định (`60px`) và vùng cuộn độc lập.
- **Form / Modal Footer:** hành động phụ (`Hủy` / `Đóng`) bên trái, hành động chính (`Lưu vào CSDL` / `Xác nhận`) bên phải trên cùng một hàng căn giữa theo chiều dọc.
- **Mobile Touch Inputs:** ô nhập liệu trên thiết bị cảm ứng dùng tối thiểu `16px` (`--text-base`).
- **Reduced Motion:** tôn trọng `@media (prefers-reduced-motion: reduce)` cho mọi chuyển động.
- **Feedback tại chỗ:** kết quả/lỗi hiển thị trực tiếp trong vùng thao tác (inline banner), không lạm dụng toast.
