#!/usr/bin/env python3
"""
EE / NYC-metro Job Search — monthly automation.
Sources: USAJOBS API, Adzuna API, Greenhouse API, targeted careers pages.

Run locally:  python search.py
Run in CI:    triggered by .github/workflows/job-search.yml

Configured for: Eric Wenner (BS+MS ECE, U Rochester 2024). Casts wide across
semiconductor R&D, QE/test/validation, and general EE early-career roles.
"""

import hashlib
import json
import os
import re
import time
from datetime import date

import anthropic
import requests
from bs4 import BeautifulSoup

from applicant_profile import (
    PROFILE, SEARCH_TERMS, BLOCKLIST_KW, AREA_TIERS,
    METRO_STATE_TOKENS, TRAINING_EXAMPLES_TEXT,
)

# ── Config ────────────────────────────────────────────────────────────────────
JOBS_FILE = "jobs.json"
TODAY     = date.today().isoformat()
HEADERS   = {"User-Agent": "Mozilla/5.0 (compatible; EEJobBot/1.0)"}

USAJOBS_KEY   = os.environ.get("USAJOBS_API_KEY", "")
USAJOBS_EMAIL = os.environ.get("USAJOBS_EMAIL", "")
ADZUNA_ID     = os.environ.get("ADZUNA_APP_ID", "")
ADZUNA_KEY    = os.environ.get("ADZUNA_APP_KEY", "")
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY", "")


# ── Helpers ───────────────────────────────────────────────────────────────────
def load_existing() -> dict:
    """Return {id: job} for all jobs currently in jobs.json."""
    if not os.path.exists(JOBS_FILE):
        return {}
    with open(JOBS_FILE) as f:
        return {j["id"]: j for j in json.load(f)}


def make_id(title: str, org: str) -> str:
    """Stable 12-char ID so we don't re-enrich jobs we already have."""
    key = f"{title.lower().strip()}|{org.lower().strip()}"
    return hashlib.md5(key.encode()).hexdigest()[:12]


def clean_html(raw: str, max_chars: int = 600) -> str:
    """Strip HTML tags and truncate."""
    text = BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True)
    return text[:max_chars]


def get_area_tier(location: str) -> int:
    """Return NYC-metro tier (1-4) or 0 for remote/unknown."""
    if not location:
        return 0
    loc = location.upper()
    if "REMOTE" in loc or "ANYWHERE" in loc or "WORK FROM HOME" in loc:
        return 0  # neutral — he's already in metro so remote is fine but not preferred
    # Non-US countries → not applicable
    for country in ("CANADA", "UNITED KINGDOM", "GERMANY", "FRANCE",
                    "NETHERLANDS", "AUSTRALIA", "INDIA", "CHINA", "IRELAND"):
        if country in loc:
            return 4
    # Check specific areas
    for tier, tokens in AREA_TIERS:
        for tok in tokens:
            if tok.upper() in loc:
                return tier
    # NY/NJ/CT that didn't match a specific city → outer metro (tier 3)
    if any(t in loc for t in METRO_STATE_TOKENS):
        return 3
    return 4  # outside metro


def job_stub(title, org, location, link, desc="", remote="On-site",
             jtype="full-time", tags=None, source="") -> dict:
    return {
        "id":           make_id(title, org),
        "title":        title,
        "organization": org,
        "location":     location,
        "remote":       remote,
        "type":         jtype,
        "tags":         tags or [],
        "link":         link,
        "posted":       TODAY,
        "description":  desc,
        "source":       source,
        # AI fields — populated later by enrich()
        "ai_summary":              "",
        "qualification_score":     0,
        "qualification_rationale": "",
        "interest_score":          0,
        "interest_rationale":      "",
        "location_tier":           0,
    }


