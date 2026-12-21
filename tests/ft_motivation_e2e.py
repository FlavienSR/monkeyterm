import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker, launch, setup_home, plain, read_csv_rows, read_json

c = Checker()
check = c.check
WORDS = ["alpha"] * 30

# --- pb run: fireworks, xp line, replay recorded ---------------------------------------
home = setup_home("mot", WORDS)
out = launch(home, ["-w", "25"], b"alpha " * 25, key_gap=0.04, max_wait=14, frames=6)
text = plain(out.text)
check("pb-banner", "new personal best" in text, "pb banner missing")
check("summary-xp", "xp:" in text, "xp line missing from summary")
sparks = max(
    sum(frame.count(char) for char in "✦*+")
    for frame in out.frames
)
check("fireworks-bold", sparks >= 25, f"peak sparks {sparks} — show got timid")

replays = read_json(home, "replays.json")
check("replay-saved", bool(replays), "replay not saved on pb")
check(
    "replay-timeline",
    bool(replays) and all(len(v) >= 2 for v in replays.values()),
    "replay timeline too short",
)

# --- ghost races the recorded replay -----------------------------------------------------
out = launch(
    home,
    ["-w", "25", "--ghost"],
    b"alpha " * 25,
    key_gap=0.04,
    max_wait=14,
    mid_at=40,
)
mid = plain(out.mid or "")
check("ghost-live", "▏" in (out.mid or "") or "4m" in out.raw.decode(errors="replace"), "ghost bar/underline not rendered")
check("ghost-clean", "Traceback" not in text and "Traceback" not in mid, "crash while racing the ghost")


# --- weak words: record then bias ----------------------------------------------------------
home_ww = setup_home("weakwords", WORDS)
launch(home_ww, ["-w", "25"], b"alpha " * 25, key_gap=0.04, max_wait=10)
check("weakwords-recorded", read_json(home_ww, "weakwords.json") is not None, "weakwords store missing")
out = launch(home_ww, ["-w", "10", "-ww"], b"alpha " * 10, key_gap=0.05, max_wait=10)
rows = read_csv_rows(home_ww)
check("weakwords-run", "Traceback" not in plain(out.text), "crash with --weak-words")
check("weakwords-flag", rows and rows[-1].get("weak_words") == "True", str(rows and rows[-1].get("weak_words")))


# --- stats pages piped -----------------------------------------------------------------------
home_s = setup_home("stats", WORDS)
launch(home_s, ["-w", "10"], b"alpha " * 10, key_gap=0.05, max_wait=10)

import csv
from datetime import date, timedelta

csv_path = os.path.join(home_s, ".cache", "monkeyterm", "datafile.csv")
with open(csv_path) as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    sample = next(reader)
with open(csv_path, "a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    for offset in (5, 10, 15, 20):
        sample["start_dtime"] = (date.today() - timedelta(days=offset)).isoformat() + "T10:00:00"
        sample["wpm"] = str(80 + offset)
        writer.writerow(sample)

with open(os.path.join(home_s, ".cache", "monkeyterm", "progress.json"), "w") as f:
    f.write('{"xp": 1200, "pbs": 3, "achievements": {}, "daily": {}, "xp_daily": {}}')

RIGHT = b"\x1b[C"

out = launch(home_s, ["-s"], [b"\x1b"], mid_at=0, max_wait=10)
text = plain(out.text)
check("stats-overview", "tests:" in text and "streak" in text, "overview page missing")

out = launch(home_s, ["-s"], [b"\x1b[C", b"\x1b"], mid_at=1, max_wait=10)
mid = plain(out.mid or "")
check("stats-progression", "level:" in mid and "xp today" in mid, "goal bar / level missing on progression page")

out = launch(home_s, ["-s"], [b"\x1b[C", b"\x1b[C", b"\x1b"], mid_at=2, max_wait=10)
mid = plain(out.mid or "")
check("stats-curve", "curve (last 30 days):" in mid, "curve page not shown after →→")
check("stats-browser-marker", "❯" in (out.mid or ""), "browser page marker missing")

out = launch(home_s, ["-s"], [b"\x1b[C", b"\x1b[C", b"\x1b[C", b"\x1b"], mid_at=3, max_wait=10)
mid = plain(out.mid or "")
check(
    "stats-keyboard",
    "weakest keys" in mid and "slow / error-prone" in mid,
    "keyboard page missing after →→→",
)


# --- daily challenge ---------------------------------------------------------------------------
home_d = setup_home("daily", WORDS)
out = launch(home_d, ["-d"], b"alpha " * 25, key_gap=0.04, max_wait=14)
rows = read_csv_rows(home_d)
check("daily-row", rows and rows[-1]["mode"] == "daily", str(rows and rows[-1]["mode"]))


# --- achievements browser -----------------------------------------------------------------------
home_a = setup_home("ach", WORDS)
with open(os.path.join(home_a, ".cache", "monkeyterm", "progress.json"), "w") as f:
    f.write('{"xp": 5000, "pbs": 2, "achievements": {"tests_1": "2026-12-20T10:00:00"}, "daily": {}, "xp_daily": {}}')
out = launch(home_a, ["-A"], [b"\x1b[C", b"\x1b[D", b"\x1b"], mid_at=0, max_wait=10)
mid = plain(out.mid or "")
check("achievements-title", "Monkeyterm achievements" in mid, "browser title missing")
check("achievements-locked", "locked" in mid.lower() or "unlocked" in mid.lower(), "no achievement states shown")


c.report("e2e motivation (fireworks/xp/replay/ghost/weakwords/stats pages/daily/achievements): OK")
