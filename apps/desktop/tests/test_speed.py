"""Client-side reading speed: shorter or longer audio at the same pitch."""

from __future__ import annotations

import io
import wave

import numpy as np
import pytest

from player.speed import change_speed, stretch

RATE = 22050


def tone(seconds: float, hz: float = 220.0) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    return (0.5 * np.sin(2 * np.pi * hz * t))[:, None]


def pitch(samples: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(samples[:, 0]))
    return float(np.fft.rfftfreq(len(samples), 1 / RATE)[spectrum.argmax()])


@pytest.mark.parametrize("speed", [0.75, 1.25, 1.5, 2.0])
def test_stretch_changes_the_length_and_keeps_the_pitch_and_loudness(speed: float) -> None:
    out = stretch(tone(2.0), speed, RATE)
    assert len(out) == int(2 * RATE / speed)
    assert abs(pitch(out) - 220) < 3
    middle = out[RATE // 10 : -RATE // 10]
    assert 0.33 < np.sqrt((middle**2).mean()) < 0.37  # a 0.5 sine has RMS 0.354: no gaps, no pumping


def test_normal_speed_and_very_short_audio_are_untouched() -> None:
    sample = tone(1.0)
    assert stretch(sample, 1.0, RATE) is sample
    short = tone(0.01)
    assert stretch(short, 1.5, RATE) is short


def test_change_speed_reads_a_file_and_returns_a_shorter_wav(monkeypatch) -> None:
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((tone(2.0)[:, 0] * 32767).astype("<i2").tobytes())
    original = buffer.getvalue()
    data, ext = change_speed(original, "wav", 2.0)
    with wave.open(io.BytesIO(data), "rb") as result:
        assert ext == "wav" and abs(result.getnframes() / result.getframerate() - 1.0) < 0.05
    assert change_speed(original, "wav", 1.0) == (original, "wav")
    assert change_speed(b"not audio", "mp3", 1.5) == (b"not audio", "mp3")  # unreadable: played as it is