# ── Claude enrichment ─────────────────────────────────────────────────────────
def enrich(job: dict) -> dict:
    """Score qualification + interest and write a two-sentence summary."""
    if not ANTHROPIC_KEY:
        return job

    tier      = get_area_tier(job.get("location", ""))
    tier_desc = {
        0: "Remote/Unknown",
        1: "Tier 1 — Short commute from Lyndhurst NJ",
        2: "Tier 2 — Reasonable NYC-metro commute",
        3: "Tier 3 — Outer metro, longer commute",
        4: "Tier 4 — Outside NYC metro",
    }.get(tier, "Unknown")

    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
    prompt = f"""You are evaluating job postings for an early-career electrical
& computer engineer job-searching in the NYC metro area.

APPLICANT PROFILE:
{PROFILE}

SCORING INSTRUCTIONS:
Return TWO separate scores:

qualification_score (1-10): How well does his background match the requirements?
  10 = perfect match (right level, exact skill/domain overlap)
  7-9 = strong match (right degree + level, adjacent experience)
  4-6 = partial match (transferable skills but gaps)
  1-3 = poor match (wrong field, wrong level, or requires 5+ yrs experience
        he does not have)

interest_score (1-10): How interested would HE likely be in this role?
  Apply these modifiers based on the job content:
  LOCATION — job location is: {job.get("location", "Unknown")} ({tier_desc})
    Tier 1 → +2, Tier 2 → +1, Tier 3 → 0, Tier 4 → -3, Remote → 0

  BOOST interest for: entry-level / new-grad / Engineer I / Associate titles,
    semiconductor / device / nanoelectronics / materials characterization
    (his research area), test / QE / validation / hardware bring-up (his
    current work), R&D roles, medical-device instrumentation (Baxter co-op),
    rotational / development programs.

  REDUCE interest for: senior / staff / principal / lead / manager titles (-3
    interest AND -3 qualification — he does not have the years), software /
    SRE / DevOps / data-eng roles (-2, wrong field), sales-engineer / solutions
    -engineer / customer-success (-3, not R&D), trade / technician non-degreed
    roles (-3, wastes his degree), 10+ years experience required (-3 qual).

CALIBRATION EXAMPLES (illustrative — not real reviewed jobs):
{TRAINING_EXAMPLES_TEXT}

JOB TO EVALUATE:
Title: {job['title']}
Organization: {job['organization']}
Location: {job['location']} — {tier_desc}
Type: {job.get('type', 'unknown')}
Description: {job.get('description', 'No description available.')}

Return ONLY valid JSON, no markdown fences:
{{
  "summary": "Two-sentence plain-English summary of what makes this role distinctive.",
  "qualification_score": 7,
  "qualification_rationale": "One sentence on how well his background matches requirements.",
  "interest_score": 8,
  "interest_rationale": "One sentence on why this role does or doesn't match his interests."
}}"""

    try:
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = resp.content[0].text.strip()

        # Strip markdown fences if Claude added them despite instructions
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw.strip())
        raw = raw.strip()

        if not raw:
            raise ValueError("Claude returned an empty response")

        ai = json.loads(raw)
        job["ai_summary"]              = ai.get("summary", "")
        job["qualification_score"]     = max(1, min(10, int(ai.get("qualification_score", 5))))
        job["qualification_rationale"] = ai.get("qualification_rationale", "")
        job["interest_score"]          = max(1, min(10, int(ai.get("interest_score", 5))))
        job["interest_rationale"]      = ai.get("interest_rationale", "")
        job["location_tier"]           = tier
    except Exception as e:
        print(f"    ⚠ Claude enrichment failed for '{job['title']}': {e}")
        if "raw" in dir() and raw:
            print(f"       Raw response preview: {raw[:120]!r}")
        job.setdefault("qualification_score", 0)
        job.setdefault("interest_score", 0)
        job.setdefault("location_tier", tier)

    time.sleep(1.5)
    return job


# ── USAJOBS API ───────────────────────────────────────────────────────────────
# NY/NJ/CT filter at the API level — cheaper than filtering client-side.
USAJOBS_LOCATIONS = ["New York, New York", "New York, NY", "Newark, NJ",
                     "Jersey City, NJ", "Hartford, CT", "Stamford, CT"]

def search_usajobs() -> list:
    results = []
    for term in SEARCH_TERMS:
        try:
            r = requests.get(
                "https://data.usajobs.gov/api/search",
                headers={
                    "Host":              "data.usajobs.gov",
                    "User-Agent":        USAJOBS_EMAIL,
                    "Authorization-Key": USAJOBS_KEY,
                },
                params={
                    "Keyword":           term,
                    "LocationName":      "New York, New York;Newark, New Jersey",
                    "Radius":            50,   # miles from listed locations
                    "ResultsPerPage":    25,
                },
                timeout=15,
            )
            r.raise_for_status()
            items = r.json().get("SearchResult", {}).get("SearchResultItems", [])
            for item in items:
                d    = item.get("MatchedObjectDescriptor", {})
                title = d.get("PositionTitle", "").strip()
                org   = d.get("DepartmentName", d.get("OrganizationName", "Federal Agency"))
                locs  = d.get("PositionLocation", [{}])
                loc   = locs[0].get("LocationName", "USA") if locs else "USA"
                link  = (d.get("ApplyURI") or [""])[0]
                desc  = clean_html(
                    d.get("UserArea", {}).get("Details", {}).get("JobSummary", "")
                )
                if title:
                    results.append(job_stub(
                        title, org, loc, link, desc,
                        tags=["government"], source="USAJOBS"
                    ))
        except Exception as e:
            print(f"  ⚠ USAJOBS '{term}': {e}")
        time.sleep(0.5)
    return results


