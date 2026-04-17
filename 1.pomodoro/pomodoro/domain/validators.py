"""設定値のバリデーション"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    focus_minutes: int
    short_break_minutes: int
    long_break_minutes: int
    long_break_interval: int


class ValidationError(Exception):
    """バリデーションエラー"""
    pass


_RULES = {
    "focus_minutes": (1, 60),
    "short_break_minutes": (1, 30),
    "long_break_minutes": (1, 60),
    "long_break_interval": (2, 10),
}


def validate_settings(settings: Settings) -> None:
    """
    設定値を検証する。不正な値がある場合は ValidationError を送出する。

    :param settings: 検証する設定
    :raises ValidationError: バリデーション失敗時
    """
    for field, (min_val, max_val) in _RULES.items():
        value = getattr(settings, field)
        if not isinstance(value, int):
            raise ValidationError(f"{field} は整数でなければなりません。")
        if not (min_val <= value <= max_val):
            raise ValidationError(
                f"{field} は {min_val} 以上 {max_val} 以下でなければなりません。"
                f" 指定値: {value}"
            )
