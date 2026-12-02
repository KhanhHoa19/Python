"""S14 – Chuông thông báo: red number of unread news about followed books and authors; click to drop the list down."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from ui import theme
from ui.common import AppContext, LatestRequest
from ui.viewmodels import badge_text, time_ago

POLL_MS = 60_000
ICONS = {"new_book": "🆕", "new_chapter": "📚", "book_update": "🔄", "resume": "🎧", "system": "📢", "goal": "🏆"}


class NotificationBell(ctk.CTkFrame):
    """The bell button with its badge, and the dropdown panel (placed over the screen, not a separate window)."""

    def __init__(self, master: tk.Misc, ctx: AppContext, overlay: tk.Misc):
        super().__init__(master, fg_color="transparent")
        self.ctx = ctx
        self.overlay = overlay  # the frame the dropdown floats over
        self.unread = 0
        self.items: list[dict[str, Any]] = []
        self._open = False
        self._job: str | None = None
        self._requests = LatestRequest()
        self.button = ctk.CTkButton(self, text="🔔", width=40, height=40, corner_radius=20, font=theme.font(17),
                                    border_width=1, border_color=theme.BORDER_STRONG, command=self.toggle, **theme.SECONDARY)
        self.button.pack()
        self.badge = ctk.CTkLabel(self, text="", width=20, height=20, corner_radius=10, fg_color=theme.DANGER,
                                  text_color="#ffffff", font=theme.font(10, "bold"))
        self.panel = ctk.CTkFrame(overlay, width=390, height=440, corner_radius=14, border_width=1, border_color=theme.BORDER_STRONG,
                                  fg_color=theme.SURFACE)
        self.panel.grid_propagate(False)
        self.panel.columnconfigure(0, weight=1)
        self.panel.rowconfigure(1, weight=1)
        head = ctk.CTkFrame(self.panel, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 4))
        ctk.CTkLabel(head, text="Thông báo", font=theme.font(15, "bold")).pack(side="left")
        self.read_all_btn = ctk.CTkButton(head, text="Đánh dấu tất cả đã đọc", height=26, command=self._read_all, **theme.GHOST)
        self.read_all_btn.pack(side="right")
        self.list = ctk.CTkScrollableFrame(self.panel, fg_color="transparent")
        self.list.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 8))
        self.list.columnconfigure(0, weight=1)
        # A click anywhere else closes the dropdown, like on the web.
        self.winfo_toplevel().bind("<Button-1>", self._click_away, add="+")
        self.winfo_toplevel().bind("<Escape>", lambda _e: self.close(), add="+")

    # -- polling --------------------------------------------------------------------------------------------

    def start(self) -> None:
        self.refresh()
        self._job = self.after(POLL_MS, self._tick)

    def stop(self) -> None:
        if self._job:
            self.after_cancel(self._job)
            self._job = None

    def _tick(self) -> None:
        self.refresh()
        self._job = self.after(POLL_MS, self._tick)

    def refresh(self) -> None:
        token = self._requests.start()
        self.ctx.ui.run_in_thread(self.ctx.api.notifications, self._requests.wrap(token, self._loaded),
                                  lambda _exc: None)  # the bell is optional: a failed poll keeps what it showed

    def _loaded(self, data: dict[str, Any]) -> None:
        self.unread, self.items = data["unread"], data["items"]
        text = badge_text(self.unread)
        if text:
            self.badge.configure(text=text, width=20 if len(text) == 1 else 30)
            self.badge.place(relx=1.0, x=2, y=-2, anchor="ne")
        else:
            self.badge.place_forget()
        self.read_all_btn.configure(state="normal" if self.unread else "disabled")
        if self._open:
            self._render()

    # -- dropdown ---------------------------------------------------------------------------------------------

    def toggle(self) -> None:
        if self._open:
            self.close()
            return
        self._open = True
        self._render()
        self.panel.place(relx=1.0, x=-28, y=58, anchor="ne")
        self.panel.lift()
        self.refresh()

    def close(self) -> None:
        if self._open:
            self._open = False
            self.panel.place_forget()

    def _click_away(self, event: tk.Event) -> None:
        if not self._open:
            return
        widget = getattr(event, "widget", None)
        while widget is not None:
            if widget is self.panel or widget is self:
                return
            widget = getattr(widget, "master", None)
        self.close()

    def _render(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()
        if not self.items:
            ctk.CTkLabel(self.list, text="Chưa có thông báo.\nBấm “Theo dõi” ở trang chi tiết một tác phẩm hoặc tác giả để nhận tin mới.",
                         text_color=theme.MUTED, wraplength=330, justify="left").grid(row=0, column=0, padx=10, pady=24)
            return
        for index, item in enumerate(self.items):
            self._row(index, item)

    def _row(self, index: int, item: dict[str, Any]) -> None:
        unread = not item["is_read"]
        row = ctk.CTkFrame(self.list, corner_radius=10, fg_color=theme.ACCENT_SOFT if unread else "transparent", cursor="hand2")
        row.grid(row=index, column=0, sticky="ew", pady=1)
        row.columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text=ICONS.get(item["kind"], "🔔"), width=30).grid(row=0, column=0, padx=(8, 0), pady=8, sticky="n")
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.grid(row=0, column=1, sticky="ew", pady=6)
        ctk.CTkLabel(text, text=item["title"], anchor="w", justify="left", wraplength=270, font=theme.font(13, "bold")).pack(fill="x")
        ctk.CTkLabel(text, text=item["body"], anchor="w", justify="left", wraplength=270, text_color=theme.TEXT_2).pack(fill="x")
        ctk.CTkLabel(text, text=time_ago(item["created_at"]), anchor="w", text_color=theme.MUTED, font=theme.font(11)).pack(fill="x")
        if unread:
            ctk.CTkLabel(row, text="●", text_color=theme.DANGER, width=20).grid(row=0, column=2, padx=(0, 8), sticky="n", pady=8)
        for widget in (row, text, *row.winfo_children(), *text.winfo_children()):
            widget.bind("<Button-1>", lambda _e, n=item: self._choose(n))

    def _choose(self, item: dict[str, Any]) -> None:
        self.close()
        if not item["is_read"]:
            self.ctx.ui.run_in_thread(lambda: self.ctx.api.mark_notifications_read([item["id"]]), lambda _r: self.refresh(), lambda _e: None)
        if item.get("book_id") is not None:
            self.ctx.app.open_book(item["book_id"])

    def _read_all(self) -> None:
        self.ctx.ui.run_in_thread(self.ctx.api.mark_notifications_read, lambda _r: self.refresh(), lambda _e: None)