# ── Adzuna API ────────────────────────────────────────────────────────────────
def search_adzuna() -> list:
    """Adzuna with NYC location + 50-mile radius. Covers NJ, LI, lower CT."""
    results = []
    for term in SEARCH_TERMS:
        try:
            r = requests.get(
                "https://api.adzuna.com/v1/api/jobs/us/search/1",
                params={
                    "app_id":           ADZUNA_ID,
                    "app_key":          ADZUNA_KEY,
                    "what":             term,
                    "where":            "New York, NY",
                    "distance":         50,   # miles
                    "results_per_page": 50,
                },
                timeout=15,
            )
            r.raise_for_status()
            for item in r.json().get("results", []):
                title = item.get("title", "").strip()
                org   = item.get("company", {}).get("display_name", "Unknown")
                loc   = item.get("location", {}).get("display_name", "USA")
                link  = item.get("redirect_url", "")
                desc  = clean_html(item.get("description", ""))
                if title:
                    results.append(job_stub(
                        title, org, loc, link, desc,
                        tags=[], source="Adzuna"
                    ))
        except Exception as e:
            print(f"  ⚠ Adzuna '{term}': {e}")
        time.sleep(0.5)
    return results


# ── Greenhouse API ────────────────────────────────────────────────────────────
# Public JSON — no auth required. To add a company: find their slug at
# boards.greenhouse.io/<slug> and verify it returns JSON at the API URL below.
# The slugs below are known to work but should be sanity-checked periodically.
GREENHOUSE_BOARDS = {
    "Two Sigma":        "twosigma",
    "Ramp":             "ramp",
    "Rokt":             "rokt",
    "Betterment":       "betterment",
    "Datadog":          "datadog",
    # Add more EE-relevant NYC employers as you find their slugs.
}

def search_greenhouse() -> list:
    results = []
    for org, slug in GREENHOUSE_BOARDS.items():
        try:
            r = requests.get(
                f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
                params={"content": "true"},
                timeout=15,
            )
            r.raise_for_status()
            for item in r.json().get("jobs", []):
                title = item.get("title", "").strip()
                loc   = item.get("location", {}).get("name", "USA")
                link  = item.get("absolute_url", "")
                desc  = clean_html(item.get("content", ""))
                if title:
                    results.append(job_stub(
                        title, org, loc, link, desc,
                        tags=["industry"], source="Greenhouse"
                    ))
        except Exception as e:
            print(f"  ⚠ Greenhouse {org}: {e}")
        time.sleep(0.5)
    return results


# ── Custom scrapers ───────────────────────────────────────────────────────────
_SKIP_TITLES = {
    "register your interest", "read more", "see all jobs", "see all positions",
    "view job openings", "view all jobs", "view all positions", "view open positions",
    "apply now", "apply here", "apply today", "learn more", "find out more",
    "privacy policy", "terms of use", "terms and conditions", "terms of service",
    "cookie policy", "accessibility", "contact us", "about us", "our team",
    "home", "news", "blog", "press", "donate", "subscribe",
    "no positions available", "no current openings", "check back soon",
}

def _is_valid_job_title(title: str) -> bool:
    """Filter out nav links, footer links, CTAs, emails, phones."""
    t = title.strip()
    if len(t) < 10 or len(t) > 150:
        return False
    if t.lower() in _SKIP_TITLES:
        return False
    if "@" in t:
        return False
    if re.search(r'\d{3}[-.\s]\d{3}[-.\s]\d{4}', t):
        return False
    if t.isupper() and len(t.split()) <= 5:
        return False
    return True


def _scrape(url: str, selectors: list, base: str,
            org: str, location: str, tags: list, source: str) -> list:
    """
    Generic scraper: try each CSS selector in order, collect title+link pairs.
    Returns an empty list (never raises) so one broken source can't kill the run.
    """
    jobs = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        seen_titles = set()
        for sel in selectors:
            for el in soup.select(sel):
                title = el.get_text(" ", strip=True)
                if not _is_valid_job_title(title) or title in seen_titles:
                    continue
                seen_titles.add(title)
                a    = el if el.name == "a" else (el.find("a") or el.find_parent("a"))
                href = (a.get("href", "") if a else "") or url
                if href and not href.startswith("http"):
                    href = base.rstrip("/") + "/" + href.lstrip("/")
                jobs.append(job_stub(title, org, location, href, tags=tags, source=source))
    except Exception as e:
        print(f"  ⚠ {org} scrape failed: {e}")
    return jobs


