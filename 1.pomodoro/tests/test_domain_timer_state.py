"""タイマー状態遷移のテスト"""
import pytest
from pomodoro.domain.timer_state import State, TimerContext, transition, InvalidTransitionError


def make_ctx(state: State, count: int = 0) -> TimerContext:
    return TimerContext(state=state, completed_focus_count=count)


class TestNormalTransitions:
    def test_idle_to_focus(self):
        ctx = transition(make_ctx(State.IDLE), "start_focus")
        assert ctx.state == State.FOCUS

    def test_focus_complete_to_short_break(self):
        ctx = transition(make_ctx(State.FOCUS, count=0), "complete", long_break_interval=4)
        assert ctx.state == State.SHORT_BREAK
        assert ctx.completed_focus_count == 1

    def test_focus_complete_to_long_break_at_interval(self):
        ctx = transition(make_ctx(State.FOCUS, count=3), "complete", long_break_interval=4)
        assert ctx.state == State.LONG_BREAK
        assert ctx.completed_focus_count == 4

    def test_focus_pause(self):
        ctx = transition(make_ctx(State.FOCUS), "pause")
        assert ctx.state == State.PAUSED

    def test_short_break_to_focus(self):
        ctx = transition(make_ctx(State.SHORT_BREAK), "start_focus")
        assert ctx.state == State.FOCUS

    def test_long_break_to_focus(self):
        ctx = transition(make_ctx(State.LONG_BREAK), "start_focus")
        assert ctx.state == State.FOCUS

    def test_paused_resume(self):
        ctx = transition(make_ctx(State.PAUSED), "resume")
        assert ctx.state == State.FOCUS

    def test_paused_stop(self):
        ctx = transition(make_ctx(State.PAUSED), "stop")
        assert ctx.state == State.IDLE


class TestLongBreakAutoSwitch:
    def test_long_break_interval_2(self):
        ctx = transition(make_ctx(State.FOCUS, count=1), "complete", long_break_interval=2)
        assert ctx.state == State.LONG_BREAK

    def test_short_break_before_interval(self):
        ctx = transition(make_ctx(State.FOCUS, count=0), "complete", long_break_interval=4)
        assert ctx.state == State.SHORT_BREAK

    def test_count_increments_correctly(self):
        ctx = make_ctx(State.FOCUS, count=5)
        result = transition(ctx, "complete", long_break_interval=4)
        assert result.completed_focus_count == 6


class TestInvalidTransitions:
    def test_idle_cannot_complete(self):
        with pytest.raises(InvalidTransitionError):
            transition(make_ctx(State.IDLE), "complete")

    def test_idle_cannot_pause(self):
        with pytest.raises(InvalidTransitionError):
            transition(make_ctx(State.IDLE), "pause")

    def test_focus_cannot_stop_directly(self):
        with pytest.raises(InvalidTransitionError):
            transition(make_ctx(State.FOCUS), "stop")

    def test_paused_cannot_complete(self):
        with pytest.raises(InvalidTransitionError):
            transition(make_ctx(State.PAUSED), "complete")

    def test_unknown_event(self):
        with pytest.raises(InvalidTransitionError):
            transition(make_ctx(State.FOCUS), "unknown_event")
