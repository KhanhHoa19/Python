"""S13 – Chi tiết sách: cover and facts, the description its author wrote, the chapter list; "Nghe" starts from here."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from ui import theme
from ui.common import AppContext, LatestRequest, error_text
from ui.dialogs import AddChapterDialog, AddToCollectionDialog, EditBookDialog
from ui.images import CoverView
from ui.viewmodels import (
    describe_chapter_row,
    format_datetime,
    format_duration,
    format_number,
    play_label,
    stars_text,
)


class BookDetailTab(ctk.CTkScrollableFrame):
    def __init__(self, master: tk.Misc, ctx: AppContext):
        super().__init__(master, fg_color="transparent")
        self.ctx = ctx
        self.book_id: int | None = None
        self.book: dict[str, Any] = {}
        self.chapters: list[dict[str, Any]] = []
        self._requests = LatestRequest()
        self.columnconfigure(0, weight=1)

    # -- data ---------------------------------------------------------------------------------------------

    def show(self, book_id: int) -> None:
        self.book_id = book_id
        self.refresh()

    def refresh(self) -> None:
        if self.book_id is None:
            return
        book_id = self.book_id
        self._message("Đang tải…")
        token = self._requests.start()
        self.ctx.ui.run_in_thread(
            lambda: (self.ctx.api.get_book(book_id), self.ctx.api.get_chapters(book_id)),
            self._requests.wrap(token, self._loaded),
            self._requests.wrap(token, lambda exc: self._message(error_text(exc), error=True)))

    def _loaded(self, result: tuple[dict[str, Any], list[dict[str, Any]]]) -> None:
        self.book, self.chapters = result
        self._draw()

    def _clear(self) -> None:
        for child in self.winfo_children():
            child.destroy()

    def _message(self, text: str, error: bool = False) -> None:
        self._clear()
        self._back_button().grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(self, text=text, text_color=theme.DANGER if error else theme.TEXT_2, wraplength=700).grid(row=1, column=0, pady=40)
        if error:
            ctk.CTkButton(self, text="Thử lại", width=100, command=self.refresh).grid(row=2, column=0)

    def _back_button(self) -> ctk.CTkButton:
        return ctk.CTkButton(self, text="← Quay lại", width=110, height=30, command=self.ctx.app.close_book_detail, **theme.GHOST)

    # -- drawing --------------------------------------------------------------------------------------------

    def _can_edit(self) -> bool:
        return bool(self.book.get("is_mine")) or (self.ctx.user.get("role") == "admin" and bool(self.book.get("is_public")))

    def _draw(self) -> None:
        book = self.book
        self._clear()
        self._back_button().grid(row=0, column=0, sticky="w", pady=(0, 12))
        hero = ctk.CTkFrame(self, fg_color="transparent")
        hero.grid(row=1, column=0, sticky="ew")
        hero.columnconfigure(1, weight=1)
        CoverView(hero, self.ctx, book["title"], book.get("cover_url"), size=(210, 280)).grid(row=0, column=0, padx=(0, 28), sticky="n")

        info = ctk.CTkFrame(hero, fg_color="transparent")
        info.grid(row=0, column=1, sticky="nsew")
        category = (book.get("category") or {}).get("name")
        if category:
            ctk.CTkLabel(info, text=category.upper(), anchor="w", text_color=theme.ACCENT, font=theme.font(11, "bold")).pack(fill="x")
        ctk.CTkLabel(info, text=book["title"], anchor="w", justify="left", wraplength=560, font=theme.font(26, "bold")).pack(fill="x")
        author = book.get("author") if book.get("author") and book["author"] != "Unknown" else ""
        if author:
            ctk.CTkLabel(info, text=author, anchor="w", text_color=theme.MUTED, font=theme.font(14)).pack(fill="x")

        if book.get("rating_count"):
            ctk.CTkLabel(info, text=f"{stars_text(book['rating_average'])} {book['rating_average']} ({book['rating_count']} đánh giá)", anchor="w",
                         text_color=theme.ACCENT).pack(fill="x")
        progress = book.get("progress") or {}
        facts = [
            ("Thể loại", category or "Chưa phân loại"), ("Tác giả", author or "Không rõ"),
            ("Số chương", format_number(book["total_chapters"])), ("Độ dài", f"{format_number(book['total_words'])} từ"),
            ("Thời lượng nghe", format_duration(book["estimated_minutes"]) if book.get("estimated_minutes") else "—"),
            ("Nguồn", "Sách hệ thống" if book.get("is_public") else "Sách của bạn"),
            ("Ngày thêm", format_datetime(book.get("created_at")) if book.get("created_at") else "—"),
        ]
        if progress.get("completion_percentage"):
            facts.append(("Tiến độ của bạn", f"{progress['completion_percentage']:.0f}%"))
        grid = ctk.CTkFrame(info, fg_color="transparent")
        grid.pack(fill="x", pady=(10, 4))
        for row, (label, value) in enumerate(facts):
            ctk.CTkLabel(grid, text=label, anchor="w", text_color=theme.MUTED, width=130).grid(row=row, column=0, sticky="w", pady=1)
            ctk.CTkLabel(grid, text=value, anchor="w", font=theme.font(13, "bold")).grid(row=row, column=1, sticky="w", padx=8, pady=1)

        buttons = ctk.CTkFrame(info, fg_color="transparent")
        buttons.pack(fill="x", pady=(10, 0))
        admin = self.ctx.user.get("role") == "admin"  # an administrator previews: nothing goes on a shelf, nothing is followed
        ctk.CTkButton(buttons, text="▶ Nghe thử" if admin else f"▶ {play_label(progress.get('status'))}", width=150, height=38,
                      command=lambda: self._listen(None)).pack(side="left")
        if not book.get("on_shelf") and not admin:
            ctk.CTkButton(buttons, text="+ Thêm vào kệ", width=130, height=38, command=self._add_only, **theme.SECONDARY).pack(side="left", padx=8)
        if book.get("is_public") or not admin:
            ctk.CTkButton(buttons, text="▤ Thêm vào bộ sưu tập", width=170, height=38, command=self._collect, **theme.SECONDARY).pack(side="left", padx=8)
        if self._can_edit():
            ctk.CTkButton(buttons, text="✎ Sửa thông tin", width=140, height=38, command=self._edit, **theme.SECONDARY).pack(side="left")
            ctk.CTkButton(buttons, text="＋ Thêm chương", width=140, height=38, command=self._add_chapter, **theme.SECONDARY).pack(side="left", padx=8)
        if book.get("is_public") and not admin:
            follow = ctk.CTkFrame(info, fg_color="transparent")
            follow.pack(fill="x", pady=(8, 0))
            for kind, on, label_on, label_off in (("book", book.get("following_book"), "🔕 Đang theo dõi tác phẩm", "🔔 Theo dõi tác phẩm"),
                                                   ("author", book.get("following_author"), "🔕 Đang theo dõi tác giả", "🔔 Theo dõi tác giả")):
                if kind == "author" and not author:
                    continue
                ctk.CTkButton(follow, text=label_on if on else label_off, width=210, height=34,
                              command=lambda k=kind, now=bool(on): self._follow(k, not now),
                              **({} if on else theme.SECONDARY)).pack(side="left", padx=(0, 8))

        self._section("Mô tả tác phẩm", 2)
        description = book.get("description") or ""
        ctk.CTkLabel(self, text=description or ("Chưa có mô tả cho tác phẩm này." + (" Bấm “Sửa thông tin” để thêm." if self._can_edit() else "")),
                     anchor="w", justify="left", wraplength=860, font=theme.font(14, serif=bool(description)),
                     text_color=theme.TEXT if description else theme.MUTED).grid(row=3, column=0, sticky="ew", padx=4)

        self.reviews_box = ctk.CTkFrame(self, fg_color="transparent")
        self.reviews_box.grid(row=4, column=0, sticky="ew")
        self.reviews_box.columnconfigure(0, weight=1)
        self._load_reviews()

        self._section(f"Danh sách chương ({len(self.chapters)})", 5)
        current = self._current_chapter(progress)
        for index, chapter in enumerate(self.chapters):
            lit = chapter["chapter_index"] == current
            row = ctk.CTkFrame(self, corner_radius=10, fg_color=theme.ACCENT_SOFT if lit else "transparent")
            row.grid(row=6 + index, column=0, sticky="ew", pady=1)
            row.columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=str(chapter["chapter_index"]), width=36, anchor="e", text_color=theme.MUTED).grid(row=0, column=0, padx=(8, 8), pady=8)
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.grid(row=0, column=1, sticky="w")
            ctk.CTkLabel(text, text=chapter["title"], anchor="w", justify="left", wraplength=620, font=theme.font(13, "bold")).pack(fill="x")
            ctk.CTkLabel(text, text=describe_chapter_row(chapter) + (" · đang nghe dở" if lit else ""), anchor="w",
                         text_color=theme.MUTED, font=theme.font(11)).pack(fill="x")
            ctk.CTkButton(row, text="▶ Nghe thử" if admin else "▶ Nghe từ đây", width=116, height=30, command=lambda c=chapter: self._listen(c["start_sentence_index"]),
                          **theme.SECONDARY).grid(row=0, column=2, padx=10)

    def _section(self, title: str, row: int, parent: tk.Misc | None = None) -> None:
        ctk.CTkLabel(parent or self, text=title, anchor="w", font=theme.font(16, "bold")).grid(row=row, column=0, sticky="ew", pady=(22, 6), padx=4)

    def _current_chapter(self, progress: dict[str, Any]) -> int | None:
        if not progress.get("completion_percentage") or not self.chapters:
            return None
        index = int(progress.get("current_sentence_index") or 0)
        found = next((c for c in self.chapters if c["start_sentence_index"] <= index <= c["end_sentence_index"]), None)
        return (found or self.chapters[-1])["chapter_index"]

    # -- actions ------------------------------------------------------------------------------------------------

    def _listen(self, start_index: int | None) -> None:
        book = self.book

        def work() -> None:
            if not book.get("on_shelf") and self.ctx.user.get("role") != "admin":
                self.ctx.api.add_to_shelf(book["id"])  # listening to a system book puts it on the shelf, as before

        self.ctx.ui.run_in_thread(work, lambda _r: self.ctx.app.open_in_reader(book["id"], book["title"], start_index),
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _add_only(self) -> None:
        book = self.book

        def done(_r: Any) -> None:
            self.ctx.app.toast(f'Đã thêm "{book["title"]}" vào kệ.')
            self.refresh()

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.add_to_shelf(book["id"]), done, lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _edit(self) -> None:
        EditBookDialog(self, self.ctx, self.book, on_saved=lambda _saved: self.refresh())

    def _follow(self, kind: str, following: bool) -> None:
        book = self.book

        def done(_r: Any) -> None:
            self.ctx.app.toast(("Đã theo dõi tác phẩm: có chương mới sẽ báo ở chuông." if kind == "book" else f"Đã theo dõi tác giả {book['author']}.")
                               if following else "Đã bỏ theo dõi.")
            self.refresh()

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.set_follow(book["id"], kind, following), done,
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _add_chapter(self) -> None:
        def added(chapter: dict[str, Any]) -> None:
            self.ctx.app.toast(f'Đã thêm chương "{chapter["title"]}".')
            self.refresh()

        AddChapterDialog(self, self.ctx, self.book, on_done=added)

    # -- đánh giá & nhận xét ---------------------------------------------------------------------------------------

    def _load_reviews(self) -> None:
        book_id = self.book["id"]
        self.ctx.ui.run_in_thread(lambda: self.ctx.api.reviews(book_id),
                                  lambda data: self.book.get("id") == book_id and self._show_reviews(data), lambda _exc: None)

    def _show_reviews(self, data: dict[str, Any]) -> None:
        if not self.reviews_box.winfo_exists():
            return
        for child in self.reviews_box.winfo_children():
            child.destroy()
        self.review_data = data
        admin = self.ctx.user.get("role") == "admin"
        self._rating = (data.get("mine") or {}).get("rating", 0)
        average = f"   {stars_text(data['average'])} {data['average']} ({data['count']})" if data["average"] is not None else ""
        self._section("Đánh giá & nhận xét" + average, 0, parent=self.reviews_box)
        row = 1
        if not admin:
            form = ctk.CTkFrame(self.reviews_box, fg_color="transparent")
            form.grid(row=row, column=0, sticky="ew", padx=4)
            row += 1
            stars = ctk.CTkFrame(form, fg_color="transparent")
            stars.pack(anchor="w")
            self.star_buttons = [ctk.CTkButton(stars, text="☆", width=34, height=34, font=theme.font(20), command=lambda n=n: self._pick_star(n), **theme.GHOST)
                                 for n in range(1, 6)]
            for button in self.star_buttons:
                button.pack(side="left")
            self._paint_stars()
            self.comment_box = ctk.CTkTextbox(form, height=64, wrap="word")
            self.comment_box.pack(fill="x", pady=(4, 4))
            self.comment_box.insert("1.0", (data.get("mine") or {}).get("comment", ""))
            actions = ctk.CTkFrame(form, fg_color="transparent")
            actions.pack(anchor="w")
            ctk.CTkButton(actions, text="Cập nhật" if data.get("mine") else "Gửi đánh giá", width=120, command=self._save_review).pack(side="left")
            if data.get("mine"):
                ctk.CTkButton(actions, text="Xóa đánh giá của tôi", width=170, command=self._delete_review, **theme.GHOST).pack(side="left", padx=6)
        if not data["items"]:
            ctk.CTkLabel(self.reviews_box, text="Chưa có đánh giá nào.", anchor="w", text_color=theme.MUTED).grid(row=row, column=0, sticky="w", padx=4, pady=6)
        for item in data["items"]:
            card = ctk.CTkFrame(self.reviews_box, corner_radius=10, fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER)
            card.grid(row=row, column=0, sticky="ew", pady=2)
            row += 1
            card.columnconfigure(0, weight=1)
            head = f"{item['user_name']}   {stars_text(item['rating'])}   {format_datetime(item['updated_at'])}"
            ctk.CTkLabel(card, text=head, anchor="w", font=theme.font(12, "bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))
            if item["comment"]:
                ctk.CTkLabel(card, text=item["comment"], anchor="w", justify="left", wraplength=760).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))
            if admin:
                ctk.CTkButton(card, text="🗑", width=36, command=lambda i=item: self._remove_review(i), **theme.DANGER_BUTTON).grid(row=0, column=1, rowspan=2, padx=8)

    def _pick_star(self, n: int) -> None:
        self._rating = n
        self._paint_stars()

    def _paint_stars(self) -> None:
        for index, button in enumerate(self.star_buttons, start=1):
            button.configure(text="★" if index <= self._rating else "☆", text_color=theme.ACCENT if index <= self._rating else theme.MUTED)

    def _review_done(self, message: str) -> None:
        self.ctx.app.toast(message)
        self.refresh()

    def _save_review(self) -> None:
        if not self._rating:
            self.ctx.app.toast("Hãy chọn số sao.")
            return
        book_id, rating, comment = self.book["id"], self._rating, self.comment_box.get("1.0", "end").strip()
        self.ctx.ui.run_in_thread(lambda: self.ctx.api.save_review(book_id, rating, comment), lambda _r: self._review_done("Đã lưu đánh giá."),
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _delete_review(self) -> None:
        book_id = self.book["id"]
        self.ctx.ui.run_in_thread(lambda: self.ctx.api.delete_my_review(book_id), lambda _r: self._review_done("Đã xóa đánh giá."),
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _remove_review(self, item: dict[str, Any]) -> None:
        book_id = self.book["id"]
        self.ctx.ui.run_in_thread(lambda: self.ctx.api.remove_review(book_id, item["user_id"]), lambda _r: self._review_done("Đã xóa nhận xét."),
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _collect(self) -> None:
        AddToCollectionDialog(self, self.ctx, self.book)
