# EE Jobs :: NYC

Monthly automated job search for early-career EE roles in the NYC metro area.
Forked from Jillian's plant science job board, retuned for Eric Wenner.

## What it does

Every month (1st of the month, 9 UTC), GitHub Actions runs `search.py`, which:

1. Hits USAJOBS + Adzuna APIs with EE-focused search terms, filtered to a
   50-mile radius of Manhattan.
2. Pulls jobs from selected Greenhouse boards.
3. Scrapes a handful of NYC-area careers pages (IBM Research, ConEd, Regeneron,
   Northrop Grumman, L3Harris, Nokia Bell Labs).
4. Filters out senior/staff/principal titles, sales-engineer roles, and other
   non-fits (see `BLOCKLIST_KW` in `applicant_profile.py`).
5. Sends each surviving job to Claude for a two-sentence summary,
   qualification score (1-10), and interest score (1-10) calibrated to Eric's
   background and NYC-metro commute preferences.
6. Commits the updated `jobs.json` back to the repo.

The static site (`index.html`) reads `jobs.json` client-side and renders the
board with filtering, sorting, and per-job status tracking (saved in
`localStorage`).

## Setup

1. **Push to GitHub**, then add these secrets under Settings → Secrets and
   variables → Actions:
   - `USAJOBS_API_KEY` and `USAJOBS_EMAIL` (register at developer.usajobs.gov)
   - `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` (register at developer.adzuna.com)
   - `ANTHROPIC_API_KEY` (console.anthropic.com)

2. **Enable GitHub Pages**: Settings → Pages → Source: `main` branch, `/` root.
   The site will be live at `https://<username>.github.io/<repo>/`.

3. **Update the GitHub link** in `index.html`'s footer — search for
   `YOUR_USERNAME/YOUR_REPO` and replace with the real path.

4. **Run manually the first time**: Actions tab → Monthly Job Search → Run
   workflow. Should populate `jobs.json` with the first batch. If enrichment
   is slow, that's expected — Claude runs ~1.5s per job.

## Tuning it as you go

- **Recalibrate scoring**: as Eric flags jobs he likes or hates, add them to
  `TRAINING_EXAMPLES_TEXT` in `applicant_profile.py`. The current examples are
  synthetic; real ones will drift the scoring toward what he actually wants.
- **Add companies**: append to `COMPANY_WHITELIST` in `search.py` — anything
  in that set passes the relevance filter regardless of title keywords.
- **Add scraping targets**: add another `_scrape(...)` call in
  `scrape_targeted()`. Scrapers are fragile — check them if a source stops
  returning jobs.
- **Adjust commute tiers**: `AREA_TIERS` in `applicant_profile.py` (and the
  mirror copy in `index.html`) drives location scoring. If Eric moves or his
  commute tolerance changes, update these.
- **Change cadence**: cron in `.github/workflows/job-search.yml`.

## Local testing

```bash
# One-off local run (needs the same secrets exported as env vars):
export USAJOBS_API_KEY=... USAJOBS_EMAIL=... ADZUNA_APP_ID=... \
       ADZUNA_APP_KEY=... ANTHROPIC_API_KEY=...
pip install requests beautifulsoup4 anthropic
python search.py

# Preview the site (need Python — since fetch() can't hit local file:// URLs):
python -m http.server 8000
# then open http://localhost:8000
```

## What's different from Jillian's version

- No cover letter opener generation — dropped to save API cost.
- `STATE_TIERS` replaced by `AREA_TIERS` for NYC-metro granularity.
- Search terms, blocklist, interest boosters, whitelist, and training
  examples all EE-tuned.
- Scrapers point at EE-relevant employers, not plant science orgs.
- Dark theme, monospace-heavy typography (JetBrains Mono + Inter).
- Adzuna and USAJOBS queries now include a location filter at the API level,
  which cuts down on the "500 California postings" noise before it hits Claude.
