import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import DOWN, ESC, RIGHT, Checker, launch, setup_home, plain, read_csv_rows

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


# --- fresh machine: default config path, no -c, nothing pre-created ---------------
home_f = setup_home("fresh_run", WORDS)
shutil.copy(
    os.path.join(home_f, ".cache", "monkeyterm", "probe"),
    os.path.join(home_f, ".cache", "monkeyterm", "english"),
)
out = launch(home_f, ["-w", "5"], b"alpha " * 5, key_gap=0.05, max_wait=15, use_cfg=False)
fresh_tail = [l for l in plain(out.text).splitlines() if l.strip()]
check(
    "fresh-run",
    "Traceback" not in out.text and "wpm:" in out.text,
    f"code {out.code} tail {fresh_tail[-3:]}",
)
check(
    "fresh-files",
    os.path.exists(os.path.join(home_f, ".cache", "monkeyterm", "highscores.json")),
    "highscores not created at the default path",
)

out = launch(home_f, ["-S"], [DOWN] * 5 + [RIGHT, ESC], key_gap=0.15, max_wait=20, use_cfg=False)
check("fresh-wizard", "Config saved" in plain(out.text), "first wizard save crashed")
check(
    "fresh-config-path",
    os.path.exists(os.path.join(home_f, ".config", "monkeyterm", "config.json")),
    "config not created at the default path",
)
saved_fresh = json.load(open(os.path.join(home_f, ".config", "monkeyterm", "config.json")))
check("fresh-wizard-value", saved_fresh.get("blind_mode") is True, str(saved_fresh))


# --- leaderboard ------------------------------------------------------------------
home_h = setup_home("board", WORDS)
out = launch(home_h, ["-H"], [b"\x1b"], max_wait=10)
text = plain(out.text)
check("board-empty", "no official highscores yet" in text, text[:200])

launch(home_h, ["-w", "10"], b"alpha " * 10, key_gap=0.05, max_wait=10)
out = launch(home_h, ["-H"], [b"\x1b"], max_wait=10)
check("board-entry", "words 10 probe" in plain(out.text), "category missing from leaderboard")


c.report("e2e regressions (read-ahead config+CLI, words-1 realtime wpm, leaderboard): OK")
