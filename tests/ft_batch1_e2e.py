import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker, launch, setup_home, read_csv_rows, read_json

c = Checker()
check = c.check
WORDS = ["alpha"] * 30

PRESET_HIGHSCORE = {
    "words 10 probe": {"wpm": 1.0, "acc": 100.0, "raw_wpm": 1.0, "date": "2026-01-01T00:00:00"}
}

# --- personal best: banner, highscore file, csv category ---------------------------
home = setup_home("pb", WORDS)
os.makedirs(os.path.join(home, ".cache", "monkeyterm"), exist_ok=True)
import json

with open(os.path.join(home, ".cache", "monkeyterm", "highscores.json"), "w") as f:
    json.dump(PRESET_HIGHSCORE, f)

out = launch(home, ["-w", "10"], b"alpha " * 10, key_gap=0.05, max_wait=10)
text = out.text
check("pb-banner", "new highscore!" in text, "pb banner missing")
highscores = read_json(home, "highscores.json")
check(
    "pb-saved",
    highscores and highscores.get("words 10 probe", {}).get("wpm", 0) > 1.0,
    str(highscores),
)
rows = read_csv_rows(home)
check("pb-csv", rows and rows[-1]["mode"] == "words" and rows[-1]["words"] == "10", str(rows and rows[-1]))
check("pb-language", rows and rows[-1]["language"] == "probe", "language missing in row")


# --- no pb: no banner ----------------------------------------------------------------
home2 = setup_home("nopb", WORDS)
with open(os.path.join(home2, ".cache", "monkeyterm", "highscores.json"), "w") as f:
    json.dump({"words 10 probe": {"wpm": 999.0, "acc": 100.0, "raw_wpm": 999.0, "date": "2026-01-01T00:00:00"}}, f)
out = launch(home2, ["-w", "10"], b"alpha " * 10, key_gap=0.05, max_wait=10)
check("no-pb-banner", "new highscore!" not in out.text, "banner shown without a pb")


# --- blind mode runs and records ------------------------------------------------------
home3 = setup_home("blind", WORDS)
out = launch(home3, ["-w", "10", "--blind"], b"alpha " * 10, key_gap=0.05, max_wait=10)
rows = read_csv_rows(home3)
check("blind-row", len(rows) == 1, f"rows: {len(rows)}")
check("blind-clean", "Traceback" not in out.text, "crash in blind mode")


# --- session chaining with Tab ----------------------------------------------------------
home4 = setup_home("session", WORDS)
out = launch(home4, ["-w", "5"], b"alpha " * 5 + b"\t" + b"alpha " * 5, key_gap=0.04, max_wait=12)
check("session-two", "session: 2 tests" in out.text, out.text[-300:])


c.report("e2e batch1 (pb banner/save, csv category, blind, session chaining): OK")
