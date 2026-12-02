"""The administrator's statistics page and its Excel/CSV export."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.auth_helpers import make_user, sign_in, user_by_name
from tests.integration.test_accounts import _book, app  # noqa: F401  (fixture and helper)
from tests.integration.test_api_extended import provider  # noqa: F401


@pytest.fixture
def people(app: TestClient, test_engine: Engine, provider):  # noqa: F811
    alice = make_user(test_engine, "alice")
    admin = user_by_name(test_engine, "admin")
    return alice, admin, sign_in(TestClient(app.app), test_engine, alice), sign_in(TestClient(app.app), test_engine, admin)


def _listen(engine: Engine, user: int, book: int, seconds: int) -> None:
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO reading_sessions (book_id, user_id, start_time, end_time, duration_seconds, sentences_read, words_read) "
            "VALUES (:b, :u, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, :s, 10, 100)"), {"b": book, "u": user, "s": seconds})


def test_members_cannot_read_the_system_statistics(people) -> None:
    _, _, alice_c, admin_c = people
    for url in ("/api/admin/stats", "/api/admin/stats/export"):
        assert alice_c.get(url).status_code == 403
        assert admin_c.get(url).status_code == 200


def test_the_report_counts_members_only_and_never_the_admins_own_previews(people, test_engine: Engine) -> None:
    alice, admin, _, admin_c = people
    book = _book(test_engine, admin.id, "Sách hệ thống", public=True)
    _listen(test_engine, alice.id, book, 600)
    _listen(test_engine, admin.id, book, 9999)  # an administrator's preview
    report = admin_c.get("/api/admin/stats?days=7").json()
    assert report["totals"] == {"members": 2, "admins": 1, "public_books": 1, "listeners": 1, "sessions": 1, "hours": 0.2, "words": 100}
    assert len(report["daily"]) == 7 and report["daily"][-1]["minutes"] == 10.0 and report["daily"][-1]["listeners"] == 1
    assert [(b["title"], b["minutes"], b["listeners"]) for b in report["top_books"]] == [("Sách hệ thống", 10.0, 1)]
    assert report["tts"]["daily_char_limit"] == 0 and report["tts"]["chars_today"] == 0


def test_days_are_validated(people) -> None:
    *_, admin_c = people
    assert admin_c.get("/api/admin/stats?days=0").status_code == 400
    assert admin_c.get("/api/admin/stats?days=9999").status_code == 400


def test_export_as_excel_and_csv(people, test_engine: Engine) -> None:
    alice, admin, _, admin_c = people
    _listen(test_engine, alice.id, _book(test_engine, admin.id, "Sách xuất", public=True), 300)
    csv = admin_c.get("/api/admin/stats/export?days=2&format=csv")
    assert csv.headers["content-disposition"].startswith("attachment") and csv.content.startswith(b"\xef\xbb\xbf")  # BOM: Excel reads Vietnamese
    lines = csv.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "Ngày,Người nghe,Phiên nghe,Phút nghe,Ký tự gửi TTS" and len(lines) == 3
    openpyxl = pytest.importorskip("openpyxl")
    xlsx = admin_c.get("/api/admin/stats/export?days=2&format=xlsx")
    book = openpyxl.load_workbook(io.BytesIO(xlsx.content))
    assert book.sheetnames == ["Tổng quan", "Theo ngày", "Sách nghe nhiều", "Thể loại"]
    assert [c.value for c in book["Sách nghe nhiều"][1]][:2] == ["book_id", "title"] and book["Sách nghe nhiều"]["B2"].value == "Sách xuất"
