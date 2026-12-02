# S14 – Chuông thông báo

**Mục đích:** báo cho người dùng khi sách hoặc tác giả họ **theo dõi** có tin mới. **Không phải một tab**: chiếc chuông nằm ở **góc trên bên phải** của mọi màn hình (sau khi đăng nhập), bấm vào thì danh sách thông báo **thả xuống**.

## Bố cục
```
                                                        ┌───┐
                                                        │ 🔔 ③│  ← số đỏ = thông báo chưa đọc (99+ nếu nhiều; ẩn khi bằng 0)
                                      ┌ Thông báo ── [Đánh dấu tất cả đã đọc] ┐
                                      │ 📚 Chương mới: Truyện dài          ● │  ← chưa đọc: nền nhạt + chấm đỏ
                                      │    Chương hai · 5 phút trước          │
                                      │ 🆕 Sách mới của Nam Cao            ● │
                                      │    Sách hai · 2 giờ trước             │
                                      │ 📚 Chương mới: …  (đã đọc: nền thường) │
                                      └───────────────────────────────────────┘
```

## Luật
- **Theo dõi** ở trang chi tiết sách (S13), chỉ với **sách hệ thống (công khai)**: `Theo dõi tác phẩm` (nhận tin chương mới) và `Theo dõi tác giả` (nhận tin sách mới của tác giả; không có khi tác giả chưa rõ). Bấm lại để bỏ theo dõi.
- **Khi nào có thông báo** (người thực hiện thay đổi **không** nhận thông báo của chính mình):
  | Biểu tượng | Sự kiện | Ai nhận | Nội dung |
  |---|---------|---------|----------|
  | 🆕 | Sách hệ thống mới (admin đăng, hoặc công khai một sách) | người theo dõi tác giả; người có thể loại sách đó trong *thể loại yêu thích* (Gợi Ý). Một người chỉ nhận **một** thông báo | `Sách mới của {tác giả}` hoặc `Sách mới thể loại {tên}` · tên sách |
  | 📚 | Thêm chương vào sách hệ thống (nút `Thêm chương` ở S13) | người theo dõi sách | `Chương mới: {sách}` · tên chương |
  | 🔄 | Sách hệ thống đổi **mô tả** hoặc **ảnh bìa** (đổi tên không tính) | người theo dõi sách | `Cập nhật: {sách}` · `Mô tả mới` / `Ảnh bìa mới` |
  | 🎧 | Sách **nghe dở** đã ≥ 3 ngày chưa nghe tiếp | chính người đang nghe dở | `Nghe tiếp nào?` · `Bạn đang nghe dở “{sách}”, đã N ngày chưa nghe tiếp.` Mỗi lần dừng nghe chỉ nhắc **một** lần; nghe lại rồi bỏ dở thì nhắc lại |
  | 📢 | Admin gửi ở *Quản Trị › Thông báo*, hoặc admin công khai một giọng hệ thống mới (`Giọng đọc mới`) | mọi tài khoản khác | tiêu đề + nội dung admin nhập |
- Bấm một thông báo → đánh dấu đã đọc và **mở trang chi tiết sách** (S13). `Đánh dấu tất cả đã đọc` xoá số đỏ.
- Bell tự cập nhật mỗi **60 giây** (web: chỉ khi tab đang hiện) và mỗi lần mở danh sách. Bấm ra ngoài hoặc `Esc` để đóng.
- Hiện **30 thông báo mới nhất**. Xoá sách thì thông báo và lượt theo dõi của sách đó cũng mất. Mỗi người chỉ thấy và chỉ đọc được thông báo của mình.

## Trạng thái
`empty`: `Chưa có thông báo. Bấm “Theo dõi” ở trang chi tiết một tác phẩm hoặc tác giả để nhận tin mới.` · lỗi mạng: chuông giữ nguyên số cũ, không báo lỗi.

## API
`GET /api/notifications?limit=` (đồng thời tạo nhắc nghe tiếp nếu có) → `{unread, items[{id, kind: new_book|new_chapter|book_update|resume|system, title, body, book_id, is_read, created_at}]}` · `POST /api/notifications/read` (`{ids: [..]}` hoặc `{ids: null}` = tất cả; id của người khác bị bỏ qua) · `POST /api/admin/announcements` (`{title, body}`, admin) → `{sent}` · `PUT /api/books/{id}/follow` (`{kind: book|author, following}`; sách riêng → 400) · `POST /api/books/{id}/chapters` (file + `title`; admin với sách hệ thống, chủ sách với sách riêng) · `GET /api/books/{id}` có thêm `following_book`, `following_author`.
