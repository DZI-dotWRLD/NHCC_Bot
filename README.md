# NHCC Bot

A Telegram bot (Aiogram 3) to schedule tennis lessons and sync them with Google Calendar.

## Run (local)
- Windows: `scripts/dev_run.ps1`
- macOS/Linux: `scripts/dev_run.sh`

Both scripts add `src` to `PYTHONPATH` and run `nhcc_bot.app`.

## Configuration
- Copy `.env.example` to `.env` and set:
  - `BOT_TOKEN`
  - `GOOGLE_API_CREDENTIALS` (path to service account JSON)
  - `CALENDAR_ID`

## Project Structure
- `src/nhcc_bot/app.py` — app entrypoint
- `src/nhcc_bot/handlers/` — message handlers (FSM booking, /health)
- `src/nhcc_bot/services/` — Google Calendar integration
- `src/nhcc_bot/config/` — settings loader
- `src/nhcc_bot/utils/` — logging and helpers
- `scripts/` — dev run helpers

## Features
- Guided booking (summary → type → duration → date → time → attendee name)
- Concurrent sessions via Aiogram FSM
- Availability checks via Calendar Free/Busy API
- Creates calendar events with lesson details
- Returns a PDF confirmation to the user

## Notes
- Run via the scripts or `python -m nhcc_bot.app` with `PYTHONPATH=src`.

## Google Calendar Setup
- Enable "Google Calendar API" in Google Cloud for the project that owns your service account key.
- Share the target calendar with the service account email (from the JSON) with "Make changes to events".
- Put the key JSON file outside of version control; reference it via `GOOGLE_API_CREDENTIALS`.

## GitHub Upload Checklist
- Do not commit secrets:
  - `.env` (ignored)
  - Service account JSON (ignored by pattern)
  - Local virtualenvs: `.venv/` (ignored)
- Minimal publishable files:
  - `src/nhcc_bot/**`, `scripts/**`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`
- Initialize and push:
  - `git init`
  - `git add .`
  - `git commit -m "Initial commit: NHCC Bot"`
  - Create a GitHub repo, then: `git remote add origin <repo-url>`
  - `git push -u origin main`

## Troubleshooting
- Missing packages: install with your venv’s pip `-r requirements.txt`.
- Timezone errors on Windows: ensure `tzdata` is installed (included in requirements).
- Calendar permission errors: verify calendar sharing and correct `CALENDAR_ID`.
