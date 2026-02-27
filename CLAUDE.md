# CLAUDE.md — Chess Project

This file provides guidance for AI assistants working on this codebase.

---

## Project Overview

A Python automation script that fetches chess game data from the [Lichess](https://lichess.org) platform, analyzes opening performance, and sends a daily personalized email with performance insights. It is designed to run on a free [PythonAnywhere](https://www.pythonanywhere.com/) account as a scheduled daily job.

---

## Repository Structure

```
Chess_project/
├── CLAUDE.md               # This file
├── README.md               # User-facing project description
├── requirements.txt        # Pinned Python dependencies
├── .gitignore              # Excludes credentials.py, venv, notebooks, bytecode
├── src/
│   ├── everyday_mail.py    # Main entry point — orchestrates API calls and email send
│   ├── functions.py        # All core logic (9 functions)
│   └── credentials.py      # NOT in git — must be created manually (see below)
└── image/
    └── screenshot.jpeg     # Example of a generated email (reference only)
```

---

## Key Files

### `src/everyday_mail.py`
The main script and only entry point. Run this file to execute the full pipeline:
1. Fetch user profile and last 100 analyzed blitz games (for daily summary).
2. Fetch last 200 analyzed blitz games (for historical performance report).
3. Build three text sections: rating progress, yesterday's games, opening performance history.
4. Send a text email via the Mailgun API.

The opening history section (`grades_history`) is only appended to the email when it is non-empty (i.e., when at least one opening has been played 5+ times with an imperfect grade).

### `src/functions.py`
All business logic lives here. Functions (in dependency order):

| Function | Purpose |
|---|---|
| `send_simple_message(mail_api_url, key, sender, to, subject, text)` | Sends a plain-text email via Mailgun HTTP API |
| `am_winner(game, username)` | Returns `True` if the user won; `False` for losses **and draws** |
| `am_white(game, username)` | Returns `True` if the user played white |
| `progress_message(user)` | Formats current blitz rating and recent progress delta |
| `yesterday_message(games, username)` | Summarizes games played yesterday with win/draw/loss counts, opening names, and mistake locations |
| `opening_mistake(game, username)` | Scans the first 16 half-moves for a "Mistake" or "Blunder" engine judgment; returns `(bool, move_number)` |
| `opening_grades(games, username)` | Iterates games and assigns a numeric grade per game (mistake move number, or 10 if clean) |
| `grades_history(games, username, min_played)` | Builds a pandas DataFrame and returns a string table of underperforming openings with sufficient repetition; returns `""` if none qualify |

### `src/credentials.py` (not in git)
Must be created manually before running the script. Expected exports:

```python
username    = "your_lichess_username"
mail_api_url = "https://api.mailgun.net/v3/YOUR_DOMAIN/messages"
key         = "your_mailgun_api_key"
sender      = "Chess Bot <mailbot@YOUR_DOMAIN>"
to          = "your@email.com"
```

---

## Setup & Running

```bash
# 1. Clone the repo
git clone <repo-url>
cd Chess_project

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create credentials file
cp /dev/null src/credentials.py
# Then edit src/credentials.py with your actual credentials

# 5. Run the script
cd src
python everyday_mail.py
```

On success, the script prints `Email succesful` (note: intentional typo in source).

---

## Dependencies

All dependencies are pinned to 2022 versions in `requirements.txt`:

| Package | Version | Purpose |
|---|---|---|
| `python-lichess` | 0.10 | Lichess REST API client |
| `pandas` | (transitive) | DataFrame aggregation for opening stats |
| `requests` | 2.28.1 | HTTP client (Mailgun email send) |
| `certifi`, `charset-normalizer`, `idna`, `urllib3`, `six` | various | Networking/encoding utilities |

`pandas` is not listed in `requirements.txt` directly — it is used in `functions.py` (`import pandas as pd`) but must be installed separately if not already present.

---

## Architecture & Design Notes

- **Single-threaded, synchronous**: All API calls and processing happen sequentially. No async, no threading.
- **No CLI arguments**: The script has no argument parsing. All configuration is via `credentials.py`.
- **Opening threshold**: The opening phase is defined as the first **16 half-moves** (8 full moves). This is hardcoded in `opening_mistake()` at line 146.
- **Grade scale**: A "grade" of 10 means a clean opening (no mistake in the first 16 half-moves). Lower values indicate the half-move number where the first mistake occurred.
- **Minimum games filter**: `grades_history` only reports openings played at least `min_played` times (currently called with `min_played=5`).
- **Games are generators**: `lichess.api.user_games()` returns a lazy generator. Functions that accept `games` consume it once — the same generator cannot be reused.

---

## Common Pitfalls

1. **Credentials missing**: If `src/credentials.py` does not exist, the script fails immediately with an `ImportError`.
2. **Run from `src/` directory**: `everyday_mail.py` uses `from functions import ...` and `from credentials import ...`, which require the working directory to be `src/`.
3. **Games generator exhaustion**: `games` and `games_2` are separate API calls returning separate generators. Do not pass the same generator to multiple functions.
4. **No error handling**: API failures (network errors, Lichess downtime, Mailgun auth errors) will raise unhandled exceptions. Wrap calls in try/except if running in production.
5. **`pandas` not in requirements.txt**: Install manually with `pip install pandas` if not already available.

---

## Testing

There is **no test suite**. There are no test files, no testing framework, and no CI/CD configuration. Any changes should be validated by running `src/everyday_mail.py` directly against a real Lichess account with valid credentials.

---

## Conventions

- **Language**: Python 3 with type hints on all function signatures.
- **Docstrings**: Google style (`Args:`, `Returns:` sections).
- **No linting config**: No `.flake8`, `.pylintrc`, or `pyproject.toml`. Follow PEP 8 conventions manually.
- **No formatting config**: No Black or isort configuration is present.
- **Credentials**: Never commit `src/credentials.py`. It is listed in `.gitignore`.
- **Notebooks**: The exploratory data analysis notebook (`src/data_visualization.ipynb`) is gitignored and should not be committed.

---

## Deployment (PythonAnywhere)

1. Upload the repo to PythonAnywhere (or clone via git).
2. Create a virtual environment and install dependencies.
3. Create `src/credentials.py` with real credentials.
4. In the PythonAnywhere **Tasks** tab, schedule a daily task:
   ```
   cd /path/to/Chess_project/src && python everyday_mail.py
   ```
5. The free tier allows one scheduled task, which is sufficient for this project.

---

## Git History Summary

The project was developed rapidly in November 2022 and last updated December 2022. Key milestones:

- `2022-11-04`: Initial commit, first daily mail script
- `2022-11-05`: Refactored functions into `functions.py`, added requirements and screenshot
- `2022-11-13`: Added `grades_history` function, exploratory data analysis (kept out of git), removed recent games from email body
- `2022-12-04`: Updated README
- `2026-02-27`: Refactored draw handling in `am_winner`/`yesterday_message`; removed dead `game_move_list` function; re-added opening history section to email body; guarded empty `grades_history` output
