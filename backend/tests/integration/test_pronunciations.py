"""Administrators' pronunciation lexicon: managed in the admin panel, applied to what is synthesised."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from src.core.tts import lexicon
from tests.auth_helpers import make_user, sign_in, user_by_name
from tests.integration.test_accounts import app  # noqa: F401  (fixture)
from tests.integration.test_api_extended import provider  # noqa: F401


@pytest.fixture
def people(app: TestClient, test_engine: Engine, provider):  # noqa: F811
    lexicon.invalidate()
    yield (sign_in(TestClient(app.app), test_engine, make_user(test_engine, "alice")),
           sign_in(TestClient(app.app), test_engine, user_by_name(test_engine, "admin")))
    lexicon.invalidate()


def test_only_admins_manage_the_lexicon(people) -> None:
    alice, admin = people
    assert alice.get("/api/admin/pronunciations").status_code == 403
    assert alice.post("/api/admin/pronunciations", json={"word": "a", "spoken": "b"}).status_code == 403
    assert admin.get("/api/admin/pronunciations").json() == []


def test_add_list_delete_and_duplicates_ignore_case(people) -> None:
    _, admin = people
    created = admin.post("/api/admin/pronunciations", json={"word": "  TTS ", "spoken": "tê  tê ét"})
    assert created.status_code == 201 and created.json()["word"] == "TTS" and created.json()["spoken"] == "tê tê ét"
    assert admin.post("/api/admin/pronunciations", json={"word": "tts", "spoken": "x"}).status_code == 409
    assert admin.post("/api/admin/pronunciations", json={"word": "  ", "spoken": "x"}).status_code in (400, 422)
    assert [e["word"] for e in admin.get("/api/admin/pronunciations").json()] == ["TTS"]
    assert admin.delete(f"/api/admin/pronunciations/{created.json()['id']}").status_code == 204
    assert admin.delete(f"/api/admin/pronunciations/{created.json()['id']}").status_code == 404
    assert admin.get("/api/admin/pronunciations").json() == []


def test_synthesis_hears_the_lexicon_and_a_change_takes_effect_at_once(people, test_engine: Engine, provider, tmp_path, monkeypatch) -> None:  # noqa: F811
    from src.core.player.audio_service import get_or_create_audio

    _, admin = people
    spoken: list[str] = []
    real = provider.synthesize
    monkeypatch.setattr(provider, "synthesize", lambda text, voice, speed=1.0: (spoken.append(text), real(text=text, voice=voice, speed=speed))[1])
    monkeypatch.setenv("AUDIO_CACHE_DIR", str(tmp_path / "cache"))
    get_or_create_audio(test_engine, 0, "Hệ thống TTS mới.", "voice", 1.0, provider)
    admin.post("/api/admin/pronunciations", json={"word": "TTS", "spoken": "tê tê ét"})  # the route drops the cached lexicon
    get_or_create_audio(test_engine, 0, "Hệ thống TTS mới.", "voice", 1.0, provider)
    assert spoken == ["Hệ thống TTS mới.", "Hệ thống tê tê ét mới."]
