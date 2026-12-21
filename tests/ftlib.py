"""Shared pty harness for monkeyterm tests.

BIN resolution order: $MONKEYTERM_BIN, `monkeyterm` on PATH, the local
pipx venv. Fake homes isolate every run: $HOME points at a temp dir with
a seeded word cache (language "probe"), so no network is needed.
"""

import csv
import json
import os
import re
import shutil
import signal
import struct
import fcntl
import termios
import time
import select
import subprocess
import pty

TMP = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TMP)

BIN = (
    os.environ.get("MONKEYTERM_BIN")
    or shutil.which("monkeyterm")
    or "/Users/flavien/.local/pipx/venvs/monkeyterm/bin/monkeyterm"
)

COLS = 100
ROWS = 30

UP, DOWN, LEFT, RIGHT, ENTER, ESC, CTRL_C = (
    b"\x1b[A",
    b"\x1b[B",
    b"\x1b[D",
    b"\x1b[C",
    b"\r",
    b"\x1b",
    b"\x03",
)


class Checker:
    def __init__(self):
        self.failures = []

    def check(self, name, condition, message=""):
        if condition:
            print(f"  ok   {name}")
        else:
            print(f"  FAIL {name}: {message}")
            self.failures.append(name)
        return condition

    def report(self, summary):
        if self.failures:
            print(f"FAILURES: {', '.join(self.failures)}")
            raise SystemExit(1)
        print(summary)


def plain(text):
    return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)


def emulate(raw):
    """Render raw pty bytes through a fresh pyte screen; returns lines."""
    import pyte

    screen = pyte.Screen(COLS, ROWS)
    stream = pyte.ByteStream(screen)
    stream.feed(raw)
    return [line.rstrip() for line in screen.display]


def setup_home(name, words=None):
    home = os.path.join(TMP, f"fake_home_{name}")
    shutil.rmtree(home, ignore_errors=True)
    cache = os.path.join(home, ".cache", "monkeyterm")
    os.makedirs(cache, exist_ok=True)
    if words:
        with open(os.path.join(cache, "probe"), "w") as f:
            f.write("\n".join(words))
    return home


def write_cfg(home, cfg_extra=None, probe=True):
    cfg = {"language": "probe"} if probe else {}
    if cfg_extra:
        cfg.update(cfg_extra)
    path = os.path.join(home, "config.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    return path


def read_csv_rows(home):
    path = os.path.join(home, ".cache", "monkeyterm", "datafile.csv")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def read_json(home, *parts):
    path = os.path.join(home, ".cache", "monkeyterm", *parts)
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


class Session:
    def __init__(self, raw, mid, code, frames=None):
        self.raw = raw
        self.mid = mid
        self.frames = frames if frames is not None else ([mid] if mid else [])
        self.code = code
        self._text = None

    @property
    def text(self):
        if self._text is None:
            self._text = "\n".join(emulate(self.raw))
        return self._text

    def __str__(self):
        return self.text


def launch(    home,
    args,
    keys,
    cfg_extra=None,
    settle=1.2,
    key_gap=0.05,
    max_wait=15,
    mid_settle=0.4,
    mid_at=None,
    frames=1,
    probe_language=True,
    exit_key=b"\x03",
    use_cfg=True,
):
    """Run monkeyterm in a pty, feed keystrokes, return a Session.

    Snapshots: `mid_at` takes one after that many keystrokes (typing
    view); once all keys are sent and the app is still alive, `frames`
    snapshots spaced 0.15s apart are taken (summary / fireworks) and
    then `exit_key` is sent so the app exits cleanly instead of being
    killed by a deadline signal mid-export. With `use_cfg=False` the
    default config path is exercised (no -c flag, nothing pre-created).
    """
    if use_cfg:
        if cfg_extra is None and not probe_language:
            cfg_path = os.path.join(home, "config.json")
            if not os.path.exists(cfg_path):
                with open(cfg_path, "w") as f:
                    f.write("{}")
        else:
            cfg_path = write_cfg(home, cfg_extra, probe=probe_language)
    else:
        cfg_path = None

    if isinstance(keys, (bytes, bytearray)):
        keys = [keys[i : i + 1] for i in range(len(keys))]
    else:
        keys = list(keys)

    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    fcntl.fcntl(master, fcntl.F_SETFL, os.O_NONBLOCK)
    command = [BIN] + args + ([] if cfg_path is None else ["-c", cfg_path])
    p = subprocess.Popen(
        command,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        env=dict(os.environ, TERM="xterm-256color", HOME=home, PATH=os.environ["PATH"]),
        close_fds=True,
        cwd=TMP,
    )
    os.close(slave)

    raw = b""
    sent = 0
    frames_out = []
    next_key = time.time() + 0.5
    deadline = time.time() + max_wait
    last_exit = None

    def snapshot(delay):
        time.sleep(delay)
        try:
            chunk = os.read(master, 65536)
            nonlocal raw
            raw += chunk
        except (OSError, BlockingIOError):
            pass
        return "\n".join(emulate(raw))

    try:
        while time.time() < deadline:
            r, _, _ = select.select([master], [], [], 0.05)
            if r:
                try:
                    raw += os.read(master, 65536)
                except OSError:
                    break

            while sent < len(keys) and time.time() > next_key:
                if mid_at is not None and sent == mid_at and not frames_out:
                    frames_out.append(snapshot(mid_settle))
                try:
                    os.write(master, keys[sent])
                except OSError:
                    sent = len(keys)
                    break
                sent += 1
                next_key = time.time() + key_gap

            if (
                sent == len(keys)
                and not frames_out
                and p.poll() is None
                and keys
                and time.time() > next_key
            ):
                for index in range(frames):
                    frames_out.append(snapshot(mid_settle if index == 0 else 0.15))
                if exit_key and p.poll() is None:
                    try:
                        os.write(master, exit_key)
                        last_exit = time.time()
                    except OSError:
                        pass

            if (
                frames_out
                and exit_key
                and p.poll() is None
                and last_exit is not None
                and time.time() - last_exit > 0.5
            ):
                try:
                    os.write(master, exit_key)
                    last_exit = time.time()
                except OSError:
                    pass

            if p.poll() is not None and not r:
                break
    finally:
        if p.poll() is None:
            try:
                os.kill(p.pid, signal.SIGINT)
            except OSError:
                pass
        idle = 0
        while idle < 5:
            r, _, _ = select.select([master], [], [], 0.1)
            if r:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                raw += chunk
                idle = 0
            else:
                idle += 1
        os.close(master)
        p.wait(timeout=10)

    return Session(raw, frames_out[0] if frames_out else None, p.returncode, frames_out)
