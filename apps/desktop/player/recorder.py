"""Record the microphone into a mono 16-bit WAV, through the SDL that ships with pygame (no extra package)."""

from __future__ import annotations

import io
import threading
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

RATE = 22050  # plenty for speech; two minutes stay well under the 10 MB upload limit
_BYTES_PER_SECOND = RATE * 2  # mono, 16 bit


class RecorderError(Exception):
    """No microphone, or it could not be opened."""


def _open_microphone(on_chunk: Callable[[bytes], None]) -> Any:
    """The first capture device, already created but paused. shortcut: pygame's private SDL module and the default
    first device; add a device picker (or the `sounddevice` package) if somebody has several microphones."""
    import pygame
    from pygame._sdl2 import audio as sdl

    if not pygame.mixer.get_init():
        pygame.mixer.init()  # brings SDL's audio system up; the rest of pygame is not needed
    names = sdl.get_audio_device_names(True)
    if not names:
        raise RecorderError("Không tìm thấy micro nào trên máy.")
    return sdl.AudioDevice(
        devicename=names[0], iscapture=True, frequency=RATE, audioformat=sdl.AUDIO_S16, numchannels=1, chunksize=1024,
        allowed_changes=0, callback=lambda _device, data: on_chunk(bytes(data)))


class Recorder:
    def __init__(self, open_device: Callable[[Callable[[bytes], None]], Any] = _open_microphone):
        self._open = open_device
        self._device: Any = None
        self._chunks: list[bytes] = []
        self._lock = threading.Lock()  # chunks arrive on SDL's own thread

    @property
    def recording(self) -> bool:
        return self._device is not None

    @property
    def seconds(self) -> float:
        with self._lock:
            return sum(len(c) for c in self._chunks) / _BYTES_PER_SECOND

    def _add(self, chunk: bytes) -> None:
        with self._lock:
            self._chunks.append(chunk)

    def start(self) -> None:
        self.stop()
        with self._lock:
            self._chunks = []
        try:
            device = self._open(self._add)
            device.pause(0)
        except RecorderError:
            raise
        except Exception as exc:  # SDL raises its own error types
            raise RecorderError(f"Không mở được micro: {exc}") from exc
        self._device = device

    def stop(self) -> float:
        """Release the microphone. Returns the length recorded, in seconds."""
        device, self._device = self._device, None
        if device is not None:
            device.pause(1)
            device.close()
        return self.seconds

    def wav_bytes(self) -> bytes:
        with self._lock:
            frames = b"".join(self._chunks)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(frames)
        return buffer.getvalue()

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_bytes(self.wav_bytes())
        return target
