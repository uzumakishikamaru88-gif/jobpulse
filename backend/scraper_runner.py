"""Scraper runner: keyword-agnostic cache + per-user notification pipeline.

Reuses src/scrapers/* directly. The global scrape fetches ALL jobs from ALL
curated companies (no keyword filter) and stores them in scrape_cache. Per-user
notification then filters the cache by user.companies + user.keywords + India + date.

Heavy scraper imports (Playwright etc.) are deferred inside run_global_scrape()
so that Render can import this module for notify_user() without needing Playwright.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from sqlalchemy.orm import Session
from backend.models import ScrapeCache, UserConfig, User, JobHistory
from backend.config import CURATED_COMPANIES, DEFAULT_KEYWORDS
from src.scrapers.base import Job


def _score_with_resume(jobs: list[Job], resume: str, zen_api_key: str) -> list[Job]:
    """Score jobs against resume using Zen API. Self-contained — does not depend
    on src/classifier.py (which reads from a file). Uses the user's resume from DB."""
    import json
    import requests

    from backend.config import ZEN_API_URL, ZEN_MODEL

    if not jobs or not zen_api_key:
        return jobs

    if len(jobs) > 15:
        batches = [jobs[i:i + 15] for i in range(0, len(jobs), 15)]
    else:
        batches = [jobs]

    for batch in batches:
        lines = []
        for i, job in enumerate(batch):
            desc = (job.description or "")[:2000]
            lines.append(f"{i}. Title: {job.title} | Company: {job.company} | {desc}")
        prompt = "\n".join(lines)

        payload = {
            "model": ZEN_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a job relevance classifier for a data science professional's job search.\n\n"
                        f"Candidate Resume:\n{resume}\n\n"
                        "The candidate is open to ALL data science / ML / AI roles, not limited to their specific past experience. "
                        "Consider transferable skills — the candidate can learn domain-specific knowledge.\n\n"
                        "Rate each job's relevance on a scale of 1-10 (INTEGER, not decimal).\n"
                        "8-10: Direct match with candidate's skills and experience.\n"
                        "5-7: Related DS/ML role — candidate could transition.\n"
                        "1-4: Not a data science role or requires very different skillset.\n\n"
                        "Do NOT output any reasoning or thinking process. "
                        "Return ONLY a valid JSON array with no markdown or explanation:\n"
                        '[{"id": 0, "score": 5, "reason": "brief reason"}, ...]'
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 4000,
            "thinking": {"type": "disabled"},
        }

        headers = {
            "Authorization": f"Bearer {zen_api_key}",
            "Content-Type": "application/json",
        }

        try:
            r = requests.post(ZEN_API_URL, json=payload, headers=headers, timeout=120)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"].strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            results = json.loads(content)
            for result in results:
                idx = result.get("id", 0)
                if 0 <= idx < len(batch):
                    batch[idx].score = result.get("score", 5)
        except Exception as e:
            print(f"[notify] Zen API scoring error: {e}")
            for job in batch:
                job.score = 5

    return jobs


def get_user_keywords(db: Session) -> list[str]:
    """Query user_configs table, flatten all user keywords, dedup, return sorted list."""
    configs = db.query(UserConfig).filter(UserConfig.keywords.isnot(None)).all()
    all_kw = set()
    for c in configs:
        for kw in (c.keywords or []):
            if kw and kw.strip():
                all_kw.add(kw.lower().strip())

    if not all_kw:
        all_kw = {
            "data scientist", "machine learning", "ml engineer", "ai engineer",
            "data engineer", "software engineer", "python developer",
            "engineer", "scientist", "data", "ai", "ml", "developer", "analyst",
        }

    keywords = sorted(all_kw)
    print(f"[scrape] Dynamic keywords ({len(keywords)}): {keywords}")
    return keywords


