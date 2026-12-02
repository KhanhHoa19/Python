"""S15 – Bộ sưu tập: a member's own lists of books, and the public ones the administrators curate.
Used as a member's tab and, with `embedded=True`, as a section of Quản Trị."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from ui import theme
from ui.common import AppContext, LatestRequest, error_text
from ui.dialogs import CollectionDialog
from ui.viewmodels import can_edit_collection, format_number


class CollectionsView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, ctx: AppContext, embedded: bool = False):
        super().__init__(master, fg_color="transparent")
        self.ctx = ctx
        self.embedded = embedded
        self.admin = ctx.user.get("role") == "admin"
        self.open_id: int | None = None
        self.detail: dict[str, Any] = {}
        self._requests = LatestRequest()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.grid(row=0, column=0, sticky="w")
        if not embedded:
            ctk.CTkLabel(titles, text="Bộ Sưu Tập", anchor="w", font=theme.font(26, "bold")).pack(anchor="w")
        ctk.CTkLabel(titles, text="Bộ sưu tập nổi bật hiện cho mọi người." if self.admin else "Gom sách thành danh sách riêng, và xem các bộ sưu tập nổi bật.",
                     anchor="w", text_color=theme.MUTED).pack(anchor="w")
        self.new_btn = ctk.CTkButton(header, text="+ Tạo bộ sưu tập", command=lambda: self._edit(None))
        self.new_btn.grid(row=0, column=1, sticky="e")
        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list.grid(row=1, column=0, sticky="nsew")
        self.list.columnconfigure(0, weight=1)

    # -- data ---------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        self._message("Đang tải…")
        token = self._requests.start()
        if self.open_id is None:
            self.ctx.ui.run_in_thread(self.ctx.api.collections, self._requests.wrap(token, self._show_list), self._requests.wrap(token, self._failed))
        else:
            collection_id = self.open_id
            self.ctx.ui.run_in_thread(lambda: self.ctx.api.collection(collection_id), self._requests.wrap(token, self._show_detail), self._requests.wrap(token, self._failed))

    def _failed(self, exc: Exception) -> None:
        self._message(error_text(exc), error=True)

    def _clear(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()

    def _message(self, text: str, error: bool = False) -> None:
        self._clear()
        ctk.CTkLabel(self.list, text=text, text_color=theme.DANGER if error else theme.TEXT_2, wraplength=700).grid(row=0, column=0, pady=40)
        if error:
            ctk.CTkButton(self.list, text="Thử lại", width=100, command=self.refresh).grid(row=1, column=0)

    def _group(self, row: int, title: str, items: list[dict[str, Any]]) -> int:
        ctk.CTkLabel(self.list, text=f"{title} ({len(items)})", anchor="w", font=theme.font(16, "bold")).grid(row=row, column=0, sticky="ew", pady=(14, 4), padx=4)
        if not items:
            ctk.CTkLabel(self.list, text="Chưa có bộ sưu tập nào.", anchor="w", text_color=theme.MUTED).grid(row=row + 1, column=0, sticky="w", padx=4)
            return row + 2
        for offset, collection in enumerate(items, start=1):
            card = ctk.CTkFrame(self.list, corner_radius=10, fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER, cursor="hand2")
            card.grid(row=row + offset, column=0, sticky="ew", pady=3)
            card.columnconfigure(0, weight=1)
            name = ctk.CTkLabel(card, text=f"▤ {collection['name']}", anchor="w", font=theme.font(14, "bold"))
            name.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))
            owner = f" · {collection['owner_name']}" if collection.get("owner_name") and not collection["is_mine"] else ""
            meta = ctk.CTkLabel(card, text=f"{collection['book_count']} sách{owner}", anchor="w", text_color=theme.MUTED)
            meta.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))
            for widget in (card, name, meta):
                widget.bind("<Button-1>", lambda _e, c=collection: self._open(c["id"]))
        return row + len(items) + 1

    def _show_list(self, collections: list[dict[str, Any]]) -> None:
        self._clear()
        self.new_btn.grid()
        if self.admin:
            self._group(0, "Bộ sưu tập nổi bật", [c for c in collections if c["is_public"]])
            return
        row = self._group(0, "Của tôi", [c for c in collections if c["is_mine"]])
        self._group(row, "Nổi bật", [c for c in collections if c["is_public"]])

    def _open(self, collection_id: int | None) -> None:
        self.open_id = collection_id
        self.refresh()

    def _show_detail(self, detail: dict[str, Any]) -> None:
        self.detail = detail
        self._clear()
        self.new_btn.grid_remove()
        ctk.CTkButton(self.list, text="← Quay lại", width=110, height=30, command=lambda: self._open(None), **theme.GHOST).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(self.list, text=detail["name"] + ("   [Nổi bật]" if detail["is_public"] else ""), anchor="w", font=theme.font(22, "bold")).grid(row=1, column=0, sticky="w", padx=4, pady=(8, 0))
        info = f"{detail['book_count']} sách" + (f" · do {detail['owner_name']} tuyển chọn" if detail.get("owner_name") else "")
        ctk.CTkLabel(self.list, text=(detail["description"] + "\n" if detail["description"] else "") + info, anchor="w", justify="left", text_color=theme.MUTED,
                     wraplength=760).grid(row=2, column=0, sticky="w", padx=4)
        editable = can_edit_collection(detail, self.admin)
        if editable:
            actions = ctk.CTkFrame(self.list, fg_color="transparent")
            actions.grid(row=3, column=0, sticky="w", padx=4, pady=6)
            ctk.CTkButton(actions, text="✎ Sửa", width=80, command=lambda: self._edit(detail), **theme.SECONDARY).pack(side="left")
            ctk.CTkButton(actions, text="🗑 Xóa", width=80, command=self._delete, **theme.DANGER_BUTTON).pack(side="left", padx=6)
        if not detail["books"]:
            ctk.CTkLabel(self.list, text="Bộ sưu tập này chưa có sách. Mở trang chi tiết một cuốn sách rồi bấm “Thêm vào bộ sưu tập”.",
                         text_color=theme.MUTED, wraplength=700).grid(row=4, column=0, pady=30)
        for index, book in enumerate(detail["books"]):
            card = ctk.CTkFrame(self.list, corner_radius=10, fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER, cursor="hand2")
            card.grid(row=4 + index, column=0, sticky="ew", pady=3)
            card.columnconfigure(0, weight=1)
            title = ctk.CTkLabel(card, text=book["title"], anchor="w", font=theme.font(14, "bold"))
            title.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))
            author = book["author"] if book["author"] and book["author"] != "Unknown" else "Sách hệ thống"
            meta = ctk.CTkLabel(card, text=f"{author}" + (f" · {book['category']}" if book.get("category") else "") + f" · {format_number(book['total_chapters'])} chương",
                                anchor="w", text_color=theme.MUTED)
            meta.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))
            for widget in (card, title, meta):
                widget.bind("<Button-1>", lambda _e, b=book: self.ctx.app.open_book(b["id"]))
            if editable:
                ctk.CTkButton(card, text="✕", width=34, command=lambda b=book: self._take_out(b), **theme.GHOST).grid(row=0, column=1, rowspan=2, padx=10)

    # -- actions ------------------------------------------------------------------------------------------------

    def _edit(self, existing: dict[str, Any] | None) -> None:
        def saved(name: str) -> None:
            self.ctx.app.toast(f'Đã lưu "{name}".')
            self.refresh()

        CollectionDialog(self, self.ctx, existing, on_saved=saved)

    def _delete(self) -> None:
        detail = self.detail
        if not messagebox.askyesno("Xóa bộ sưu tập?", f'Xóa "{detail["name"]}"? Các sách trong đó không bị xóa.', parent=self.winfo_toplevel()):
            return

        def done(_r: Any) -> None:
            self.ctx.app.toast(f'Đã xóa bộ sưu tập "{detail["name"]}".')
            self._open(None)

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.delete_collection(detail["id"]), done, lambda exc: self.ctx.app.show_error(error_text(exc)))

    def _take_out(self, book: dict[str, Any]) -> None:
        detail = self.detail

        def done(_r: Any) -> None:
            self.ctx.app.toast(f'Đã bỏ "{book["title"]}" khỏi bộ sưu tập.')
            self.refresh()

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.remove_from_collection(detail["id"], book["id"]), done, lambda exc: self.ctx.app.show_error(error_text(exc)))
