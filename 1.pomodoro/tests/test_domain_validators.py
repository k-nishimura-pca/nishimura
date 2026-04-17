"""バリデーションのテスト"""
import pytest
from pomodoro.domain.validators import Settings, ValidationError, validate_settings


def valid_settings(**overrides) -> Settings:
    defaults = dict(
        focus_minutes=25,
        short_break_minutes=5,
        long_break_minutes=15,
        long_break_interval=4,
    )
    defaults.update(overrides)
    return Settings(**defaults)


class TestValidSettings:
    def test_default_valid(self):
        validate_settings(valid_settings())  # 例外が起きなければ OK

    def test_boundary_min_focus(self):
        validate_settings(valid_settings(focus_minutes=1))

    def test_boundary_max_focus(self):
        validate_settings(valid_settings(focus_minutes=60))

    def test_boundary_min_interval(self):
        validate_settings(valid_settings(long_break_interval=2))

    def test_boundary_max_interval(self):
        validate_settings(valid_settings(long_break_interval=10))


class TestInvalidSettings:
    def test_focus_too_small(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(focus_minutes=0))

    def test_focus_too_large(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(focus_minutes=61))

    def test_short_break_too_large(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(short_break_minutes=31))

    def test_long_break_too_small(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(long_break_minutes=0))

    def test_interval_too_small(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(long_break_interval=1))

    def test_interval_too_large(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(long_break_interval=11))

    def test_non_integer_raises(self):
        with pytest.raises(ValidationError):
            validate_settings(valid_settings(focus_minutes=25.5))  # type: ignore