def run_global_scrape(db: Session) -> int:
    """Fetch ALL jobs from all companies (no keyword filter) and upsert into scrape_cache.

    Returns the number of new/updated jobs.
    """
    from src.scrapers.career_pages import run_career_page_scrapers
    from src.scrapers.linkedin import LinkedInScraper
    from src.scrapers.amazon import AmazonScraper
    from src.scrapers.workday import WorkdayScraper
    from src.scrapers.workday import fetch_workday_descriptions
    from src.scrapers.zepto import fetch_zepto_descriptions
    from src.scrapers.intuit import fetch_intuit_descriptions
    from src.scrapers.microsoft import fetch_microsoft_descriptions
    from src.config import COMPANIES

    broad_keywords = get_user_keywords(db)

    all_company_configs = COMPANIES

    linkedin = LinkedInScraper(all_company_configs, broad_keywords)
    amazon = AmazonScraper(all_company_configs, broad_keywords)
    workday = WorkdayScraper(all_company_configs, broad_keywords)

    print("[global-scrape] LinkedIn...")
    linkedin_jobs = linkedin.run()
    print(f"[global-scrape] LinkedIn: {len(linkedin_jobs)} jobs")

    print("[global-scrape] Amazon...")
    amazon_jobs = amazon.run()
    print(f"[global-scrape] Amazon: {len(amazon_jobs)} jobs")

    print("[global-scrape] Workday...")
    workday_jobs = workday.run()
    print(f"[global-scrape] Workday: {len(workday_jobs)} jobs")

    print("[global-scrape] Career pages...")
    career_jobs = run_career_page_scrapers(all_company_configs, broad_keywords)
    print(f"[global-scrape] Career pages: {len(career_jobs)} jobs")

    all_jobs = linkedin_jobs + amazon_jobs + workday_jobs + career_jobs
    print(f"[global-scrape] Total raw: {len(all_jobs)}")

    empty_urls = sum(1 for j in all_jobs if not j.url or not j.url.strip())
    if empty_urls:
        print(f"[global-scrape] Skipping {empty_urls} jobs with empty URLs")

    career_with_desc = [j for j in all_jobs if j.source != "linkedin"]
    if career_with_desc:
        try:
            fetch_workday_descriptions(career_with_desc)
        except Exception as e:
            print(f"[global-scrape] Workday desc error: {e}")
        try:
            fetch_zepto_descriptions(career_with_desc)
        except Exception as e:
            print(f"[global-scrape] Zepto desc error: {e}")
        try:
            fetch_intuit_descriptions(career_with_desc)
        except Exception as e:
            print(f"[global-scrape] Intuit desc error: {e}")
        try:
            fetch_microsoft_descriptions(career_with_desc)
        except Exception as e:
            print(f"[global-scrape] Microsoft desc error: {e}")

    new_count = 0
    seen_urls = set()
    today = __import__("datetime").datetime.utcnow().strftime("%Y-%m-%d")
    for job in all_jobs:
        if not job.url or not job.url.strip():
            continue
        if job.url in seen_urls:
            continue
        seen_urls.add(job.url)

        normalized_date = _normalize_date(job.posted_date) if job.posted_date else ""
        if not normalized_date:
            normalized_date = today

        existing = db.query(ScrapeCache).filter(ScrapeCache.url == job.url).first()
        if existing:
            existing.title = job.title
            existing.location = job.location or ""
            existing.posted_date = normalized_date
            existing.description = job.description or ""
            existing.last_updated = __import__("datetime").datetime.utcnow()
        else:
            cache_entry = ScrapeCache(
                url=job.url,
                company=job.company,
                title=job.title,
                location=job.location or "",
                posted_date=normalized_date,
                source=job.source,
                description=job.description or "",
            )
            db.add(cache_entry)
            new_count += 1

    db.commit()
    print(f"[global-scrape] New jobs cached: {new_count}")
    return new_count


def _is_india(location: str) -> bool:
    if not location:
        return True
    l = location.lower()
    if "india" in l:
        return True
    india_cities = {
        "bangalore", "bengaluru", "mumbai", "pune", "hyderabad",
        "chennai", "delhi", "gurgaon", "gurugram", "noida", "kolkata",
        "ahmedabad", "kochi", "indore", "jaipur", "chandigarh",
        "trivandrum", "thiruvananthapuram", "coimbatore", "lucknow",
    }
    return any(city in l for city in india_cities)


EXCLUDE_KEYWORDS = [
    "ios", "android", "frontend", "front-end", "backend",
    "full stack", "fullstack", "devops", "sre", "site reliability",
    "network engineer", "security engineer", "qa engineer",
    "test engineer", "ux designer", "product designer",
    "hr", "recruiter", "talent", "marketing", "sales",
]


def _is_relevant(title: str, keywords: list[str]) -> bool:
    t = title.lower()
    for kw in EXCLUDE_KEYWORDS:
        if kw in t:
            return False
    for kw in keywords:
        if kw.lower() in t:
            return True
    return False


