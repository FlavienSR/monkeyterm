# Changelog

## 1.1.0 — 2026-12-21

- **keyboard heatmap**: rank-based green-to-red gradient with a fast→slow legend and bold letters — the old scale painted every bucket in shades of green, making slow keys indistinguishable
- **fixed**: nested f-string quotes raised a SyntaxError on Python 3.8–3.11 despite `python_requires >= 3.8`
- **packaging**: `setup.py` and `requirements.txt` replaced by a single `pyproject.toml`
- **CI**: unit tests on Python 3.8 and 3.13, each e2e file as its own parallel job; in-repo pty battery (`tests/`, ~11 min) and a versioned pre-commit gate
- **docs**: installation section, tailored issue forms, non-affiliation disclaimer towards Monkeytype, new demo capture

## 1.0.0 — 2026-12-18

- renamed the project fasttyper → **monkeyterm** (package, `monkeyterm` command, `~/.config/monkeyterm`, `~/.cache/monkeyterm`)
- legacy fasttyper config and data migrate automatically on first run (highscores, xp, achievements, streaks, weak spots/words, replays, daily challenge)
- monkeytype-compatible scoring, per-category highscores, timed/words/quote/zen/daily modes, weak spots & weak words, ghost replay, fireworks, achievements, stats pages

## 1.1.1 — 2026-12-21

- first publication on PyPI (trusted publishing on tag push)

## 1.1.2 — 2026-12-21

- **fixed**: `monkeyterm -S` crashed with FileNotFoundError on a fresh machine — the setup wizard wrote the config without creating `~/.config/monkeyterm/` first
- regression battery: first-run scenarios now exercise the default config path (no `-c`, nothing pre-created)
