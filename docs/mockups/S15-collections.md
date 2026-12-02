# S15 – Bộ Sưu Tập

**Mục đích:** gom sách thành danh sách. Người dùng tự tạo **bộ sưu tập riêng**; admin tạo **bộ sưu tập nổi bật** (công khai) hiện cho mọi người. **Một tab** trong sidebar của người nghe (*Bộ Sưu Tập*, sau *Kệ Sách Của Tôi*); admin quản lý ở *Quản Trị › Bộ sưu tập* (cùng giao diện).

## Bố cục
```
┌ Bộ Sưu Tập ─────────────────────────────────── [ + Tạo bộ sưu tập ] ┐
│ Của tôi (2)                                                          │
│ ▤ Mùa hè · 3 sách                                                    │
│ Nổi bật (1)                                                          │
│ ▤ Trinh thám mùa hè · 5 sách · Quản trị viên                         │
└──────────────────────────────────────────────────────────────────────┘
Bấm một bộ sưu tập → [ ← Quay lại ]  Tên · mô tả · N sách   [ ✎ Sửa ] [ 🗑 ]
                      mỗi sách: bìa/tên (mở S13) · tác giả · thể loại       [ ✕ bỏ ra ]
```

## Luật
- Thêm sách: ở trang chi tiết sách (S13) bấm `Thêm vào bộ sưu tập` → hộp thoại tick/bỏ tick từng bộ sưu tập, hoặc gõ tên để **tạo mới và thêm luôn**.
- Bộ sưu tập riêng chỉ **chủ sở hữu** thấy (người khác gặp `404`) và chứa được sách họ xem được (sách hệ thống hoặc sách của chính họ). Tối đa 50 bộ sưu tập riêng mỗi người.
- **Chỉ admin công khai được.** Admin không có danh sách riêng: mọi bộ sưu tập admin tạo đều là nổi bật. Bộ sưu tập nổi bật **chỉ nhận sách công khai**; sách bị gỡ công khai thì tự biến mất khỏi danh sách đó.
- Người dùng sửa/xóa bộ sưu tập của mình; admin sửa/xóa bộ sưu tập nổi bật. Xóa bộ sưu tập không xóa sách. Xóa sách thì sách bị bỏ khỏi mọi bộ sưu tập.

## Trạng thái
`loading` · `empty`: `Chưa có bộ sưu tập nào.` / `Bộ sưu tập này chưa có sách.` · `error` + `Thử lại`.

## API
`GET /api/collections[?book_id=]` (`has_book` cho từng bộ sưu tập) · `POST /api/collections` · `GET|PATCH|DELETE /api/collections/{id}` · `PUT|DELETE /api/collections/{id}/books/{book_id}`.
