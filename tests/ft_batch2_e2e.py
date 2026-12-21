import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker, launch, setup_home, plain, read_csv_rows

c = Checker()
check = c.check
WORDS = ["alpha"] * 30


def write_quotes(home, quotes):
    cache = os.path.join(home, ".cache", "monkeyterm")
    with open(os.path.join(cache, "quotes_probe"), "w") as f:
        json.dump({"quotes": quotes}, f)


# --- zen ignores the configured time limit ---------------------------------------
home_t = setup_home("zen_time", WORDS)
keys = b"alpha " * 6 + b"\x1b"
out = launch(home_t, ["-z"], keys, cfg_extra={"time": 2}, key_gap=0.4, max_wait=30, mid_at=36)
rows = read_csv_rows(home_t)
check("zen-time-row", len(rows) == 1, f"rows: {len(rows)}")
if rows:
    check(
        "zen-time-not-limited",
        float(rows[-1]["total_seconds"]) > 2.5,
        f"zen stopped at {rows[-1]['total_seconds']}s — config time leaked",
    )
    check("zen-flag", rows[-1].get("zen") == "True", rows[-1].get("zen"))


# --- zen ignores visible_words ----------------------------------------------------
home_v = setup_home("zen_vis", WORDS)
out = launch(
    home_v,
    ["-z"],
    b"alpha " * 10 + b"\x1b",
    cfg_extra={"visible_words": "1"},
    key_gap=0.12,
    max_wait=20,
)
rows = read_csv_rows(home_v)
check("zen-vis-row", len(rows) == 1, f"rows: {len(rows)}")
if rows:
    check(
        "zen-vis-full-flow",
        rows[-1]["correct_words"] == "10",
        f"typed flow truncated by visible_words: {rows[-1]['correct_words']}/10",
    )


# --- quotes mode with a local cache -------------------------------------------------
home_q = setup_home("quotes", WORDS)
write_quotes(
    home_q,
    [{"text": "one two three four five", "length": 5, "id": 1}],
)
out = launch(home_q, ["-q", "short"], b"one two three four five ", key_gap=0.1, max_wait=15)
rows = read_csv_rows(home_q)
check(
    "quote-row",
    len(rows) == 1,
    f"rows: {len(rows)} code: {out.code} tail: {plain(out.raw.decode(errors='replace')).strip().splitlines()[-3:]}",
)
if rows:
    check("quote-mode", rows[-1]["mode"] == "quote", rows[-1]["mode"])


c.report("e2e batch2 (zen no time limit, zen ignores visible_words, quotes cache): OK")
