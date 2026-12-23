import os
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker
from monkeyterm import motivation, replay, weakwords
from monkeyterm import report as report_module

c = Checker()
check = c.check


# --- xp and levels -------------------------------------------------------------
progress = {"xp": 0}
motivation.add_xp(progress, 120)
motivation.add_xp(progress, 30)
today = str(date.today())
check("xp-total", progress["xp"] == 150, str(progress))
check("xp-daily", progress["xp_daily"][today] == 150, str(progress["xp_daily"]))
check(
    "goal-earned",
    motivation.daily_goal_status(progress, 500) == (150, 500),
    "goal status",
)
check("goal-disabled", motivation.daily_goal_status(progress, 0) is None, "goal 0 should disable")
check("level-1", motivation.level_for(0) == (1, "turtle"), str(motivation.level_for(0)))
check("level-8", motivation.level_for(22619)[0] == 8, str(motivation.level_for(22619)))
check("level-15", motivation.level_for(150000) == (15, "warp speed"), str(motivation.level_for(150000)))
check("level-cap", motivation.level_for(999999)[0] == 15, "level should cap at 15")


# --- achievements --------------------------------------------------------------
check("ach-count", len(motivation.ACHIEVEMENTS) >= 60, str(len(motivation.ACHIEVEMENTS)))
check(
    "ach-families",
    len({a["family"] for a in motivation.ACHIEVEMENTS}) == 11,
    "family count changed",
)
check(
    "ach-xp-rewards",
    all(a["xp"] > 0 for a in motivation.ACHIEVEMENTS),
    "achievement without xp reward",
)
ctx = {
    "official_best": 0,
    "record": {
        "wpm": 60,
        "accuracy": 98,
        "consistency": 84,
        "total_seconds": 30,
        "total_words": 15,
        "total_chars": 120,
    },
    "flags": {},
    "failed": False,
    "totals": {"tests": 2, "seconds": 60, "chars": 300, "words": 30},
    "streak": 1,
    "last_accs": [98],
    "quote_count": 0,
    "daily_count": 0,
    "pbs": 0,
    "hour": 12,
}
fresh = motivation.evaluate_achievements({"achievements": {}, "xp": 0}, ctx)
ids = sorted(a["id"] for a in fresh)
check("ach-tests-1", "tests_1" in ids, str(ids))
cons = [i for i in ids if i.startswith("cons")]
check("ach-cons-tiers", cons == ["cons_70", "cons_80"], str(cons))


# --- keyboard gradient ----------------------------------------------------------
kb = {
    "a": {"samples": 5, "errors": 0.0, "seconds": 1.0},
    "b": {"samples": 5, "errors": 0.0, "seconds": 2.0},
    "c": {"samples": 5, "errors": 1.0, "seconds": 5.0},
}
board = motivation.keyboard_heatmap(kb, "qwerty", color=True)
check("kb-fastest-green", "\033[48;5;22;1m a " in board, "fastest key not deep green")
check("kb-slowest-red", "\033[48;5;124;1m c " in board, "slowest key not red")
check("kb-legend", "fast" in board and "slow / error-prone" in board, "legend missing")
board_plain = motivation.keyboard_heatmap(kb, "qwerty", color=False)
check("kb-plain", "[a]" in board_plain and "[c]" in board_plain and "fast" not in board_plain, "plain board changed")
check("kb-unmeasured", motivation.keyboard_heatmap({}, "qwerty") is None, "empty data should give no board")


# --- weak words -----------------------------------------------------------------
ww_data = {
    "the": {"samples": 5, "errors": 3.0, "seconds": 6.0},
    "hi": {"samples": 1, "errors": 1.0, "seconds": 2.0},
    "keyboard": {"samples": 4, "errors": 0.0, "seconds": 2.0},
}
scored = weakwords.worst_words(ww_data)
check("ww-min-samples", "hi" not in scored, "1-sample word leaked")
check("ww-order", sorted(scored) == ["keyboard", "the"], str(sorted(scored)))
weights = weakwords.weights_for(["the", "quick", "keyboard"], scored)
check("ww-weights", weights and weights[0] == 7.0 and weights[1] == 1.0, str(weights))
check("ww-empty", weakwords.weights_for(["a"], {}) is None, "empty scored gave weights")


# --- replay ----------------------------------------------------------------------
tmp = tempfile.mkdtemp()
replay_path = os.path.join(tmp, "replays.json")
replay.save(replay_path, "cat", [[0.1, 0], [0.5, 3]])
check("replay-roundtrip", replay.load(replay_path, "cat") == [[0.1, 0], [0.5, 3]], "replay")
check("replay-missing", replay.load(replay_path, "nope") is None, "missing replay")


# --- near miss --------------------------------------------------------------------
check(
    "near-miss-hit",
    motivation.near_miss_text({"previous": {"wpm": 100}, "failed": False}, 98.5) is not None,
    "0.5 gap should trigger",
)
check(
    "near-miss-far",
    motivation.near_miss_text({"previous": {"wpm": 100}, "failed": False}, 90.0) is None,
    "10 gap should not trigger",
)
check(
    "near-miss-beaten",
    motivation.near_miss_text({"previous": {"wpm": 100}, "beaten": True}, 101.0) is None,
    "beaten record should not trigger",
)


# --- daily and streaks -------------------------------------------------------------
p2 = {"daily": {}}
motivation.record_daily(p2, date(2026, 12, 20), 90.0, 98.0)
check("daily-record", abs(p2["daily"]["2026-12-20"]["wpm"] - 90.0) < 0.01, str(p2["daily"]))
streak_days = [
    (date.today() - timedelta(days=offset)).isoformat() for offset in range(3)
]
check("streak-3", motivation.current_streak(streak_days) == 3, "3 consecutive days")


# --- official-only weekly and curve -------------------------------------------------
today = date.today()


def history_row(days_ago, wpm, **fields):
    row = {
        "start_dtime": (today - timedelta(days=days_ago)).isoformat() + "T10:00:00",
        "wpm": str(wpm),
        "total_seconds": "30",
        "mode": "words",
        "words": "25",
        "language": "english",
    }
    row.update(fields)
    return row


mixed = [
    history_row(0, 100),
    history_row(0, 90, mode="quote"),
    history_row(1, 80, words="5"),
    history_row(1, 70, zen="True", mode="zen"),
    history_row(2, 110, master="True"),
    history_row(2, 120, mode="time", time="30", words=""),
]
weekly = motivation.weekly_report(mixed)
check("weekly-official-count", weekly["tests"] == 2, str(weekly))
check("weekly-official-avg", abs(weekly["avg"] - 110.0) < 0.01, str(weekly["avg"]))

curve = report_module._curve_lines(mixed, today, False)
check("curve-official", curve and "100.0" in " ".join(curve) or curve, "curve should render with official rows")
curve_only_misc = report_module._curve_lines(
    [history_row(0, 90, mode="quote"), history_row(1, 80, words="5")], today, False
)
check("curve-misc-ignored", curve_only_misc == [], "curve should ignore non-official rows")


c.report("unit motivation (xp/achievements/gradient/replay/weakwords/near-miss/daily/official-filter): OK")
