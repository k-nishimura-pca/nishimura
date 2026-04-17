"""
ポモドーロタイマー with ゲーミフィケーション

機能:
- ポモドーロタイマー（作業25分/短い休憩5分/長い休憩15分）
- 経験値（XP）とレベルアップ
- 達成バッジ（3日連続、今週10回など）
- 週間/月間統計グラフ
- ストリーク（連続日数）可視化
"""

import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# ────────────────────────────────────────────────────────────
# 定数
# ────────────────────────────────────────────────────────────
DATA_FILE = Path(__file__).parent / "user_data.json"

WORK_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
POMODOROS_UNTIL_LONG_BREAK = 4

XP_PER_POMODORO = 50
XP_PER_LEVEL = 200  # 1レベルアップに必要なXP

BADGES = {
    "first_pomodoro": {
        "name": "🍅 初めての一歩",
        "desc": "最初のポモドーロを完了",
        "condition": lambda stats: stats["total_pomodoros"] >= 1,
    },
    "streak_3": {
        "name": "🔥 3日連続",
        "desc": "3日連続でポモドーロを実施",
        "condition": lambda stats: stats["current_streak"] >= 3,
    },
    "streak_7": {
        "name": "🌟 一週間連続",
        "desc": "7日連続でポモドーロを実施",
        "condition": lambda stats: stats["current_streak"] >= 7,
    },
    "streak_30": {
        "name": "🏆 30日連続",
        "desc": "30日連続でポモドーロを実施",
        "condition": lambda stats: stats["current_streak"] >= 30,
    },
    "weekly_10": {
        "name": "💪 今週10回",
        "desc": "今週10回のポモドーロを完了",
        "condition": lambda stats: _weekly_count(stats) >= 10,
    },
    "weekly_25": {
        "name": "⚡ 今週25回",
        "desc": "今週25回のポモドーロを完了",
        "condition": lambda stats: _weekly_count(stats) >= 25,
    },
    "total_50": {
        "name": "🎖️ 累計50回",
        "desc": "累計50回のポモドーロを完了",
        "condition": lambda stats: stats["total_pomodoros"] >= 50,
    },
    "total_100": {
        "name": "🥇 百戦錬磨",
        "desc": "累計100回のポモドーロを完了",
        "condition": lambda stats: stats["total_pomodoros"] >= 100,
    },
    "level_5": {
        "name": "📈 レベル5到達",
        "desc": "レベル5に到達",
        "condition": lambda stats: _calc_level(stats["total_xp"]) >= 5,
    },
    "level_10": {
        "name": "🎓 レベル10到達",
        "desc": "レベル10に到達",
        "condition": lambda stats: _calc_level(stats["total_xp"]) >= 10,
    },
}

# ────────────────────────────────────────────────────────────
# ヘルパー関数
# ────────────────────────────────────────────────────────────

