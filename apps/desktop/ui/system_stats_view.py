"""Quản Trị › Thống kê: use of the whole system (members only), TTS usage and an Excel/CSV export."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ui import native_dialog, theme
from ui.common import AppContext, LatestRequest, error_text
from ui.viewmodels import format_minutes, format_number

_RANGES = {"7 ngày": 7, "30 ngày": 30, "90 ngày": 90}


class SystemStatsView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, ctx: AppContext):
        super().__init__(master, fg_color="transparent")
        self.ctx = ctx
        self.report: dict[str, Any] = {}
        self._requests = LatestRequest()
        self.columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(0, weight=1)
        self.range_buttons = ctk.CTkSegmentedButton(bar, values=list(_RANGES), command=lambda _v: self.refresh())
        self.range_buttons.set("30 ngày")
        self.range_buttons.grid(row=0, column=0, sticky="w")
        for column, (label, fmt) in enumerate((("⬇ Xuất Excel", "xlsx"), ("⬇ Xuất CSV", "csv")), start=1):
            ctk.CTkButton(bar, text=label, width=110, command=lambda f=fmt: self._export(f), **theme.SECONDARY).grid(row=0, column=column, padx=(6, 0))

        self.message = ctk.CTkLabel(self, text="", text_color=theme.TEXT_2)
        self.message.grid(row=1, column=0, pady=4)
        self.tiles = ctk.CTkFrame(self, fg_color="transparent")
        self.tiles.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        self.tile_labels: dict[str, ctk.CTkLabel] = {}
        for index, (key, title) in enumerate((
            ("members", "Người dùng"), ("books", "Sách công khai"), ("listeners", "Người đã nghe"),
            ("hours", "Tổng giờ nghe"), ("sessions", "Phiên nghe"), ("chars", "Ký tự gửi TTS hôm nay"),
        )):
            self.tiles.columnconfigure(index % 3, weight=1)
            tile = ctk.CTkFrame(self.tiles, border_width=1, border_color=theme.BORDER, corner_radius=14)
            tile.grid(row=index // 3, column=index % 3, padx=4, pady=4, sticky="ew")
            ctk.CTkLabel(tile, text=title, anchor="w", text_color=theme.MUTED, font=theme.font(12)).pack(anchor="w", padx=14, pady=(10, 0))
            value = ctk.CTkLabel(tile, text="—", anchor="w", font=theme.font(20, "bold"))
            value.pack(anchor="w", padx=14, pady=(0, 10))
            self.tile_labels[key] = value
        self.tts_label = ctk.CTkLabel(self, text="", anchor="w", text_color=theme.MUTED, font=theme.font(12))
        self.tts_label.grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.figure = Figure(figsize=(9, 5.4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().grid(row=4, column=0, sticky="ew", pady=6)
        self.top = ctk.CTkFrame(self, fg_color="transparent")
        self.top.grid(row=5, column=0, sticky="ew")

    # -- data ---------------------------------------------------------------------------------------------

    def _days(self) -> int:
        return _RANGES[self.range_buttons.get()]

    def refresh(self) -> None:
        days = self._days()
        self.message.configure(text="Đang tải…", text_color=theme.TEXT_2)
        token = self._requests.start()
        self.ctx.ui.run_in_thread(lambda: self.ctx.api.system_stats(days), self._requests.wrap(token, self._loaded),
                                  self._requests.wrap(token, lambda exc: self.message.configure(text=error_text(exc), text_color=theme.DANGER)))

    def _loaded(self, report: dict[str, Any]) -> None:
        self.report = report
        totals, tts = report["totals"], report["tts"]
        self.message.configure(text="" if totals["sessions"] else f"Chưa có lượt nghe nào trong {report['days']} ngày qua.")
        quota = (f"{format_number(tts['chars_today'])} / {format_number(tts['daily_char_limit'])}" if tts["daily_char_limit"]
                 else f"{format_number(tts['chars_today'])} (không giới hạn)")
        for key, text in (("members", str(totals["members"])), ("books", str(totals["public_books"])), ("listeners", str(totals["listeners"])),
                          ("hours", f"{totals['hours']} giờ"), ("sessions", format_number(totals["sessions"])), ("chars", quota)):
            self.tile_labels[key].configure(text=text)
        self.tts_label.configure(
            text=(f"TTS: {format_number(tts['total_calls'])} lượt · thành công {tts['success_rate']:.1f}% · độ trễ trung bình "
                  f"{tts['avg_latency_ms']:.0f} ms · P95 {tts['p95_latency_ms']:.0f} ms") if tts["total_calls"] else "TTS: chưa có dữ liệu độ trễ")
        self._charts(report)
        self._top_books(report["top_books"])

    def _charts(self, report: dict[str, Any]) -> None:
        ink, muted = theme.mode_color(theme.TEXT), theme.mode_color(theme.MUTED)
        surface, grid = theme.mode_color(theme.BG), theme.mode_color(theme.BORDER)
        daily = report["daily"]
        labels = [d["date"][8:10] + "/" + d["date"][5:7] for d in daily]
        self.figure.clear()
        self.figure.set_facecolor(surface)
        spec = self.figure.add_gridspec(2, 2)
        axes = [self.figure.add_subplot(spec[0, 0]), self.figure.add_subplot(spec[0, 1]), self.figure.add_subplot(spec[1, 0])]
        pie = self.figure.add_subplot(spec[1, 1])
        for axis, key, title, color in zip(axes, ("listeners", "minutes", "chars"),
                                           ("Người nghe mỗi ngày", "Phút nghe mỗi ngày", "Ký tự gửi TTS mỗi ngày"), theme.CHARTS, strict=False):
            axis.bar(labels, [d[key] for d in daily], color=theme.mode_color(color), width=0.6)
            axis.set_facecolor(surface)
            axis.set_title(title, color=ink, fontsize=10, fontweight="bold", loc="left")
            axis.tick_params(axis="x", labelrotation=45, labelsize=7, colors=muted)
            axis.tick_params(axis="y", labelsize=8, colors=muted)
            axis.grid(axis="y", color=grid, linewidth=0.8)
            axis.set_axisbelow(True)
            for side in ("top", "right", "left"):
                axis.spines[side].set_visible(False)
            axis.spines["bottom"].set_color(grid)
            step = max(len(daily) // 10, 1)
            axis.set_xticks(range(0, len(daily), step), labels=[labels[i] for i in range(0, len(daily), step)])
        pie.set_facecolor(surface)
        pie.set_title("Thời gian nghe theo thể loại", color=ink, fontsize=10, fontweight="bold", loc="left")
        shares = [c for c in report["categories"] if c["minutes"] > 0]
        if shares:
            colors = [theme.mode_color(theme.CHARTS[i % len(theme.CHARTS)]) for i in range(len(shares))]
            _, texts, autotexts = pie.pie([c["minutes"] for c in shares], labels=[c["category"] for c in shares], autopct="%1.0f%%",
                                          colors=colors, startangle=90, counterclock=False, wedgeprops={"edgecolor": surface, "linewidth": 2})
            for text in texts:
                text.set_color(ink)
                text.set_fontsize(8)
            for text in autotexts:
                text.set_color("#ffffff")
                text.set_fontsize(8)
        else:
            pie.text(0.5, 0.5, "Chưa có dữ liệu", ha="center", va="center", color=muted, transform=pie.transAxes)
            pie.set_axis_off()
        self.canvas.draw_idle()

    def _top_books(self, books: list[dict[str, Any]]) -> None:
        for child in self.top.winfo_children():
            child.destroy()
        ctk.CTkLabel(self.top, text="Sách được nghe nhiều nhất", anchor="w", font=theme.font(16, "bold")).pack(fill="x", pady=(8, 4))
        if not books:
            ctk.CTkLabel(self.top, text="Chưa có dữ liệu.", anchor="w", text_color=theme.MUTED).pack(fill="x")
        for rank, book in enumerate(books, start=1):
            row = ctk.CTkFrame(self.top, corner_radius=10, fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"{rank}. {book['title']}", anchor="w", font=theme.font(13, "bold")).pack(side="left", padx=12, pady=8)
            ctk.CTkLabel(row, text=f"{format_minutes(book['minutes'])} · {book['listeners']} người", text_color=theme.MUTED).pack(side="right", padx=12)

    # -- export ---------------------------------------------------------------------------------------------

    def _export(self, fmt: str) -> None:
        target = native_dialog.save_file(self, initialfile=f"thong-ke-he-thong.{fmt}", defaultextension=f".{fmt}")
        if not target:
            return
        days = self._days()

        def done(_r: Any) -> None:
            self.ctx.app.toast(f"Đã lưu báo cáo: {target}")

        self.ctx.ui.run_in_thread(lambda: self.ctx.api.download_system_stats(days, fmt, target), done,
                                  lambda exc: self.ctx.app.show_error(error_text(exc)))
