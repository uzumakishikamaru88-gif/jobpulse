# JobPulse

Job alerts on Telegram for data science, ML and AI roles in India. Pick the companies and keywords you care about, connect Telegram, and JobPulse sends you new matching openings from 35+ company career pages and LinkedIn — optionally ranked against your resume by an LLM.

## How it works

```
GitHub Actions (every 6h)          Render (FastAPI)                     Vercel (Next.js)
scripts/scrape_to_supabase.py ──▶  Supabase: scrape_cache  ◀── reads ── dashboard: companies,
  runs src/scrapers/*               users, user_configs,                 keywords, schedule,
                                    job_history                          resume, Telegram link
                                         │
cron-job.org ── GET /api/notify ──▶ filter cache per user ──▶ score with LLM ──▶ Telegram bot
              (hourly, ?token=)
```

- **Scraping** — `scripts/scrape_to_supabase.py` runs every scraper in `src/scrapers/` with the union of all users' keywords and upserts results into the `scrape_cache` table.
- **Notifications** — `/api/notify` is called hourly. For every active user whose chosen hour matches, it filters the cache by their companies, keywords, India location and max job age, skips jobs already sent (`job_history`), scores the rest against their resume, and sends them on Telegram.
- **Telegram bot** — runs in webhook mode on the backend. Users link their chat via a one-time deep link, and can manage settings with `/pause`, `/resume`, `/settings`, `/add`, `/remove`, `/set time`, `/set frequency`.

## Project layout

```
backend/            FastAPI app (auth, config, notify, Telegram webhook)
frontend/           Next.js + Tailwind dashboard
src/scrapers/       Career-page, ATS and LinkedIn scrapers
src/config.py       Companies tracked by the scrapers
scripts/            Scrape → Supabase job (used by GitHub Actions)
.github/workflows/  Scheduled scrape
```

## Local development

```bash
cp .env.example .env          # fill in the values
pip install -r requirements.txt -r backend/requirements.txt
playwright install --with-deps chromium
uvicorn backend.app:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev                   # http://localhost:3000
```

## Deployment

| Piece | Where | Notes |
|---|---|---|
| Database | Supabase | Use the session pooler connection string as `DATABASE_URL` |
| Backend | Render (free) | `render.yaml`; set the env vars from `.env.example` |
| Frontend | Vercel | `vercel.json`; set `NEXT_PUBLIC_API_URL` to the Render URL |
| Scraper | GitHub Actions | Repo secret: `DATABASE_URL` |
| Schedules | cron-job.org | `GET /health` every 5–10 min (keeps Render awake); `GET /api/notify?token=<NOTIFY_SECRET>` hourly |

Add `https://<render-url>/api/auth/callback` as an authorized redirect URI on your Google OAuth client.

## LLM scoring

Scoring uses any OpenAI-compatible `chat/completions` endpoint, configured with `ZEN_API_URL`, `ZEN_MODEL` and `ZEN_API_KEY`. The defaults point at a free model on [OpenRouter](https://openrouter.ai). Users can also supply their own key in the dashboard.