def _calc_level(total_xp: int) -> int:
    return max(1, 1 + total_xp // XP_PER_LEVEL)


def _xp_for_next_level(total_xp: int) -> tuple[int, int]:
    """現在レベルでの進捗XP, 次レベルまでのXP を返す"""
    level = _calc_level(total_xp)
    level_start_xp = (level - 1) * XP_PER_LEVEL
    progress = total_xp - level_start_xp
    return progress, XP_PER_LEVEL


def _weekly_count(stats: dict) -> int:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    count = 0
    for entry in stats.get("history", []):
        entry_date = date.fromisoformat(entry["date"])
        if entry_date >= week_start:
            count += entry["count"]
    return count


# ────────────────────────────────────────────────────────────
# データ永続化
# ────────────────────────────────────────────────────────────

def _default_stats() -> dict:
    return {
        "total_pomodoros": 0,
        "total_xp": 0,
        "current_streak": 0,
        "last_active_date": None,
        "max_streak": 0,
        "earned_badges": [],
        "history": [],  # [{"date": "YYYY-MM-DD", "count": N}]
    }


def load_stats() -> dict:
    if DATA_FILE.exists():
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
        # 後方互換: キー補完
        default = _default_stats()
        for k, v in default.items():
            data.setdefault(k, v)
        return data
    return _default_stats()


def save_stats(stats: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


# ────────────────────────────────────────────────────────────
# ゲーミフィケーション処理
# ────────────────────────────────────────────────────────────

def _update_streak(stats: dict, today: date) -> None:
    last = stats.get("last_active_date")
    if last is None:
        stats["current_streak"] = 1
    else:
        last_date = date.fromisoformat(last)
        delta = (today - last_date).days
        if delta == 1:
            stats["current_streak"] += 1
        elif delta > 1:
            stats["current_streak"] = 1
        # delta == 0: 同じ日なので変更なし
    stats["max_streak"] = max(stats["max_streak"], stats["current_streak"])
    stats["last_active_date"] = today.isoformat()


def _update_history(stats: dict, today: date) -> None:
    today_str = today.isoformat()
    for entry in stats["history"]:
        if entry["date"] == today_str:
            entry["count"] += 1
            return
    stats["history"].append({"date": today_str, "count": 1})


def check_and_award_badges(stats: dict) -> list[str]:
    """新たに獲得したバッジのリストを返す"""
    newly_earned = []
    for badge_id, badge in BADGES.items():
        if badge_id not in stats["earned_badges"]:
            if badge["condition"](stats):
                stats["earned_badges"].append(badge_id)
                newly_earned.append(badge_id)
    return newly_earned


def record_pomodoro_completion(stats: dict) -> tuple[int, list[str]]:
    """ポモドーロ完了を記録し、獲得XPと新バッジリストを返す"""
    today = date.today()
    stats["total_pomodoros"] += 1
    stats["total_xp"] += XP_PER_POMODORO
    _update_streak(stats, today)
    _update_history(stats, today)
    new_badges = check_and_award_badges(stats)
    save_stats(stats)
    return XP_PER_POMODORO, new_badges


# ────────────────────────────────────────────────────────────
# UI コンポーネント
# ────────────────────────────────────────────────────────────

def render_level_card(stats: dict) -> None:
    level = _calc_level(stats["total_xp"])
    progress_xp, next_xp = _xp_for_next_level(stats["total_xp"])
    pct = int(progress_xp / next_xp * 100)

    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,#1a1a2e,#16213e);
                    border-radius:16px;padding:20px;color:white;margin-bottom:16px;">
          <div style="font-size:0.85rem;opacity:0.7;margin-bottom:4px;">現在レベル</div>
          <div style="font-size:2.5rem;font-weight:bold;line-height:1;">Lv.{level}</div>
          <div style="margin:12px 0 6px;font-size:0.8rem;opacity:0.7;">
            次のレベルまで {next_xp - progress_xp} XP
          </div>
          <div style="background:rgba(255,255,255,0.15);border-radius:999px;height:10px;">
            <div style="background:linear-gradient(90deg,#f7971e,#ffd200);
                        border-radius:999px;height:10px;width:{pct}%;
                        transition:width .5s ease;"></div>
          </div>
          <div style="margin-top:8px;font-size:0.85rem;">
            ⭐ 累計 {stats['total_xp']} XP
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_streak_card(stats: dict) -> None:
    streak = stats["current_streak"]
    max_streak = stats["max_streak"]

    flame_count = min(streak, 10)
    flames = "🔥" * flame_count if flame_count > 0 else "💤"

    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,#f7971e,#e74c3c);
                    border-radius:16px;padding:20px;color:white;margin-bottom:16px;">
          <div style="font-size:0.85rem;opacity:0.85;margin-bottom:4px;">連続記録（ストリーク）</div>
          <div style="font-size:2.5rem;font-weight:bold;line-height:1;">{streak} 日</div>
          <div style="font-size:1.5rem;margin:8px 0;">{flames}</div>
          <div style="font-size:0.85rem;opacity:0.85;">最高記録: {max_streak} 日</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_badges(stats: dict) -> None:
    st.subheader("🏅 達成バッジ")
    cols = st.columns(2)
    earned = set(stats["earned_badges"])
    for i, (badge_id, badge) in enumerate(BADGES.items()):
        col = cols[i % 2]
        if badge_id in earned:
            col.success(f"**{badge['name']}**\n\n{badge['desc']}")
        else:
            col.markdown(
                f"""<div style="padding:12px;border-radius:8px;
                              background:#f0f0f0;color:#999;margin-bottom:8px;">
                    <span style="filter:grayscale(1);opacity:.5;font-size:1.2rem;">
                        {badge['name'].split()[0]}
                    </span>
                    <strong style="opacity:.5;"> {' '.join(badge['name'].split()[1:])}</strong>
                    <br><small style="opacity:.5;">{badge['desc']}</small>
                </div>""",
                unsafe_allow_html=True,
            )


def render_stats_charts(stats: dict) -> None:
    st.subheader("📊 統計グラフ")
    history = stats.get("history", [])
    if not history:
        st.info("まだデータがありません。ポモドーロを完了すると統計が表示されます。")
        return

    # 過去30日のデータを整形
    today = date.today()
    dates_30 = [today - timedelta(days=i) for i in range(29, -1, -1)]
    history_map = {e["date"]: e["count"] for e in history}
    counts_30 = [history_map.get(d.isoformat(), 0) for d in dates_30]
    labels_30 = [d.strftime("%m/%d") for d in dates_30]

    # 過去7週分の週次集計
    week_labels = []
    week_counts = []
    for w in range(6, -1, -1):
        week_end = today - timedelta(days=today.weekday() + 7 * w)
        week_start = week_end - timedelta(days=6)
        count = sum(
            history_map.get((week_start + timedelta(days=d)).isoformat(), 0)
            for d in range(7)
        )
        week_labels.append(week_start.strftime("%m/%d") + "~")
        week_counts.append(count)

    tab1, tab2 = st.tabs(["📅 日次（過去30日）", "📆 週次（過去7週）"])

    with tab1:
        fig = go.Figure(
            go.Bar(
                x=labels_30,
                y=counts_30,
                marker_color=[
                    "#e74c3c" if c > 0 else "#e0e0e0" for c in counts_30
                ],
            )
        )
        fig.update_layout(
            title="日別ポモドーロ完了数",
            xaxis_title="日付",
            yaxis_title="完了数",
            plot_bgcolor="white",
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

        # 完了率（過去30日中何日ポモドーロを実施したか）
        active_days = sum(1 for c in counts_30 if c > 0)
        completion_rate = active_days / 30 * 100
        avg_on_active = (
            sum(counts_30) / active_days if active_days > 0 else 0
        )
        c1, c2, c3 = st.columns(3)
        c1.metric("活動日数（30日）", f"{active_days} 日")
        c2.metric("活動率", f"{completion_rate:.0f}%")
        c3.metric("活動日の平均完了数", f"{avg_on_active:.1f} 回")

    with tab2:
        fig2 = go.Figure(
            go.Bar(
                x=week_labels,
                y=week_counts,
                marker_color="#3498db",
            )
        )
        fig2.update_layout(
            title="週別ポモドーロ完了数",
            xaxis_title="週",
            yaxis_title="完了数",
            plot_bgcolor="white",
            height=350,
        )
        st.plotly_chart(fig2, use_container_width=True)


# ────────────────────────────────────────────────────────────
# タイマーロジック（Streamlit session_state）
# ────────────────────────────────────────────────────────────

def init_session() -> None:
    defaults = {
        "mode": "work",           # "work" | "short_break" | "long_break"
        "running": False,
        "elapsed": 0,             # 経過秒数
        "start_time": None,       # タイマー開始時刻（epoch）
        "pomodoro_count": 0,      # 今セッションの完了数
        "stats": load_stats(),
        "notification": None,     # 表示する通知メッセージ
        "new_badges": [],
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def _mode_duration(mode: str) -> int:
    return {
        "work": WORK_MINUTES * 60,
        "short_break": SHORT_BREAK_MINUTES * 60,
        "long_break": LONG_BREAK_MINUTES * 60,
    }[mode]


def _mode_label(mode: str) -> str:
    return {
        "work": f"🍅 作業タイム（{WORK_MINUTES}分）",
        "short_break": f"☕ 短い休憩（{SHORT_BREAK_MINUTES}分）",
        "long_break": f"🌴 長い休憩（{LONG_BREAK_MINUTES}分）",
    }[mode]


def get_remaining() -> int:
    ss = st.session_state
    if ss.running and ss.start_time is not None:
        elapsed = time.time() - ss.start_time + ss.elapsed
    else:
        elapsed = ss.elapsed
    total = _mode_duration(ss.mode)
    return max(0, int(total - elapsed))


def handle_timer_complete() -> None:
    ss = st.session_state
    ss.running = False
    ss.elapsed = 0
    ss.start_time = None

    if ss.mode == "work":
        ss.pomodoro_count += 1
        xp_gained, new_badges = record_pomodoro_completion(ss.stats)
        ss.notification = f"✅ ポモドーロ完了！ +{xp_gained} XP 獲得！"
        ss.new_badges = new_badges
        # 次のモードを決定
        if ss.pomodoro_count % POMODOROS_UNTIL_LONG_BREAK == 0:
            ss.mode = "long_break"
        else:
            ss.mode = "short_break"
    else:
        ss.notification = "休憩終了！次のポモドーロを始めましょう 💪"
        ss.mode = "work"


# ────────────────────────────────────────────────────────────
# メインアプリ
# ────────────────────────────────────────────────────────────

def main() -> None:
    st.set_page_config(
        page_title="🍅 ポモドーロタイマー",
        page_icon="🍅",
        layout="wide",
    )
    init_session()
    ss = st.session_state

    st.title("🍅 ポモドーロタイマー with ゲーミフィケーション")

    # 通知・新バッジの表示
    if ss.notification:
        st.success(ss.notification)
        ss.notification = None
    if ss.new_badges:
        for bid in ss.new_badges:
            st.balloons()
            st.info(f"🏅 新バッジ獲得！ **{BADGES[bid]['name']}** — {BADGES[bid]['desc']}")
        ss.new_badges = []

    # ──── レイアウト ────
    col_timer, col_right = st.columns([3, 2])

    with col_timer:
        # モード選択
        mode_options = {
            "work": f"🍅 作業（{WORK_MINUTES}分）",
            "short_break": f"☕ 短い休憩（{SHORT_BREAK_MINUTES}分）",
            "long_break": f"🌴 長い休憩（{LONG_BREAK_MINUTES}分）",
        }
        selected_mode = st.radio(
            "モード",
            options=list(mode_options.keys()),
            format_func=lambda x: mode_options[x],
            index=list(mode_options.keys()).index(ss.mode),
            horizontal=True,
            key="mode_radio",
        )
        if selected_mode != ss.mode and not ss.running:
            ss.mode = selected_mode
            ss.elapsed = 0
            ss.start_time = None

        # タイマー表示
        remaining = get_remaining()
        if remaining == 0 and ss.running:
            handle_timer_complete()
            remaining = get_remaining()
            st.rerun()

        minutes, seconds = divmod(remaining, 60)
        total = _mode_duration(ss.mode)
        elapsed_now = total - remaining
        progress_pct = elapsed_now / total

        mode_colors = {
            "work": "#e74c3c",
            "short_break": "#2ecc71",
            "long_break": "#3498db",
        }
        color = mode_colors[ss.mode]

        st.markdown(
            f"""
            <div style="text-align:center;padding:30px;background:linear-gradient(135deg,#1a1a2e,#16213e);
                        border-radius:20px;margin:16px 0;">
              <div style="color:rgba(255,255,255,0.7);font-size:1rem;margin-bottom:8px;">
                {_mode_label(ss.mode)}
              </div>
              <div style="color:white;font-size:5rem;font-weight:bold;
                          font-family:monospace;line-height:1;letter-spacing:4px;">
                {minutes:02d}:{seconds:02d}
              </div>
              <div style="margin:20px auto;max-width:300px;
                          background:rgba(255,255,255,0.15);border-radius:999px;height:12px;">
                <div style="background:{color};border-radius:999px;height:12px;
                             width:{int(progress_pct*100)}%;transition:width .5s ease;"></div>
              </div>
              <div style="color:rgba(255,255,255,0.6);font-size:0.85rem;">
                今セッション完了数: {ss.pomodoro_count} 🍅
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # コントロールボタン
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            if ss.running:
                if st.button("⏸ 一時停止", use_container_width=True):
                    if ss.start_time is not None:
                        ss.elapsed += time.time() - ss.start_time
                    ss.start_time = None
                    ss.running = False
            else:
                if st.button("▶ スタート", use_container_width=True, type="primary"):
                    ss.start_time = time.time()
                    ss.running = True

        with btn_col2:
            if st.button("⏹ リセット", use_container_width=True):
                ss.running = False
                ss.elapsed = 0
                ss.start_time = None

        with btn_col3:
            if st.button("✅ 完了（テスト）", use_container_width=True, help="動作確認用: 即座にポモドーロを完了扱いにします"):
                if ss.mode == "work":
                    ss.running = False
                    ss.elapsed = 0
                    ss.start_time = None
                    ss.pomodoro_count += 1
                    xp_gained, new_badges = record_pomodoro_completion(ss.stats)
                    ss.notification = f"✅ ポモドーロ完了！ +{xp_gained} XP 獲得！"
                    ss.new_badges = new_badges
                    if ss.pomodoro_count % POMODOROS_UNTIL_LONG_BREAK == 0:
                        ss.mode = "long_break"
                    else:
                        ss.mode = "short_break"
                    st.rerun()

        # タイマー実行中は自動リフレッシュ
        if ss.running:
            time.sleep(1)
            st.rerun()

    with col_right:
        render_level_card(ss.stats)
        render_streak_card(ss.stats)

        # 今日/今週の簡易サマリ
        today_str = date.today().isoformat()
        today_count = next(
            (e["count"] for e in ss.stats["history"] if e["date"] == today_str), 0
        )
        weekly = _weekly_count(ss.stats)
        st.markdown(
            f"""
            <div style="background:#f8f9fa;border-radius:16px;padding:16px;margin-bottom:16px;">
              <div style="display:flex;gap:16px;">
                <div style="flex:1;text-align:center;">
                  <div style="font-size:2rem;font-weight:bold;color:#e74c3c;">{today_count}</div>
                  <div style="font-size:0.8rem;color:#666;">今日</div>
                </div>
                <div style="flex:1;text-align:center;">
                  <div style="font-size:2rem;font-weight:bold;color:#3498db;">{weekly}</div>
                  <div style="font-size:0.8rem;color:#666;">今週</div>
                </div>
                <div style="flex:1;text-align:center;">
                  <div style="font-size:2rem;font-weight:bold;color:#2ecc71;">{ss.stats['total_pomodoros']}</div>
                  <div style="font-size:0.8rem;color:#666;">累計</div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 統計・バッジセクション
    st.divider()
    tab_stats, tab_badges = st.tabs(["📊 統計", "🏅 バッジ"])
    with tab_stats:
        render_stats_charts(ss.stats)
    with tab_badges:
        render_badges(ss.stats)


if __name__ == "__main__":
    main()
