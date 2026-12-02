"""The system file chooser: zenity when there is one, Tk's dialog otherwise (nothing here opens a window)."""

from __future__ import annotations

import subprocess
import sys
import types

import pytest

from ui import native_dialog


def zenity_returns(monkeypatch, code: int, out: str = "", calls: list | None = None) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(native_dialog.shutil, "which", lambda name: "/usr/bin/zenity")

    def fake_run(command, **kwargs):
        if calls is not None:
            calls.append(command)
        return subprocess.CompletedProcess(command, code, stdout=out)

    monkeypatch.setattr(native_dialog.subprocess, "run", fake_run)


@pytest.fixture
def tk_dialog(monkeypatch):
    """A fake tkinter.filedialog so the fallback can be seen without a display."""
    fake = types.SimpleNamespace(askopenfilename=lambda **kw: "/tk/open.txt", asksaveasfilename=lambda **kw: "/tk/save.wav")
    monkeypatch.setitem(sys.modules, "tkinter", types.SimpleNamespace(filedialog=fake))
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", fake)


def test_open_uses_the_system_chooser_with_title_and_filters(monkeypatch) -> None:
    calls: list = []
    zenity_returns(monkeypatch, 0, "/home/me/sach.pdf\n", calls)
    path = native_dialog.open_file(None, "Chọn tài liệu", [("Tài liệu", "*.pdf *.docx"), ("Tất cả", "*.*")])
    assert path == "/home/me/sach.pdf"
    assert calls[0][:2] == ["zenity", "--file-selection"] and "--title=Chọn tài liệu" in calls[0]
    assert "--file-filter=Tài liệu | *.pdf *.docx" in calls[0] and "--file-filter=Tất cả | *.*" in calls[0]


def test_cancelling_returns_an_empty_string_and_does_not_open_a_second_dialog(monkeypatch, tk_dialog) -> None:
    zenity_returns(monkeypatch, 1)
    assert native_dialog.open_file(None, "x") == ""


def test_tk_dialog_is_the_fallback_when_zenity_is_missing_or_breaks(monkeypatch, tk_dialog) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(native_dialog.shutil, "which", lambda name: None)
    assert native_dialog.open_file(None, "x") == "/tk/open.txt"
    zenity_returns(monkeypatch, 255)  # no display, crash...
    assert native_dialog.open_file(None, "x") == "/tk/open.txt"
    monkeypatch.setattr(sys, "platform", "win32")  # Windows: Tk already shows the native dialog
    assert native_dialog.open_file(None, "x") == "/tk/open.txt"


def test_save_asks_for_a_name_and_adds_the_extension_when_missing(monkeypatch) -> None:
    calls: list = []
    zenity_returns(monkeypatch, 0, "/home/me/audiobook\n", calls)
    assert native_dialog.save_file(None, "sach.wav", ".wav") == "/home/me/audiobook.wav"
    assert "--save" in calls[0] and "--filename=sach.wav" in calls[0] and "--confirm-overwrite" in calls[0]
    zenity_returns(monkeypatch, 0, "/home/me/ten.mp3\n")
    assert native_dialog.save_file(None, "sach.wav", ".wav") == "/home/me/ten.mp3"  # the user's own extension stays
