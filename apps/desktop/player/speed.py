"""Reading speed on the client: stretch the audio in time without changing the pitch (as the web player does).

The voice is always synthesised at normal speed, so one cached file serves every speed and speech models that ignore
a speed setting still obey the speed buttons. The method is WSOLA: overlapping 40 ms slices are laid down at a fixed
step while the reading position advances `speed` times as fast, each slice nudged to where it best continues the last."""

from __future__ import annotations

import io
import logging
import wave

import numpy as np

logger = logging.getLogger(__name__)

_FRAME_SECONDS, _SEARCH_SECONDS = 0.04, 0.008


def stretch(samples: np.ndarray, speed: float, rate: int) -> np.ndarray:
    """`samples` (frames x channels, float) lasting 1/speed as long, at the same pitch."""
    frame = int(rate * _FRAME_SECONDS) // 2 * 2
    step, search = frame // 2, int(rate * _SEARCH_SECONDS)
    total = len(samples)
    if speed == 1.0 or total < 2 * frame:
        return samples
    mono = samples.mean(axis=1)
    window = np.hanning(frame + 1)[:-1][:, None]  # slices half a frame apart add up to exactly one
    length = int(total / speed)
    out = np.zeros((length + frame, samples.shape[1]))
    start = 0
    for k in range(length // step + 1):
        target = min(int(k * step * speed), total - frame)
        if k:
            wanted = mono[start + step : start + step + frame]  # how the previous slice would naturally go on
            low, high = max(target - search, 0), min(target + search, total - frame)
            if len(wanted) == frame and high > low:
                target = low + int(np.argmax(np.correlate(mono[low : high + frame], wanted, mode="valid")))
        start = target
        at = k * step
        piece = samples[start : start + frame] * window
        if k == 0:
            piece[:step] = samples[: step]  # no fade-in at the very beginning
        end = min(at + frame, len(out))
        out[at:end] += piece[: end - at]
    return out[:length]


def change_speed(data: bytes, ext: str, speed: float) -> tuple[bytes, str]:
    """An audio file (anything pygame reads) played `speed` times as fast, as WAV. If it cannot be decoded, the file is
    returned as it was: a sentence at normal speed is better than no sentence."""
    if speed == 1.0:
        return data, ext
    try:
        import pygame

        if not pygame.mixer.get_init():
            pygame.mixer.init()
        rate = pygame.mixer.get_init()[0]
        decoded = pygame.sndarray.array(pygame.mixer.Sound(file=io.BytesIO(data)))
        if decoded.ndim == 1:
            decoded = decoded[:, None]
        scale = float(np.iinfo(decoded.dtype).max) if np.issubdtype(decoded.dtype, np.integer) else 1.0
        result = np.clip(stretch(decoded.astype(float) / scale, speed, rate), -1.0, 1.0)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(result.shape[1])
            out.setsampwidth(2)
            out.setframerate(rate)
            out.writeframes((result * 32767).astype("<i2").tobytes())
        return buffer.getvalue(), "wav"
    except Exception as exc:  # noqa: BLE001  (pygame raises its own error types)
        logger.warning("Could not change the speed of a sentence: %s", exc)
        return data, ext
