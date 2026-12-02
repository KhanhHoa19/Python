"""Fill a running system with demo data for the newer features: reviews, collections, goals, follows, pronunciations,
a few notifications and audit-log lines.

    python -m scripts.seed_extras --base http://localhost:5000

Works through the public API (so every rule applies, and the admin's actions reach the audit log) with the quick-login
demo accounts (DEV_QUICK_LOGIN). Safe to run twice: what exists is skipped. Listening sessions (for streaks and charts)
cannot be back-dated through the API: see `scripts/seed_sessions.sql`."""

from __future__ import annotations

import argparse
import io

import httpx

REVIEWS = {  # member -> [(book title, stars, comment)]
    "khanhhoa36": [
        ("Vụ Án Chiếc Đồng Hồ Ngưng Chạy", 5, "Cốt truyện chặt chẽ, đoạn kết bất ngờ. Giọng đọc rất hợp với không khí trinh thám."),
        ("Hòn Đảo Không Có Trên Bản Đồ", 4, "Phiêu lưu cuốn hút, nhưng chương giữa hơi dài."),
        ("Trí Tuệ Nhân Tạo Cho Mọi Nhà", 4, "Giải thích AI dễ hiểu, nghe lúc đi làm rất tiện."),
        ("Mười Phút Mỗi Sáng", 5, "Ngắn gọn, đúng thứ mình cần để bắt đầu ngày mới."),
    ],
    "xuanhai18": [
        ("Vụ Án Chiếc Đồng Hồ Ngưng Chạy", 4, "Hay, nhưng mình đoán ra thủ phạm từ giữa truyện."),
        ("Trí Tuệ Nhân Tạo Cho Mọi Nhà", 5, "Nên nghe cho ai mới làm quen với công nghệ."),
        ("Học Cách Nói Không", 3, "Nội dung ổn, vài ví dụ hơi quen thuộc."),
        ("Khi Ta Lo Lắng", 5, "Nhẹ nhàng, đọc xong thấy bình tĩnh hơn."),
    ],
}
FEATURED = {  # admin's public collections
    "Trinh thám đêm mưa": ("Những vụ án khó đoán cho một buổi tối yên tĩnh.", ["Vụ Án Chiếc Đồng Hồ Ngưng Chạy", "Một Mã Trong Phòng Kín", "Căn Phòng Cuối Hành Lang", "Bóng Người Dưới Mưa"]),
    "Công nghệ cho người bận rộn": ("Hiểu nhanh những khái niệm công nghệ quanh ta.", ["Trí Tuệ Nhân Tạo Cho Mọi Nhà", "Internet Hoạt Động Thế Nào", "Lập Trình Từ Con Số Không"]),
    "Phát triển bản thân mỗi ngày": ("Sách ngắn, nghe mỗi sáng.", ["Mười Phút Mỗi Sáng", "Thói Quen Nhỏ Thay Đổi Lớn", "Học Cách Nói Không", "Khi Ta Lo Lắng"]),
}
PRIVATE = {  # member -> {collection: (description, [titles])}
    "khanhhoa36": {"Đọc dần mùa đông": ("Những cuốn nghe trước khi ngủ.", ["Hòn Đảo Không Có Trên Bản Đồ", "Mưa Hoa Gạo Cuối Làng", "Thư Gửi Mùa Thu"])},
    "xuanhai18": {"Nghe khi đi làm": ("Ngắn, nhẹ, dễ nghe trên đường.", ["Mười Phút Mỗi Sáng", "Internet Hoạt Động Thế Nào"])},
}
GOALS = {"khanhhoa36": 30, "xuanhai18": 15}
FAVORITES = {"khanhhoa36": ["trinh-tham", "phieu-luu", "tinh-cam"], "xuanhai18": ["khoa-hoc", "cong-nghe", "ky-nang-song"]}
FOLLOW_AUTHOR = {"khanhhoa36": "Vụ Án Chiếc Đồng Hồ Ngưng Chạy", "xuanhai18": "Mười Phút Mỗi Sáng"}  # the author of this book
FOLLOW_BOOK = {"khanhhoa36": "Hòn Đảo Không Có Trên Bản Đồ", "xuanhai18": "Trí Tuệ Nhân Tạo Cho Mọi Nhà"}
PRONUNCIATIONS = {"TTS": "tê tê ét", "AI": "ây ai", "API": "ây pi ai", "MySQL": "mai ét kiu eo", "Wi-Fi": "oai phai"}
NEW_BOOK = ("Chuyến Tàu Đêm", "Đỗ Minh Khôi", "trinh-tham",
            "Chương 1\n\nChuyến tàu cuối cùng rời ga lúc nửa đêm. Trong toa số bảy, một hành khách đã không còn thở.\n\n"
            "Chương 2\n\nThám tử Lâm lên tàu ở ga kế tiếp. Anh nhận ra chiếc đồng hồ trên tay nạn nhân đã dừng đúng mười hai giờ.")
EXTRA_CHAPTER = "Chiều hôm sau, tàu đến ga cuối. Mọi hành khách vẫn phải ở lại toa để trả lời từng câu hỏi của thám tử Lâm."


