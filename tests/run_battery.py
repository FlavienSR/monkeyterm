#!/usr/bin/env python3
"""Run the whole monkeyterm battery: unit tests first, then pty e2e."""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

UNIT = ["ft_motivation_unit.py", "ft_stats_unit.py"]
E2E = [
    "ft_regress_e2e.py",
    "ft_batch1_e2e.py",
    "ft_batch2_e2e.py",
    "ft_settings_e2e.py",
    "ft_motivation_e2e.py",
]


def main():
    failures = []

    for name in UNIT + E2E:
        print(f"=== {name}", flush=True)
        started = time.time()
        result = subprocess.run(
            [sys.executable, "-u", os.path.join(HERE, name)],
            env=dict(os.environ, PYTHONUNBUFFERED="1"),
        )
        status = "OK" if result.returncode == 0 else f"FAIL rc={result.returncode}"
        print(f"--- {name}: {status} ({time.time() - started:.0f}s)", flush=True)
        if result.returncode != 0:
            failures.append(name)

    if failures:
        print(f"FAILED: {', '.join(failures)}", flush=True)
        return 1
    print("battery: all green", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
