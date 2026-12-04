"""ElevenLabs text-to-speech provider.

API (https://elevenlabs.io/docs/api-reference): POST /v1/text-to-speech/{voice_id} returns the audio itself.
The key goes in the `xi-api-key` header, only to api.elevenlabs.io, and never into a log or an error message.

A key can be restricted to a few permissions. One that may only convert text to speech cannot list voices, so
`list_voices` falls back to the voices named in ELEVENLABS_VOICES. Voice cloning is ElevenLabs' Instant Voice Cloning:
it needs a paid plan, and a key or plan without it is refused with the service's own message."""

from __future__ import annotations

import json
import logging
import mimetypes
import re
import threading
from pathlib import Path
from typing import Any

import httpx

from src.core.config import get_settings
from src.core.tts.base import (
    AudioSynthesisResult,
    RateLimitError,
    TTSProvider,
    TTSProviderError,
    VoiceInfo,
)

logger = logging.getLogger(__name__)

API = "https://api.elevenlabs.io"
MP3_BYTES_PER_SECOND = 128_000 / 8  # output_format=mp3_44100_128
MIN_SPEED, MAX_SPEED = 0.7, 1.2  # the range ElevenLabs accepts
# ElevenLabs' `use_case` label -> the style readers filter by.
USE_CASES = {
    "narrative_story": "Kể chuyện", "narration": "Kể chuyện", "conversational": "Trò chuyện",
    "informative_educational": "Giáo dục, thông tin", "social_media": "Mạng xã hội", "entertainment_tv": "Giải trí, truyền hình",
    "characters_animation": "Nhân vật hoạt hình", "characters": "Nhân vật hoạt hình", "advertisement": "Quảng cáo", "news": "Tin tức",
}

_client: httpx.Client | None = None
_client_lock = threading.Lock()


def _shared_client() -> httpx.Client:
    global _client
    with _client_lock:
        if _client is None:
            _client = httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0))
        return _client


def _message(response: httpx.Response) -> str:
    """The readable part of ElevenLabs' {"detail": {"message": ...}} error (never request headers)."""
    try:
        detail = response.json().get("detail", {})
        if isinstance(detail, dict) and detail.get("message"):
            return f"{detail['message']} ({response.status_code})"
    except ValueError:
        pass
    return f"HTTP {response.status_code}"


def _voice_info(voice: dict[str, Any], fallback_language: str) -> VoiceInfo:
    """One entry of GET /v1/voices. "Roger - Laid-Back, Casual" is split into the name and the description, and the
    language is the voice's own (an English voice can read Vietnamese, but it is not a Vietnamese voice)."""
    labels = voice.get("labels") or {}
    full = voice.get("name") or voice["voice_id"]
    parts = re.split(r"\s+[-–—]\s+", full, maxsplit=1)
    use_case = labels.get("use_case")
    return VoiceInfo(
        voice_id=voice["voice_id"], display_name=parts[0], language=labels.get("language") or fallback_language,
        gender=labels.get("gender"), style=USE_CASES.get(use_case, use_case.replace("_", " ").capitalize()) if use_case else None,
        description=parts[1] if len(parts) > 1 else None)


def parse_voices(spec: str, language: str) -> list[VoiceInfo]:
    """"id:Name:gender,id:Name:gender" -> voices (the gender is optional)."""
    voices = []
    for item in filter(None, (part.strip() for part in spec.split(","))):
        voice_id, _, rest = item.partition(":")
        name, _, gender = rest.partition(":")
        voices.append(VoiceInfo(voice_id=voice_id, display_name=name or voice_id, language=language, gender=gender or None))
    return voices


class ElevenLabsProvider(TTSProvider):
    def __init__(self, default_voice: str | None = None, *, api_key: str | None = None, client: httpx.Client | None = None):
        cfg = get_settings()
        self._api_key = api_key if api_key is not None else cfg.elevenlabs_api_key
        self._model, self._language = cfg.elevenlabs_model, cfg.elevenlabs_language
        self._voices_spec = cfg.elevenlabs_voices
        self._voice = default_voice or cfg.elevenlabs_default_voice
        self._client = client or _shared_client()

    @property
    def provider_name(self) -> str:
        return "elevenlabs"

    @property
    def default_voice(self) -> str:
        return self._voice

    @property
    def cache_namespace(self) -> str:
        return f"elevenlabs:{self._model}"  # audio of one model is never served for another

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        if not self._api_key:
            raise TTSProviderError("ELEVENLABS_API_KEY is not set.")
        try:
            response = self._client.request(method, API + path, headers={"xi-api-key": self._api_key}, **kwargs)
        except httpx.HTTPError as exc:
            raise TTSProviderError(f"Cannot reach ElevenLabs: {type(exc).__name__}") from exc
        if response.status_code == 429:
            raise RateLimitError(f"ElevenLabs rate limit: {_message(response)}")
        if response.status_code >= 400:
            raise TTSProviderError(f"ElevenLabs refused the request: {_message(response)}")
        return response

    def synthesize(self, text: str, voice: str | None = None, speed: float = 1.0) -> AudioSynthesisResult:
        if not text.strip():
            raise TTSProviderError("Cannot synthesize empty text.")
        import time

        started = time.perf_counter()
        body: dict[str, Any] = {"text": text, "model_id": self._model, "language_code": self._language}
        if speed != 1.0:
            body["voice_settings"] = {"speed": min(max(speed, MIN_SPEED), MAX_SPEED)}
        response = self._request(
            "POST", f"/v1/text-to-speech/{voice or self._voice}", params={"output_format": "mp3_44100_128"}, json=body)
        audio = response.content
        if not audio:
            raise TTSProviderError("ElevenLabs returned no audio.")
        return AudioSynthesisResult(
            audio_bytes=audio, audio_format="mp3", duration_seconds=len(audio) / MP3_BYTES_PER_SECOND,
            response_time_seconds=time.perf_counter() - started,
        )

    @property
    def supports_cloning(self) -> bool:
        return True

    @property
    def clone_sample_seconds(self) -> tuple[float, float]:
        return (10.0, 120.0)  # a clone from less sounds poor; ElevenLabs advises one to two minutes at most

    def clone_voice(self, sample_path: str, name: str, language: str = "vi") -> str:
        path = Path(sample_path)
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        response = self._request(
            "POST", "/v1/voices/add", data={"name": name, "labels": json.dumps({"language": language})},
            files={"files": (path.name, path.read_bytes(), mime)})
        voice_id = response.json().get("voice_id")
        if not voice_id:
            raise TTSProviderError("ElevenLabs did not return the new voice's id.")
        return str(voice_id)

    def delete_voice(self, voice_id: str) -> None:
        try:
            self._request("DELETE", f"/v1/voices/{voice_id}")
        except TTSProviderError as exc:
            if "does not exist" not in str(exc) and "(404)" not in str(exc) and "HTTP 404" not in str(exc):
                raise  # already gone on ElevenLabs is fine: the entry here may then be removed

    def list_voices(self) -> list[VoiceInfo]:
        try:
            data = self._request("GET", "/v1/voices").json()
        except TTSProviderError as exc:  # a key without the voices_read permission, or the plan: use the configured list
            logger.info("Using ELEVENLABS_VOICES: %s", exc)
            return parse_voices(self._voices_spec, self._language)
        return [_voice_info(v, self._language) for v in data.get("voices", [])]