def scrape_targeted() -> list:
    """
    Targeted careers-page scrapers for EE-relevant NYC-area employers.
    NOTE: Scrapers are FRAGILE — sites change their HTML often. If a scraper
    stops finding jobs, its CSS selectors probably need updating. The Greenhouse
    and Adzuna/USAJOBS APIs are much more reliable; prefer those when possible.
    """
    jobs = []

    # ── IBM Research (Yorktown Heights, NY) ──────────────────────────────────
    # IBM uses Workday for their main careers, but has a research careers page.
    jobs += _scrape(
        "https://research.ibm.com/careers",
        ["a[href*='job']", ".career-card a", "h3 a", "h2 a"],
        "https://research.ibm.com",
        "IBM Research", "Yorktown Heights, NY",
        ["industry", "research", "semiconductor"], "IBM Research",
    )

    # ── Con Edison careers (SuccessFactors ATS) ──────────────────────────────
    jobs += _scrape(
        "https://www.coned.com/en/careers/jobs",
        ["a[href*='job']", ".job-listing a", "h3 a"],
        "https://www.coned.com",
        "Con Edison", "New York, NY",
        ["industry", "utility"], "Con Edison",
    )

    # ── Regeneron careers ────────────────────────────────────────────────────
    jobs += _scrape(
        "https://careers.regeneron.com/jobs",
        [".job-title a", "a[href*='job-details']", "h3 a"],
        "https://careers.regeneron.com",
        "Regeneron", "Tarrytown, NY",
        ["industry", "biotech", "medical device"], "Regeneron",
    )

    # ── Northrop Grumman (early-career page, Bethpage LI) ────────────────────
    jobs += _scrape(
        "https://www.northropgrumman.com/careers/early-career",
        ["a[href*='jobs']", ".job-listing a", "h3 a"],
        "https://www.northropgrumman.com",
        "Northrop Grumman", "Bethpage, NY",
        ["industry", "defense"], "Northrop Grumman",
    )

    # ── L3Harris careers (heavy NJ presence) ─────────────────────────────────
    jobs += _scrape(
        "https://careers.l3harris.com/jobs",
        [".job-title a", "a[href*='job-details']", "h3 a", "h2 a"],
        "https://careers.l3harris.com",
        "L3Harris", "Clifton, NJ",
        ["industry", "defense"], "L3Harris",
    )

    # ── Nokia Bell Labs (Murray Hill NJ) ─────────────────────────────────────
    jobs += _scrape(
        "https://www.bell-labs.com/careers/",
        ["a[href*='job']", "a[href*='career']", "h3 a", "h2 a"],
        "https://www.bell-labs.com",
        "Nokia Bell Labs", "Murray Hill, NJ",
        ["industry", "research"], "Bell Labs",
    )

    return jobs


# ── Relevance filter ─────────────────────────────────────────────────────────
# Runs BEFORE Claude so we don't waste API calls on irrelevant postings.

# Known EE-heavy NYC-area employers — pass through even if title is generic.
COMPANY_WHITELIST = {
    # Semiconductor / research
    "ibm", "ibm research", "intel", "amd", "nvidia", "qualcomm",
    "analog devices", "texas instruments", "applied materials", "asml",
    "nokia bell labs", "bell labs", "samsung",
    # NYC-area defense / aerospace
    "northrop grumman", "l3harris", "raytheon", "bae systems", "boeing",
    "lockheed martin", "leidos", "general dynamics",
    # NYC-area utilities / infrastructure
    "con edison", "coned", "national grid", "pseg", "mta",
    "port authority", "nyc transit",
    # Consumer / hardware
    "apple", "google", "meta", "amazon", "microsoft",
    # Medical devices / biotech (his Baxter link)
    "regeneron", "baxter", "medtronic", "stryker", "boston scientific",
    "philips", "siemens healthineers", "j&j", "johnson & johnson",
    "abbott", "bd", "becton dickinson",
    # Finance-adjacent hardware (Bloomberg terminals etc.)
    "bloomberg", "two sigma", "jane street", "hudson river trading",
    # NYC-area startups / others
    "peloton", "spotify", "ramp",
}

