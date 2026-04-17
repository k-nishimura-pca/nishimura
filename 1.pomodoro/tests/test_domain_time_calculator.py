"""時間計算のテスト"""
from datetime import datetime, timezone, timedelta
from pomodoro.domain.time_calculator import calc_remaining_seconds, calc_end_time, calc_next_start_time


def utc(year=2026, month=1, day=1, hour=0, minute=0, second=0) -> datetime:
    return datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)


class TestCalcRemainingSeconds:
    def test_normal_remaining(self):
        end = utc(hour=1, minute=0, second=0)
        now = utc(hour=0, minute=55, second=0)
        assert calc_remaining_seconds(end, now) == 300

    def test_expired_returns_zero(self):
        end = utc(hour=0, minute=0, second=0)
        now = utc(hour=0, minute=5, second=0)
        assert calc_remaining_seconds(end, now) == 0

    def test_exactly_zero(self):
        t = utc(hour=1)
        assert calc_remaining_seconds(t, t) == 0


class TestCalcEndTime:
    def test_25_minutes(self):
        start = utc(hour=9, minute=0)
        end = calc_end_time(start, duration_minutes=25)
        assert end == utc(hour=9, minute=25)

    def test_5_minutes(self):
        start = utc(hour=12, minute=55)
        end = calc_end_time(start, duration_minutes=5)
        assert end == utc(hour=13, minute=0)


class TestCalcNextStartTime:
    def test_next_start_equals_end(self):
        end = utc(hour=10, minute=30)
        assert calc_next_start_time(end) == end
