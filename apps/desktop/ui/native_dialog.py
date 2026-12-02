"""File choosers that look like the operating system's own.

On Linux, Tk's built-in file dialog is an old-style window that is hard to use; `zenity` (installed with GNOME and
most desktops) opens the system's GTK chooser instead. Windows and macOS already get their native dialog from Tk.
Without zenity (or if it fails) the Tk dialog is used, so choosing a file always works. Both return "" on cancel."""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Sequence
from typing import Any

FileTypes = Sequence[tuple[str, str]]  # Tk style: ("Tài liệu", "*.pdf *.docx")


def _zenity(args: list[str]) -> str | None:
    """The chosen path, "" if the user cancelled, None if zenity is missing or broke (use the Tk dialog then)."""
    if not sys.platform.startswith("linux") or not shutil.which("zenity"):
        return None
    try:
        done = subprocess.run(["zenity", "--file-selection", *args], capture_output=True, text=True, check=False)
    except OSError:
        return None
    if done.returncode == 0:
        return done.stdout.strip()
    return "" if done.returncode == 1 else None  # 1 = cancelled; anything else = no display, crash...


def _filters(filetypes: FileTypes | None) -> list[str]:
    return [f"--file-filter={name} | {patterns}" for name, patterns in filetypes or ()]


def open_file(parent: Any, title: str = "", filetypes: FileTypes | None = None) -> str:
    chosen = _zenity([f"--title={title}", *_filters(filetypes)])
    if chosen is not None:
        return chosen
    from tkinter import filedialog

    return str(filedialog.askopenfilename(parent=parent, title=title, filetypes=list(filetypes or ())) or "")


def save_file(parent: Any, initialfile: str = "", defaultextension: str = "") -> str:
    chosen = _zenity(["--save", "--confirm-overwrite", f"--filename={initialfile}"])
    if chosen is not None:
        return chosen + defaultextension if chosen and "." not in chosen.rsplit("/", 1)[-1] else chosen
    from tkinter import filedialog

    return str(filedialog.asksaveasfilename(parent=parent, initialfile=initialfile, defaultextension=defaultextension) or "")