# Positive keyword filter — job must contain at least one of these OR be
# from a whitelisted company to pass through.
RELEVANT_KW = [
    # General EE roles
    "electrical engineer", "electronics engineer", "hardware engineer",
    "hardware design engineer", "circuit design", "pcb design",
    "analog engineer", "digital design engineer", "mixed signal engineer",
    "rf engineer", "microwave engineer", "fpga engineer", "asic engineer",
    "embedded engineer", "embedded systems", "firmware engineer",
    # Semiconductor / device
    "semiconductor engineer", "device engineer", "process engineer semiconductor",
    "nanoelectronics", "thin film", "photolithography", "cleanroom",
    "materials characterization", "afm", "atomic force microscopy",
    "wafer", "fab engineer", "photonics engineer", "mems engineer",
    # QE / test / validation
    "test engineer", "hardware test", "board bring-up", "board bringup",
    "validation engineer", "verification engineer",
    "quality engineer", "quality assurance engineer",
    "environmental test", "reliability engineer",
    # R&D / other
    "research engineer", "r&d engineer", "instrumentation engineer",
    "electro-mechanical engineer", "electromechanical engineer",
    "controls engineer", "systems engineer",
    "engineer i", "engineer 1", "associate engineer", "new grad engineer",
    "junior engineer",
]

def is_relevant(job: dict) -> bool:
    text = (job.get("title", "") + " " + job.get("description", "")).lower()

    # ── Step 1: Hard blocklist — drop regardless of company ─────────────────
    if any(kw in text for kw in BLOCKLIST_KW):
        return False

    # ── Step 2: Known EE-relevant companies always pass ─────────────────────
    org = job.get("organization", "").lower()
    if any(co in org for co in COMPANY_WHITELIST):
        return True

    # ── Step 3: Keyword relevance ───────────────────────────────────────────
    return any(kw in text for kw in RELEVANT_KW)


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("⚡ EE / NYC-metro Job Search")
    print("=" * 44)

    existing = load_existing()
    print(f"Jobs already on file: {len(existing)}")

    # ── Gather candidates ────────────────────────────────────────────────────
    raw: list = []

    if USAJOBS_KEY and USAJOBS_EMAIL:
        print("\n→ USAJOBS API")
        raw += search_usajobs()
    else:
        print("\n⚠ Skipping USAJOBS (set USAJOBS_API_KEY + USAJOBS_EMAIL secrets)")

    if ADZUNA_ID and ADZUNA_KEY:
        print("→ Adzuna API")
        raw += search_adzuna()
    else:
        print("⚠ Skipping Adzuna (set ADZUNA_APP_ID + ADZUNA_APP_KEY secrets)")

    print("→ Greenhouse (Two Sigma, Ramp, Rokt, Betterment, Datadog)")
    raw += search_greenhouse()

    print("→ Targeted scrapers (IBM Research, ConEd, Regeneron, Northrop, L3Harris, Bell Labs)")
    raw += scrape_targeted()

    print(f"\nRaw candidates: {len(raw)}")

    # ── Deduplicate + relevance filter ───────────────────────────────────────
    seen   = set(existing.keys())
    new_jobs = []
    for job in raw:
        if job["id"] in seen:
            continue
        if not is_relevant(job):
            continue
        seen.add(job["id"])
        new_jobs.append(job)

    print(f"New relevant jobs after dedup: {len(new_jobs)}")

    # ── Claude enrichment ────────────────────────────────────────────────────
    if new_jobs:
        if ANTHROPIC_KEY:
            print(f"\n🤖 Enriching with Claude ({len(new_jobs)} jobs)...")
            for i, job in enumerate(new_jobs, 1):
                print(f"  [{i}/{len(new_jobs)}] {job['title']} @ {job['organization']}")
                new_jobs[i - 1] = enrich(job)
        else:
            print("⚠ Skipping Claude enrichment (set ANTHROPIC_API_KEY secret)")

    # ── Merge and save ───────────────────────────────────────────────────────
    merged = new_jobs + list(existing.values())
    with open(JOBS_FILE, "w") as f:
        json.dump(merged, f, indent=2)

    # Small metadata file for the website
    meta = {
        "last_run":  TODAY,
        "new_count": len(new_jobs),
        "total":     len(merged),
    }
    with open("meta.json", "w") as f:
        json.dump(meta, f, indent=2)

    if new_jobs:
        print(f"\n✅ {len(new_jobs)} new job(s) added — {len(merged)} total on board")
    else:
        print(f"\n⚡ No new jobs this month — board is up to date ({len(merged)} existing positions)")


if __name__ == "__main__":
    main()
