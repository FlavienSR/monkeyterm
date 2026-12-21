import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import Checker
from monkeyterm.cli import RuntimeConfig
from monkeyterm.stats import Stats

c = Checker()
check = c.check


class FakeBuffer:
    def __init__(self):
        self.wpm_chars = 0
        self.raw_chars = 0
        self.current_word = 0
        self.correct_words = 0
        self.incorrect_words = 0
        self.reference_words = ["alpha"]
        self.user_words = []


# --- sub-second sessions keep their real speed (no one-second floor) --------------
buf = FakeBuffer()
stats = Stats(RuntimeConfig(mode=RuntimeConfig.WORDS, words=1))
stats.set_buffer(buf)
stats.signal_running()
buf.wpm_chars = buf.raw_chars = 5
buf.current_word = 1
for _ in range(5):
    stats.signal_valid()
stats.signal_stop(finished=True)

check("floor", stats.total_seconds == 0.001, f"total_seconds={stats.total_seconds}")
check("wpm-real", stats.wpm > 30, f"wpm={stats.wpm}")
check("chars", stats.correct_chars == 5 and stats.incorrect_chars == 0, "char counting")


# --- csv record carries every documented column -------------------------------------
record = stats.produce_record(for_csv=True)
expected = (
    "total_seconds",
    "wpm",
    "raw_wpm",
    "accuracy",
    "consistency",
    "peak_wpm",
    "peak_raw_wpm",
    "mode",
    "language",
    "words",
    "time",
    "random_capitalization",
    "random_punctuation",
    "sentence_mode",
    "expert",
    "master",
    "nospace",
    "weak_words",
    "zen",
    "quote_length",
)
missing = [name for name in expected if name not in record]
check("csv-columns", not missing, f"missing: {missing}")
check("csv-mode", record["mode"] == "words" and record["words"] == 1, str(record["mode"]))


c.report("unit stats (sub-second floor, csv record columns): OK")
