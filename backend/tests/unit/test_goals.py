"""Streak and badge arithmetic."""

from __future__ import annotations

from src.core.analytics.goals import badges, streaks


def _days(*minutes: float) -> list[dict]:
    return [{"date": f"2026-12-{i + 1:02d}", "minutes": m} for i, m in enumerate(minutes)]


def test_streak_runs_back_from_today_and_a_quiet_today_does_not_break_it_yet() -> None:
    assert streaks(_days(0, 5, 5, 5)) == (3, 3)
    assert streaks(_days(5, 5, 0, 5, 5, 5, 0)) == (3, 3)  # today (the 7th) is quiet but the day is not over
    assert streaks(_days(5, 5, 5, 0, 0)) == (0, 3)  # yesterday was quiet too: the streak is gone, the best stays
    assert streaks(_days(0)) == (0, 0) and streaks([]) == (0, 0)
    assert streaks(_days(0.5, 0.9)) == (0, 0)  # under a minute is not listening


def test_badges_are_earned_at_their_targets_and_show_progress() -> None:
    result = {b["id"]: b for b in badges(best_streak=7, total_minutes=630, books=1)}
    assert [k for k, b in result.items() if b["earned"]] == ["first", "streak3", "streak7", "hours10", "books1"]
    assert result["streak30"]["progress"] == 7 and result["streak30"]["target"] == 30
    assert result["hours50"]["progress"] == 10.5
    assert not any(b["earned"] for b in badges(0, 0, 0))
