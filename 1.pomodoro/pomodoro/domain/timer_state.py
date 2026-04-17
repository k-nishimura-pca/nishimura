"""タイマー状態定義と遷移ロジック"""
from enum import Enum, auto
from dataclasses import dataclass


class State(Enum):
    IDLE = auto()
    FOCUS = auto()
    SHORT_BREAK = auto()
    LONG_BREAK = auto()
    PAUSED = auto()


class InvalidTransitionError(Exception):
    """無効な状態遷移を試みた場合に送出される例外"""
    pass


# 有効な遷移テーブル: {現在の状態: {イベント: 次の状態}}
# イベントは文字列で表現する
_TRANSITIONS: dict[State, dict[str, State]] = {
    State.IDLE: {
        "start_focus": State.FOCUS,
    },
    State.FOCUS: {
        "complete": State.SHORT_BREAK,
        "complete_long": State.LONG_BREAK,
        "pause": State.PAUSED,
    },
    State.SHORT_BREAK: {
        "start_focus": State.FOCUS,
        "pause": State.PAUSED,
    },
    State.LONG_BREAK: {
        "start_focus": State.FOCUS,
        "pause": State.PAUSED,
    },
    State.PAUSED: {
        "resume": State.FOCUS,
        "stop": State.IDLE,
    },
}


@dataclass(frozen=True)
class TimerContext:
    """タイマーの実行コンテキスト（状態遷移の判断に使う情報）"""
    state: State
    completed_focus_count: int = 0  # 完了した集中セッション数


def transition(context: TimerContext, event: str, long_break_interval: int = 4) -> TimerContext:
    """
    状態遷移を実行して新しいコンテキストを返す。

    :param context: 現在のコンテキスト
    :param event: 発生イベント ("start_focus", "complete", "pause", "resume", "stop")
    :param long_break_interval: 長休憩に切り替わる集中セッション数
    :return: 新しいコンテキスト
    :raises InvalidTransitionError: 無効な遷移の場合
    """
    current_state = context.state
    available = _TRANSITIONS.get(current_state, {})

    # FOCUS 完了時: 長休憩か短休憩かを自動判定
    if current_state == State.FOCUS and event == "complete":
        new_count = context.completed_focus_count + 1
        if new_count % long_break_interval == 0:
            return TimerContext(state=State.LONG_BREAK, completed_focus_count=new_count)
        else:
            return TimerContext(state=State.SHORT_BREAK, completed_focus_count=new_count)

    if event not in available:
        raise InvalidTransitionError(
            f"状態 '{current_state.name}' からイベント '{event}' による遷移は無効です。"
            f" 有効なイベント: {list(available.keys())}"
        )

    new_state = available[event]
    new_count = context.completed_focus_count
    return TimerContext(state=new_state, completed_focus_count=new_count)
