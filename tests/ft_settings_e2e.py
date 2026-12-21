import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftlib import (
    BIN,
    CTRL_C,
    DOWN,
    ENTER,
    ESC,
    RIGHT,
    Checker,
    launch,
    plain,
    setup_home,
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monkeyterm.themes import theme_names

c = Checker()
check = c.check

NAMES = theme_names()
RIGHTS_TO_NORD = (NAMES.index("nord") - NAMES.index("dracula")) % len(NAMES)

# rows: 0 Test mode, 1 scope, 2 Language, 3 Difficulty, 4 Theme, 5 Blind,
# 6 Visibility, 7 Read ahead, 8 Weak spots, 9 Weak words, 10 Ghost, 11 Cap,
# 12 Punct, 13 Sentence, 14 Nospace, 15 Keyboard, 16 Cursor

GAP = {"key_gap": 0.15, "max_wait": 20}


def wizard(home, keys, cfg_extra=None, **kwargs):
    options = dict(GAP)
    options.update(kwargs)
    options.setdefault("probe_language", False)
    return launch(home, ["-S"], keys, cfg_extra=cfg_extra, **options)


def saved_cfg(home):
    with open(os.path.join(home, "config.json")) as f:
        return json.load(f)


# --- theme save (row 4): dracula -> nord -----------------------------------------
home = setup_home("wizard", [])
out = wizard(home, [DOWN] * 4 + [RIGHT] * RIGHTS_TO_NORD + [ESC], cfg_extra={"theme": "dracula", "no_cursor": True})
saved = saved_cfg(home)
check("theme-save", saved == {"no_cursor": True, "theme": "nord"}, str(saved))
check("theme-rc", out.code == 0, f"-S exited {out.code}")
check("theme-confirm", "Config saved" in plain(out.text), "confirmation missing")

state = dict(saved)

# --- esc without changes -----------------------------------------------------------
before = open(os.path.join(home, "config.json")).read()
out = wizard(home, [ESC])
check("esc-nochange", out.code == 0 and open(os.path.join(home, "config.json")).read() == before, "esc modified config")

# --- ctrl-c aborts -----------------------------------------------------------------
out = wizard(home, [CTRL_C])
check("abort-rc", out.code != 0, "abort should exit non-zero")
check("abort-nochange", open(os.path.join(home, "config.json")).read() == before, "abort modified the config")

# --- menu marker visible in the live view -------------------------------------------
out = wizard(home, [DOWN], mid_at=0)
check("wizard-arrow", "❯" in plain(out.mid or ""), "arrow menu marker missing in live view")

# --- keyboard row 15: qwerty -> azerty ----------------------------------------------
wizard(home, [DOWN] * 15 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("keyboard-save", state.get("keyboard_layout") == "azerty", str(state))

# --- difficulty row 3: normal -> expert ----------------------------------------------
wizard(home, [DOWN] * 3 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("difficulty-save", state.get("expert") is True and state.get("master") is False, str(state))
check("difficulty-keeps", state.get("theme") == "nord" and state.get("no_cursor") is True, "existing keys lost")

# --- blind row 5 ----------------------------------------------------------------------
wizard(home, [DOWN] * 5 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("blind-save", state.get("blind_mode") is True, str(state))

# --- weak spots row 8 / weak words row 9 ----------------------------------------------
wizard(home, [DOWN] * 8 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("weakspots-save", state.get("weak_spots") is True, str(state))

wizard(home, [DOWN] * 9 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("weakwords-save", state.get("weak_words") is True, str(state))

# --- ghost row 10 -----------------------------------------------------------------------
wizard(home, [DOWN] * 10 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("ghost-save", state.get("ghost") is True, str(state))

# --- cursor row 16: default -> block -----------------------------------------------------
wizard(home, [DOWN] * 16 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("cursor-save", state.get("cursor_style") == "block", str(state))

# --- nospace row 14 -----------------------------------------------------------------------
wizard(home, [DOWN] * 14 + [RIGHT, ESC], cfg_extra=state)
state = saved_cfg(home)
check("nospace-save", state.get("nospace") is True, str(state))

# --- test mode row 0: words -> quote, scope row 1: medium -> long -------------------------
home_q = setup_home("wizard_quote", [])
wizard(home_q, [RIGHT, DOWN, RIGHT, ESC], cfg_extra={"theme": "nord"})
saved_q = saved_cfg(home_q)
check("quote-mode-save", saved_q.get("quote_length") == "long", str(saved_q))

# --- zen mode row 0: words -> quote -> zen, scope shows unlimited --------------------------
home_z = setup_home("wizard_zen", [])
out = wizard(home_z, [RIGHT, RIGHT, ESC], mid_at=2, cfg_extra={"theme": "nord"})
saved_z = saved_cfg(home_z)
check("zen-save", saved_z.get("zen") is True, str(saved_z))
check("zen-scope-unlimited", "unlimited" in plain(out.mid or ""), "scope unlimited missing")

# --- language editor row 2: cancel keeps config --------------------------------------------
home_e = setup_home("wizard_edit", [])
wizard(home_e, [DOWN, DOWN, ENTER, ESC, ESC], cfg_extra={"theme": "nord"})
check("cancel-edit", saved_cfg(home_e) == {"theme": "nord"}, "cancel modified the config")

# --- custom duration (scope row 1 editor): 30 -> 45 ----------------------------------------
wizard(home_e, [DOWN, ENTER, b"4", b"5", ENTER, ESC], cfg_extra={"theme": "nord", "time": 30})
check("custom-duration", saved_cfg(home_e).get("time") == 45, str(saved_cfg(home_e)))

# --- empty enter keeps the value -------------------------------------------------------------
wizard(home_e, [DOWN, ENTER, ENTER, ESC], cfg_extra={"theme": "nord", "time": 30})
check("empty-enter-keeps", saved_cfg(home_e) == {"theme": "nord", "time": 30}, str(saved_cfg(home_e)))

# --- non-tty guard ---------------------------------------------------------------------------
probe = subprocess.run([BIN, "-S", "-c", "/tmp/monkeyterm_non_tty.json"], input=b"", capture_output=True)
check("non-tty-guard", probe.returncode != 0, "non-tty guard did not trigger")


c.report("e2e settings wizard (17 rows, new order): OK")
