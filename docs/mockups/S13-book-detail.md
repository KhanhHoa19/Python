# S13 – Chi tiết sách

**Mục đích:** bấm vào một cuốn sách (ở Kệ Sách, Khám Phá, Gợi Ý) thì **mở trang này trước**, không nhảy thẳng vào Phòng Đọc. Người dùng xem thông tin, mô tả, danh sách chương rồi mới bắt đầu nghe. **Màn phụ, không có nút riêng trên sidebar**; tab đang mở vẫn sáng và nút `← Quay lại` trả về đúng tab đó.

## Bố cục
```
┌ ← Quay lại ───────────────────────────────────────────────────────────┐
│ ┌ bìa ┐  TRINH THÁM                                                    │
│ │     │  Tên sách                                                      │
│ │     │  Thể loại · Tác giả · Số chương · Độ dài (từ) · ~Thời lượng    │
│ └─────┘  Nguồn · Ngày thêm · Tiến độ của bạn                          │
│          [ ▶ Nghe từ đầu / Nghe tiếp / Nghe lại ] [ + Thêm vào kệ ]    │
│          [ 🔔 Theo dõi tác phẩm ] [ 🔔 Theo dõi tác giả ]  (sách hệ thống) │
│          [ ✎ Sửa thông tin ] [ ＋ Thêm chương ]  (chủ sách / admin)     │
│ Giới thiệu                                                             │
│ Mô tả tác phẩm do quản trị viên / người đăng nhập…                     │
│ Danh sách chương (N)                                                   │
│ 1  Mở đầu                      ~120 từ      [ ▶ Nghe từ đây ]          │
│ 2  Chương 1                    …                                       │
└────────────────────────────────────────────────────────────────────────┘
```

## Luật
- Mở từ: **bìa**, **tên sách** hoặc nút `Xem chi tiết` ở thẻ sách của S01, S10, S12.
- `Nghe từ đây` ở mỗi chương mở S03 đúng chương đó; nút chính theo tiến độ (`Nghe từ đầu` chưa nghe, `Nghe tiếp` đang nghe dở, `Nghe lại` đã xong).
- `+ Thêm vào kệ` chỉ hiện với sách hệ thống chưa có trên kệ.
- **Mô tả** là văn bản thuần, tối đa 5000 ký tự, nhập ở S02 (Thêm tài liệu) và hộp thoại Sửa sách (quản trị viên với sách hệ thống, chủ sách với sách riêng). Chưa có mô tả thì hiện `Chưa có mô tả cho sách này.`
- `Theo dõi tác phẩm` / `Theo dõi tác giả` (chỉ sách hệ thống): xem [S14](S14-notifications.md). `＋ Thêm chương` (chủ sách, hoặc admin với sách hệ thống): chọn tệp `.txt/.md/.pdf/.docx` + tên chương (tuỳ chọn); nội dung thành **một chương mới ở cuối**.
- Quyền xem giống các API sách: sách riêng của người khác trả 404.

- **Admin** mở trang này từ `Chi tiết` ở Quản Trị: nút chính là `Nghe thử` (cũng ở mỗi chương), không có `+ Thêm vào kệ` và `Theo dõi`; `← Quay lại` về Quản Trị.

- **Đánh giá & nhận xét** (dưới phần mô tả): điểm trung bình ★ và số lượt; người dùng chọn 1–5 sao + nhận xét (≤ 1000 ký tự), gửi lại thì thay bản cũ, `Xóa đánh giá của tôi`. Admin **không đánh giá**, chỉ đọc và xóa nhận xét không phù hợp (ghi vào nhật ký). Thẻ sách ở Khám Phá / Gợi Ý hiện `★ 4.5 (3)` nếu có đánh giá. `GET /api/books/{id}/reviews` · `PUT|DELETE /api/books/{id}/review` · `DELETE /api/books/{id}/reviews/{user_id}` (admin).
- `Thêm vào bộ sưu tập` mở hộp thoại của [S15](S15-collections.md).

## Trạng thái
`loading` · `error` + `Thử lại` · `empty` (sách không có chương).

## API
`GET /api/books/{id}` → thêm `description`, `estimated_minutes`, `on_shelf`, `progress`, `following_book`, `following_author` (chương lấy từ `GET /api/books/{id}/chapters`) · `PATCH /api/books/{id}` và `POST /api/books/ingest` nhận `description`.
