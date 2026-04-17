"""時間計算の純粋関数"""
from datetime import datetime, timedelta


def calc_remaining_seconds(end_time: datetime, now: datetime) -> int:
    """
    終了時刻と現在時刻から残り秒数を計算する。
    負の値は 0 に丸める。

    :param end_time: セッションの終了予定時刻
    :param now: 現在時刻
    :return: 残り秒数（最小値 0）
    """
    delta = end_time - now
    return max(0, int(delta.total_seconds()))


def calc_end_time(start_time: datetime, duration_minutes: int) -> datetime:
    """
    開始時刻と継続時間（分）からセッション終了時刻を計算する。

    :param start_time: セッション開始時刻
    :param duration_minutes: 継続時間（分）
    :return: 終了予定時刻
    """
    return start_time + timedelta(minutes=duration_minutes)


def calc_next_start_time(end_time: datetime) -> datetime:
    """
    次のセッション開始時刻を計算する（現状は直前セッション終了時刻と等しい）。

    :param end_time: 前セッションの終了時刻
    :return: 次セッションの開始時刻
    """
    return end_time