def _normalize_date(raw: str) -> str:
    """Convert any relative date format to ISO YYYY-MM-DD. Returns '' if unparseable."""
    if not raw or not raw.strip():
        return ""
    raw = raw.strip()
    from datetime import datetime, timedelta

    # Already ISO
    if len(raw) >= 10 and raw[4] == "-" and raw[7] == "-":
        return raw[:10]

    now = datetime.utcnow()
    lower = raw.lower()

    # Relative: "Posted X Days Ago", "X days ago", "X+ days ago"
    import re
    m = re.search(r"(\d+)\+?\s*days?\s*ago", lower)
    if m:
        days = int(m.group(1))
        return (now - timedelta(days=days)).strftime("%Y-%m-%d")

    # "Posted Today" / "Today"
    if "today" in lower:
        return now.strftime("%Y-%m-%d")

    # "Posted Yesterday" / "Yesterday"
    if "yesterday" in lower:
        return (now - timedelta(days=1)).strftime("%Y-%m-%d")

    # "X weeks ago"
    m = re.search(r"(\d+)\s*weeks?\s*ago", lower)
    if m:
        days = int(m.group(1)) * 7
        return (now - timedelta(days=days)).strftime("%Y-%m-%d")

    # "X months ago"
    m = re.search(r"(\d+)\s*months?\s*ago", lower)
    if m:
        days = int(m.group(1)) * 30
        return (now - timedelta(days=days)).strftime("%Y-%m-%d")

    # "Posted 30+ Days Ago" — treat as 30 days
    if "30+" in raw and "day" in lower:
        return (now - timedelta(days=30)).strftime("%Y-%m-%d")

    # "Month Day, Year" format: "June 15, 2026"
    from datetime import datetime as dt
    months = [
        "january", "february", "march", "april", "may", "june",
        "july", "august", "september", "october", "november", "december",
    ]
    for i, month_name in enumerate(months, 1):
        pattern = rf"{month_name}\s+(\d{{1,2}}),\s*(\d{{4}})"
        m = re.search(pattern, lower)
        if m:
            day = int(m.group(1))
            year = int(m.group(2))
            return f"{year:04d}-{i:02d}-{day:02d}"

    return ""


def _is_within_days(date_str: str, max_days: int) -> bool:
    if not date_str:
        return False
    from datetime import datetime, timedelta
    try:
        posted = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return posted >= datetime.utcnow() - timedelta(days=max_days)
    except Exception:
        return False


async def notify_user(db: Session, user: User, config: UserConfig) -> int:
    """Pull from scrape_cache for user's companies + keywords, dedup against history,
    classify with resume, send to Telegram. Returns number of jobs notified."""
    from backend.admin.notifier import send_user_notification

    user_companies = set(config.companies or [])
    user_keywords = config.keywords or []

    cached_jobs = db.query(ScrapeCache).all()

    filtered = []
    for job in cached_jobs:
        if job.company not in user_companies:
            continue
        if not _is_relevant(job.title, user_keywords):
            continue
        if not _is_within_days(job.posted_date, config.max_days):
            continue
        if not _is_india(job.location):
            continue
        already_sent = db.query(JobHistory).filter(
            JobHistory.user_id == user.id,
            JobHistory.job_url == job.url,
        ).first()
        if already_sent:
            continue
        filtered.append(job)

    if not filtered:
        print(f"[notify] User {user.email}: no new relevant jobs")
        return 0

    job_objects = [
        Job(
            company=j.company,
            title=j.title,
            location=j.location,
            url=j.url,
            posted_date=j.posted_date,
            source=j.source,
            description=j.description,
        )
        for j in filtered
    ]

    zen_key = config.optional_zen_api_key or os.getenv("ZEN_API_KEY", "")
    if config.resume_text and zen_key:
        career_objs = [j for j in job_objects if j.source != "linkedin"]
        linkedin_objs = [j for j in job_objects if j.source == "linkedin"]
        try:
            if career_objs:
                career_objs = _score_with_resume(career_objs, config.resume_text, zen_key)
            job_objects = career_objs + linkedin_objs
        except Exception as e:
            print(f"[notify] Classifier error for {user.email}: {e}")

    sent_jobs = await send_user_notification(
        bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        chat_id=config.telegram_chat_id,
        jobs=job_objects,
        user_name=user.name,
    )

    for j in sent_jobs:
        history = JobHistory(
            user_id=user.id,
            job_url=j.url,
            job_title=j.title,
            company=j.company,
            score=int(j.score) if j.score else 0,
            location=j.location,
        )
        db.add(history)
    db.commit()

    print(f"[notify] User {user.email}: sent {len(sent_jobs)}/{len(job_objects)} jobs")
    return len(sent_jobs)


async def notify_all_users_for_hour(db: Session, hour: int) -> dict:
    """Notify all users whose notify_hour_1 or notify_hour_2 matches `hour` (UTC).

    This is called by the /api/notify endpoint, which is triggered by
    cron-job.org every hour at :15.

    Returns a summary dict.
    """
    users = db.query(User).filter(User.is_active == True).all()
    users_checked = 0
    users_notified = 0
    total_jobs_sent = 0

    for user in users:
        config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
        if not config or not config.telegram_chat_id:
            continue

        is_hour_1 = config.notify_hour_1 == hour
        is_hour_2 = config.frequency == 2 and config.notify_hour_2 == hour
        if not (is_hour_1 or is_hour_2):
            continue

        users_checked += 1
        print(f"[notify] Notifying user {user.email} at hour {hour} UTC")
        try:
            sent = await notify_user(db, user, config)
            if sent > 0:
                users_notified += 1
                total_jobs_sent += sent
        except Exception as e:
            print(f"[notify] Error notifying user {user.email}: {e}")

    return {
        "users_checked": users_checked,
        "users_notified": users_notified,
        "total_jobs_sent": total_jobs_sent,
    }