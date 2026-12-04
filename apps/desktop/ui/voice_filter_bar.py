"""Ngôn ngữ · Giới tính · Phong cách, used by Kho Giọng Đọc and by the voice picker of the reading room."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from typing import Any

import customtkinter as ctk

from ui import theme
from ui.viewmodels import filter_voices, voice_filter_options

_ALL = "Tất cả"
_FIELDS = (("language", "Ngôn ngữ", 130), ("gender", "Giới tính", 100), ("style", "Phong cách", 180))


class VoiceFilterBar(ctk.CTkFrame):
    """Call `apply(voices)` whenever the list is drawn: it refreshes the choices and returns the voices that match."""

    def __init__(self, master: tk.Misc, on_change: Callable[[], None]):
        super().__init__(master, fg_color="transparent")
        self._on_change = on_change
        self.chosen: dict[str, str] = {field: "" for field, _, _ in _FIELDS}
        self._voices: list[dict[str, Any]] = []
        self._boxes: dict[str, tuple[ctk.CTkLabel, ctk.CTkComboBox]] = {}
        for index, (field, title, width) in enumerate(_FIELDS):
            label = ctk.CTkLabel(self, text=title, text_color=theme.TEXT_2)
            label.grid(row=0, column=index * 2, padx=(0, 6))
            box = ctk.CTkComboBox(self, values=[_ALL], width=width, state="readonly", command=lambda text, f=field: self.choose(f, text))
            box.set(_ALL)
            box.grid(row=0, column=index * 2 + 1, padx=(0, 12))
            self._boxes[field] = (label, box)
        self.count_label = ctk.CTkLabel(self, text="", text_color=theme.MUTED)
        self.count_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.clear_btn = ctk.CTkButton(self, text="Xóa lọc", width=80, height=26, command=self.clear, **theme.GHOST)
        self.clear_btn.grid(row=1, column=3, sticky="w")
        self.clear_btn.grid_remove()

    def apply(self, voices: list[dict[str, Any]]) -> list[dict[str, Any]]:
        self._voices = voices
        for field, (label, box) in self._boxes.items():
            options = voice_filter_options(voices, field)
            if self.chosen[field] not in {value for value, _ in options}:
                self.chosen[field] = ""
            box.configure(values=[_ALL] + [text for _, text in options])
            box.set(next((text for value, text in options if value == self.chosen[field]), _ALL))
            for widget in (label, box):
                if options and len(voices) > 1:
                    widget.grid()
                else:
                    widget.grid_remove()
        if any(self.chosen.values()):
            self.clear_btn.grid()
        else:
            self.clear_btn.grid_remove()
        shown = filter_voices(voices, self.chosen)
        self.count_label.configure(text=f"{len(shown)}/{len(voices)} giọng" if voices else "")
        return shown

    def choose(self, field: str, text: str) -> None:
        self.chosen[field] = next((value for value, label in voice_filter_options(self._voices, field) if label == text), "")
        self._on_change()

    def reset(self) -> None:
        """Forget the choices without redrawing (the caller is about to)."""
        self.chosen = dict.fromkeys(self.chosen, "")

    def clear(self) -> None:
        self.reset()
        self._on_change()
