# Quy tắc Dự án CBLIR (`hcsdlpt`)

## 1. Tự động ghi Changelog cho Thay đổi Tính năng
- Sau mỗi lần **thêm tính năng mới hoặc nâng cấp tính năng/thuật toán** trong dự án, tự động tạo một file Markdown chi tiết trong thư mục `changelogs/` theo quy ước tên:
  - `changelogs/YYYY-MM-DD_<ten-thay-doi-ngan>.md` (ví dụ: `changelogs/2026-11-29_orientation-alignment-block-weights.md`).
- **Bỏ qua (không cần tạo file):** các lần sửa lỗi nhỏ (fix bug), chỉnh chính tả hoặc tinh chỉnh nhỏ không thay đổi tính năng.
- **Cấu trúc bắt buộc của mỗi file changelog:**
  1. **Ngày/tháng/năm** (`DD/MM/YYYY`) và tên tính năng.
  2. **Mục tiêu & Lý do thay đổi.**
  3. **Chi tiết thay đổi theo từng file** (đường dẫn file, mô tả ngắn gọn logic/UI đã thêm hoặc sửa).
  4. **Kết quả kiểm chứng** (lệnh test đã chạy, số liệu đối chứng trước–sau nếu có).

## 2. Tuân thủ Thiết kế & Đặc trưng Báo cáo
- Mọi thay đổi UI phải tuân thủ `DESIGN.md`, dùng token từ `static/css/tokens.css` (không hardcode màu/font-size) và vượt qua `node scripts/check-token-gates.mjs`.
- Đặc trưng trích rút và lược đồ CSDL bám sát báo cáo `report/Báo_cáo_CSDL_ĐPT_yêu_cầu_1_và_2_lop2_nhom1.docx`.