def login(base: str, username: str, password: str) -> httpx.Client:
    anon = httpx.Client(base_url=base, timeout=60)
    response = anon.post("/api/auth/login", json={"username": username, "password": password})
    response.raise_for_status()
    return httpx.Client(base_url=base, headers={"Authorization": f"Bearer {response.json()['access_token']}"}, timeout=120)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://localhost:5000")
    args = parser.parse_args()
    accounts = httpx.get(f"{args.base}/api/auth/demo-accounts", timeout=30).json()
    accounts = accounts if isinstance(accounts, list) else accounts["accounts"]
    password = {a["username"]: a["password"] for a in accounts}
    admin = login(args.base, next(a["username"] for a in accounts if a["role"] == "admin"), next(a["password"] for a in accounts if a["role"] == "admin"))
    members = {name: login(args.base, name, password[name]) for name in REVIEWS}

    books = {b["title"]: b for b in admin.get("/api/books/explore?limit=500").json()}
    category_ids = {c["slug"]: c["id"] for c in admin.get("/api/categories").json()}

    def book_id(title: str) -> int | None:
        return books[title]["id"] if title in books else None

    # -- pronunciations (audit lines come with them)
    have = {p["word"].lower() for p in admin.get("/api/admin/pronunciations").json()}
    for word, spoken in PRONUNCIATIONS.items():
        if word.lower() not in have:
            admin.post("/api/admin/pronunciations", json={"word": word, "spoken": spoken}).raise_for_status()
    print(f"pronunciations: {len(PRONUNCIATIONS)} in the lexicon")

    # -- members: favourite categories, goals, follows
    for name, client in members.items():
        prefs = client.get("/api/recommendations").json()
        if not prefs.get("favorite_categories"):
            client.put("/api/recommendations/preferences", json={"favorite_categories": FAVORITES[name], "onboarded": True}).raise_for_status()
        client.put("/api/goals", json={"goal_minutes": GOALS[name]}).raise_for_status()
        for kind, title in (("author", FOLLOW_AUTHOR[name]), ("book", FOLLOW_BOOK[name])):
            if book_id(title):
                client.put(f"/api/books/{book_id(title)}/follow", json={"kind": kind, "following": True}).raise_for_status()
    print("members: goals, favourite categories and follows set")

    # -- a new book and a new chapter: the bell rings for followers (only the first time)
    title, author, category, text = NEW_BOOK
    if title not in books:
        made = admin.post("/api/books/ingest", files={"file": (f"{title}.txt", io.BytesIO(text.encode()))},
                          data={"title": title, "author": author, "category_id": str(category_ids[category]), "is_public": "true"})
        made.raise_for_status()
        new_id = made.json()["book_id"]
        for client in members.values():
            client.put(f"/api/books/{new_id}/follow", json={"kind": "book", "following": True}).raise_for_status()
        admin.patch(f"/api/books/{new_id}", json={"description": "Một vụ án trên chuyến tàu đêm, và chiếc đồng hồ dừng đúng nửa đêm."}).raise_for_status()
        admin.post(f"/api/books/{new_id}/chapters", files={"file": ("c3.txt", io.BytesIO(EXTRA_CHAPTER.encode()))}, data={"title": "Chương 3"}).raise_for_status()
        books[title] = {"id": new_id}
        print(f"new book '{title}' with a new chapter: followers notified")
    news = "Chào mừng phiên bản mới"
    if not any(e["target"] == news for e in admin.get("/api/admin/audit?limit=500").json()):
        admin.post("/api/admin/announcements", json={"title": news, "body": "Bạn có thể đặt mục tiêu nghe mỗi ngày, tìm trong sách, đánh giá sao và gom sách vào bộ sưu tập."}).raise_for_status()
        print("announcement sent")

    # -- reviews
    done = 0
    for name, items in REVIEWS.items():
        for title, stars, comment in items:
            if book_id(title) and not members[name].get(f"/api/books/{book_id(title)}/reviews").json()["mine"]:
                members[name].put(f"/api/books/{book_id(title)}/review", json={"rating": stars, "comment": comment}).raise_for_status()
                done += 1
    print(f"reviews: {done} written")

    # -- collections
    def fill(client: httpx.Client, name: str, description: str, titles: list[str]) -> None:
        mine = {c["name"]: c for c in client.get("/api/collections").json() if c["is_mine"]}
        collection = mine.get(name) or client.post("/api/collections", json={"name": name, "description": description}).json()
        for title in titles:
            if book_id(title):
                client.put(f"/api/collections/{collection['id']}/books/{book_id(title)}").raise_for_status()

    for name, (description, titles) in FEATURED.items():
        fill(admin, name, description, titles)
    for member, groups in PRIVATE.items():
        for name, (description, titles) in groups.items():
            fill(members[member], name, description, titles)
    print(f"collections: {len(FEATURED)} featured, {sum(len(g) for g in PRIVATE.values())} private")


if __name__ == "__main__":
    main()
