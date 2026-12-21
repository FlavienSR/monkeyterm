import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker, launch, setup_home, plain, read_csv_rows

c = Checker()
check = c.check
WORDS = ["alpha"] * 30


def visible_words(session):
    return sum(line.count("alpha") for line in session.mid.splitlines())


# --- read ahead: config file vs CLI flag must both mask upcoming words ----------
home_base = setup_home("ra_base", WORDS)
base = launch(home_base, ["-w", "25"], b"alpha " * 6 + b"\x1b", key_gap=0.08, max_wait=20, mid_at=10)
check("ra-baseline-visible", visible_words(base) >= 20, "baseline should show upcoming words")

home_cfg = setup_home("ra_cfg", WORDS)
masked_cfg = launch(
    home_cfg,
    ["-w", "25"],
    b"alpha " * 6 + b"\x1b",
    cfg_extra={"read_ahead": "hard"},
    key_gap=0.08,
    max_wait=20,
    mid_at=10,
)
check("ra-config", visible_words(masked_cfg) < visible_words(base), "config read_ahead did not mask")

home_cli = setup_home("ra_cli", WORDS)
masked_cli = launch(home_cli, ["-w", "25", "-ra", "hard"], b"alpha " * 6 + b"\x1b", key_gap=0.08, max_wait=20, mid_at=10)
check("ra-cli", visible_words(masked_cli) < visible_words(base), "CLI -ra did not mask")


# --- words 1: real-time wpm, no one-second floor ---------------------------------
home_w1 = setup_home("w1", WORDS)
launch(home_w1, ["-w", "1"], b"alpha ", key_gap=0.03, max_wait=8)
rows = read_csv_rows(home_w1)
check("w1-row", len(rows) == 1, f"expected 1 row, got {len(rows)}")
if rows:
    row = rows[-1]
    check("w1-fast", float(row["total_seconds"]) < 1.0, f"took {row['total_seconds']}s")
    check("w1-wpm-real", float(row["wpm"]) > 30, f"wpm {row['wpm']} looks floored")


# --- leaderboard ------------------------------------------------------------------
home_h = setup_home("board", WORDS)
out = launch(home_h, ["-H"], [b"\x1b"], max_wait=10)
text = plain(out.text)
check("board-empty", "no official highscores yet" in text, text[:200])

launch(home_h, ["-w", "10"], b"alpha " * 10, key_gap=0.05, max_wait=10)
out = launch(home_h, ["-H"], [b"\x1b"], max_wait=10)
check("board-entry", "words 10 probe" in plain(out.text), "category missing from leaderboard")


c.report("e2e regressions (read-ahead config+CLI, words-1 realtime wpm, leaderboard): OK")
