"""Clock のテスト"""
from datetime import datetime, timezone
from pomodoro.domain.clock import SystemClock, FixedClock


class TestSystemClock:
    def test_returns_datetime(self):
        clock = SystemClock()
        result = clock.now()
        assert isinstance(result, datetime)
        assert result.tzinfo is not None


class TestFixedClock:
    def test_returns_fixed_time(self):
        fixed = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        clock = FixedClock(fixed)
        assert clock.now() == fixed

    def test_set_time(self):
        t1 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        t2 = datetime(2026, 1, 1, 13, 0, 0, tzinfo=timezone.utc)
        clock = FixedClock(t1)
        clock.set_time(t2)
        assert clock.now() == t2
