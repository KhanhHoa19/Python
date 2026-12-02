"""Thống kê › Mục tiêu mỗi ngày: today's progress, the streak of days in a row, and the badges."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from ui import theme
from ui.common import AppContext, LatestRequest, error_text

_CHOICES = (0, 10, 15, 30, 45, 60, 90)


def goal_label(minutes: int) -> str:
    return f"{minutes} phút/ngày" if minutes else "Không đặt"


class GoalsView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, ctx: AppContext):
        super().__init__(master, border_width=1, border_color=theme.BORDER, corner_radius=16)
        self.ctx = ctx
        self.data: dict[str, Any] = {}
        self._requests = LatestRequest()
        self.columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text="🔥 Mục tiêu mỗi ngày", anchor="w", font=theme.font(15, "bold")).grid(row=0, column=0, columnspan=3, padx=16, pady=(12, 0), sticky="w")
        self.choice = ctk.CTkComboBox(self, values=[goal_label(m) for m in _CHOICES], state="readonly", width=150, command=self._chosen)
        self.choice.grid(row=1, column=0, padx=(16, 8), pady=8, sticky="w")
        self.summary = ctk.CTkLabel(self, text="", anchor="w", text_color=theme.TEXT_2)
        self.summary.grid(row=1, column=1, columnspan=2, sticky="w")
        self.bar = ctk.CTkProgressBar(self, height=12)
        self.bar.set(0)
        self.bar.grid(row=2, column=0, columnspan=3, padx=16, sticky="ew")
        self.progress_text = ctk.CTkLabel(self, text="", anchor="w", text_color=theme.MUTED)
        self.progress_text.grid(row=3, column=0, columnspan=3, padx=16, pady=(2, 4), sticky="w")
        self.badges = ctk.CTkFrame(self, fg_color="transparent")
        self.badges.grid(row=4, column=0, columnspan=3, padx=12, pady=(0, 12), sticky="ew")

    def refresh(self) -> None:
        token = self._requests.start()
        self.ctx.ui.run_in_thread(self.ctx.api.goals, self._requests.wrap(token, self._loaded), lambda _exc: None)

    def _loaded(self, data: dict[str, Any]) -> None:
        self.data = data
        goal = data["goal_minutes"]
        self.choice.set(goal_label(goal))
        self.summary.configure(text=f"Chuỗi hiện tại {data['streak']} ngày · dài nhất {data['best_streak']} ngày · đã nghe xong {data['completed_books']} cuốn")
        if goal:
            self.bar.set(min(1.0, data["today_minutes"] / goal))
            self.progress_text.configure(text="🎉 Bạn đã đạt mục tiêu hôm nay!" if data["goal_reached"] else f"Hôm nay: {data['today_minutes']:g} / {goal} phút")
        else:
            self.bar.set(0)
            self.progress_text.configure(text="Đặt một mục tiêu để theo dõi tiến độ mỗi ngày và giữ chuỗi nghe.")
        for child in self.badges.winfo_children():
            child.destroy()
        for index, badge in enumerate(data["badges"]):
            self.badges.columnconfigure(index % 4, weight=1)
            card = ctk.CTkFrame(self.badges, corner_radius=10, border_width=1, border_color=theme.ACCENT if badge["earned"] else theme.BORDER,
                                fg_color=theme.ACCENT_SOFT if badge["earned"] else "transparent")
            card.grid(row=index // 4, column=index % 4, padx=3, pady=3, sticky="ew")
            ctk.CTkLabel(card, text="🏅" if badge["earned"] else "🔒", font=theme.font(18)).pack(pady=(6, 0))
            ctk.CTkLabel(card, text=badge["name"], font=theme.font(12, "bold")).pack()
            ctk.CTkLabel(card, text="Đã đạt" if badge["earned"] else f"{badge['progress']:g}/{badge['target']:g}", text_color=theme.MUTED, font=theme.font(11)).pack(pady=(0, 6))

    def _chosen(self, label: str) -> None:
        minutes = next((m for m in _CHOICES if goal_label(m) == label), 0)

        def done(data: dict[str, Any]) -> None:
            self.ctx.app.toast(f"Mục tiêu mỗi ngày: {minutes} phút." if minutes else "Đã tắt mục tiêu.")
            self._loaded(data)

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.set_goal(minutes), done, lambda exc: self.ctx.app.show_error(error_text(exc)))
