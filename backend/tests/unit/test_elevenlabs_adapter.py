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
    assert seen["body"] == {"text": "Xin chào.", "model_id": "eleven_v4_turbo", "language_code": "vi"}  # speed 1.0: no settings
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
        ("v1", "Mai", "female", None, "vi"), ("v2", "v2", None, None, "vi")]  # style comes from use_case only

    # a key restricted to text-to-speech (no voices_read permission): the configured voices are offered instead
    fallback = provider(lambda r: httpx.Response(401, json={"detail": {"message": "missing the permission voices_read"}})).list_voices()
    assert [v.display_name for v in fallback] == ["Sarah", "Alice", "George", "Daniel"]
    assert fallback[0].gender == "female" and fallback[2].gender == "male"


def test_parse_voices_and_cache_namespace() -> None:
    assert [(v.voice_id, v.display_name, v.gender) for v in parse_voices("a:Ann:female, b:Bo , c", "vi")] == [
        ("a", "Ann", "female"), ("b", "Bo", None), ("c", "c", None)]
    assert provider(lambda r: httpx.Response(200)).cache_namespace == "elevenlabs:eleven_v4_turbo"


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


def test_cloning_uploads_the_sample_with_name_and_language_and_returns_the_new_id(tmp_path) -> None:
    sample = tmp_path / "mau.wav"
    sample.write_bytes(b"RIFF....WAVEfake")
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(method=request.method, path=request.url.path, body=request.content, type=request.headers["content-type"])
        return httpx.Response(200, json={"voice_id": "new123"})

    p = provider(handler)
    assert p.supports_cloning and p.clone_sample_seconds == (10.0, 120.0)
    assert p.clone_voice(str(sample), "Giọng của tôi", "vi") == "new123"
    assert (seen["method"], seen["path"]) == ("POST", "/v1/voices/add") and seen["type"].startswith("multipart/form-data")
    body = seen["body"]
    assert "Giọng của tôi".encode() in body and b'{"language": "vi"}' in body and b'filename="mau.wav"' in body and b"WAVEfake" in body


def test_cloning_refused_by_the_plan_or_without_an_id_is_a_readable_error(tmp_path) -> None:
    sample = tmp_path / "mau.mp3"
    sample.write_bytes(b"ID3")
    refused = provider(lambda r: httpx.Response(401, json={"detail": {"message": "Your subscription does not include instant voice cloning."}}))
    with pytest.raises(TTSProviderError, match="does not include instant voice cloning") as error:
        refused.clone_voice(str(sample), "x")
    assert KEY not in str(error.value)
    with pytest.raises(TTSProviderError, match="did not return"):
        provider(lambda r: httpx.Response(200, json={})).clone_voice(str(sample), "x")


def test_deleting_a_voice_that_is_already_gone_is_fine_but_other_failures_are_not() -> None:
    calls: list[str] = []

    def ok(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        return httpx.Response(200, json={"status": "ok"})

    provider(ok).delete_voice("abc")
    assert calls == ["DELETE /v1/voices/abc"]
    provider(lambda r: httpx.Response(400, json={"detail": {"message": "A voice with voice_id abc does not exist."}})).delete_voice("abc")
    provider(lambda r: httpx.Response(404)).delete_voice("abc")
    with pytest.raises(TTSProviderError):
        provider(lambda r: httpx.Response(500)).delete_voice("abc")


def test_listed_voices_carry_their_own_language_a_filterable_style_and_a_short_name() -> None:
    account = {"voices": [
        {"voice_id": "r", "name": "Roger - Laid-Back, Casual, Resonant", "labels": {"language": "en", "gender": "male", "use_case": "conversational"}},
        {"voice_id": "m", "name": "Mai – Natural, bright", "labels": {"language": "vi", "gender": "female", "use_case": "narrative_story"}},
        {"voice_id": "x", "name": "VietNam DangTungDuy 2", "labels": {"use_case": "some_new_thing"}},
        {"voice_id": "y", "name": "Plain"},
    ]}
    roger, mai, odd, plain = provider(lambda r: httpx.Response(200, json=account)).list_voices()
    assert (roger.display_name, roger.description, roger.language, roger.style) == ("Roger", "Laid-Back, Casual, Resonant", "en", "Trò chuyện")
    assert (mai.display_name, mai.language, mai.gender, mai.style) == ("Mai", "vi", "female", "Kể chuyện")
    assert (odd.display_name, odd.description, odd.language, odd.style) == ("VietNam DangTungDuy 2", None, "vi", "Some new thing")  # no label: configured language
    assert (plain.style, plain.gender) == (None, None)
