"""時刻抽象化 (Clock インターフェース)"""
from abc import ABC, abstractmethod
from datetime import datetime, timezone


class Clock(ABC):
    """現在時刻を取得するインターフェース"""

    @abstractmethod
    def now(self) -> datetime:
        """現在時刻を返す（タイムゾーン付き推奨）"""


class SystemClock(Clock):
    """本番用: システム時刻を返す"""

    def now(self) -> datetime:
        return datetime.now(tz=timezone.utc)


class FixedClock(Clock):
    """テスト用: 固定時刻を返す"""

    def __init__(self, fixed_time: datetime) -> None:
        self._fixed_time = fixed_time

    def now(self) -> datetime:
        return self._fixed_time

    def set_time(self, new_time: datetime) -> None:
        """テスト中に時刻を変更する"""
        self._fixed_time = new_time
