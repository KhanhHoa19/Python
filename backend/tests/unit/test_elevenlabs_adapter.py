"""ElevenLabs provider against a fake HTTP server: no network, no key."""

from __future__ import annotations

import json

import httpx
import pytest

from src.core.tts.base import RateLimitError, TTSProviderError
from src.core.tts.elevenlabs_adapter import ElevenLabsProvider, parse_voices

KEY = "sk_test_secret_value"


def provider(handler, key: str | None = KEY) -> ElevenLabsProvider:
    return ElevenLabsProvider(api_key=key, client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_synthesize_sends_the_text_model_language_and_key_only_in_the_header() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(url=str(request.url), key=request.headers["xi-api-key"], body=json.loads(request.content))
        return httpx.Response(200, content=b"\xff\xfb" + b"\x00" * 16000, headers={"content-type": "audio/mpeg"})

    result = provider(handler).synthesize("Xin chào.", voice="abc123")
    assert seen["url"].startswith("https://api.elevenlabs.io/v1/text-to-speech/abc123?")
    assert "output_format=mp3_44100_128" in seen["url"] and KEY not in seen["url"]
    assert seen["key"] == KEY
    assert seen["body"] == {"text": "Xin chào.", "model_id": "eleven_turbo_v2_5", "language_code": "vi"}  # speed 1.0: no settings
    assert result.audio_format == "mp3" and 0.9 < result.duration_seconds < 1.1  # 16 kB of 128 kbit/s mp3


@pytest.mark.parametrize(("asked", "sent"), [(1.5, 1.2), (0.5, 0.7), (1.1, 1.1)])
def test_speed_is_clamped_to_what_elevenlabs_accepts(asked: float, sent: float) -> None:
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, content=b"audio")

    provider(handler).synthesize("Chào", speed=asked)
    assert bodies[0]["voice_settings"] == {"speed": sent}


def test_errors_are_readable_and_never_contain_the_key() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(402, json={"detail": {"status": "payment_required", "message": "Free users cannot use library voices via the API."}})

    with pytest.raises(TTSProviderError) as refused:
        provider(refuse).synthesize("Chào")
    assert "Free users cannot use library voices" in str(refused.value) and "402" in str(refused.value) and KEY not in str(refused.value)

    with pytest.raises(RateLimitError):
        provider(lambda r: httpx.Response(429, json={"detail": {"message": "slow down"}})).synthesize("Chào")

    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(TTSProviderError, match="Cannot reach ElevenLabs"):
        provider(unreachable).synthesize("Chào")
    with pytest.raises(TTSProviderError, match="ELEVENLABS_API_KEY"):
        provider(lambda r: httpx.Response(200), key="").synthesize("Chào")
    with pytest.raises(TTSProviderError, match="empty"):
        provider(lambda r: httpx.Response(200, content=b"x")).synthesize("   ")


def test_voices_come_from_the_account_or_fall_back_to_the_configured_list() -> None:
    listed = provider(lambda r: httpx.Response(200, json={"voices": [
        {"voice_id": "v1", "name": "Mai", "labels": {"gender": "female", "descriptive": "calm"}}, {"voice_id": "v2"}]})).list_voices()
    assert [(v.voice_id, v.display_name, v.gender, v.style, v.language) for v in listed] == [
        ("v1", "Mai", "female", "calm", "vi"), ("v2", "v2", None, None, "vi")]

    # a key restricted to text-to-speech (no voices_read permission): the configured voices are offered instead
    fallback = provider(lambda r: httpx.Response(401, json={"detail": {"message": "missing the permission voices_read"}})).list_voices()
    assert [v.display_name for v in fallback] == ["Sarah", "Alice", "George", "Daniel"]
    assert fallback[0].gender == "female" and fallback[2].gender == "male"


def test_parse_voices_and_cache_namespace() -> None:
    assert [(v.voice_id, v.display_name, v.gender) for v in parse_voices("a:Ann:female, b:Bo , c", "vi")] == [
        ("a", "Ann", "female"), ("b", "Bo", None), ("c", "c", None)]
    assert provider(lambda r: httpx.Response(200)).cache_namespace == "elevenlabs:eleven_turbo_v2_5"
    assert provider(lambda r: httpx.Response(200)).supports_cloning is False


def test_the_factory_and_the_voice_shape_know_elevenlabs(monkeypatch) -> None:
    from src.core.config import get_settings
    from src.core.player.cache_manager import voice_provider_hint
    from src.core.tts.factory import TTSFactory

    monkeypatch.setenv("TTS_PROVIDER", "elevenlabs")
    monkeypatch.setenv("ELEVENLABS_API_KEY", KEY)
    monkeypatch.delenv("MOCK_TTS", raising=False)
    monkeypatch.delenv("TESTING", raising=False)
    get_settings.cache_clear()
    try:
        built = TTSFactory.create_provider()
        assert built.provider_name == "elevenlabs" and built.default_voice == "EXAVITQu4vr4xnSDxMaL"
        assert get_settings().effective_default_voice == "EXAVITQu4vr4xnSDxMaL"
    finally:
        get_settings.cache_clear()
    assert voice_provider_hint("EXAVITQu4vr4xnSDxMaL") == "elevenlabs" and voice_provider_hint("0" * 32) == "heygen"
