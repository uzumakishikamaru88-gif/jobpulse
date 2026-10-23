"""Standalone script: scrape all companies (keyword-agnostic) → Supabase cache.

Runs on GitHub Actions every 6 hours. Self-contained — no backend/ imports.
Writes results to the scrape_cache table in Supabase (PostgreSQL).
"""
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlalchemy
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker


DB_URL = os.getenv("DATABASE_URL", "")
if not DB_URL:
    print("[fatal] DATABASE_URL not set")
    sys.exit(1)

DB_URL = DB_URL.replace("postgresql://", "postgresql+psycopg://")
if "?" not in DB_URL:
    DB_URL += "?sslmode=require"

engine = create_engine(DB_URL, pool_pre_ping=True, pool_size=3, connect_args={"connect_timeout": 10})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


class ScrapeCache(Base):
    __tablename__ = "scrape_cache"
    id = Column(Integer, primary_key=True)
    url = Column(String, unique=True, nullable=False)
    company = Column(String, nullable=False)
    title = Column(String, nullable=False)
    location = Column(String, default="")
    posted_date = Column(String, default="")
    source = Column(String, default="")
    description = Column(Text, default="")
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db(retries=5, delay=5):
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(engine)
            print(f"[db] Tables ready (attempt {attempt})")
            return
        except Exception as e:
            print(f"[db] Attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                import time
                time.sleep(delay)
    raise RuntimeError("Could not initialize database")


def get_user_keywords(db):
    """Query user_configs table, flatten all user keywords, dedup, return sorted list."""
    from sqlalchemy import text
    result = db.execute(text(
        "SELECT keywords FROM user_configs "
        "WHERE keywords IS NOT NULL AND jsonb_array_length(keywords) > 0"
    ))
    all_kw = set()
    for row in result:
        for kw in (row[0] or []):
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


def _normalize_date(raw: str) -> str:
    """Convert any relative date format to ISO YYYY-MM-DD. Returns '' if unparseable."""
    if not raw or not raw.strip():
        return ""
    raw = raw.strip()
    from datetime import datetime, timedelta

    if len(raw) >= 10 and raw[4] == "-" and raw[7] == "-":
        return raw[:10]

    now = datetime.utcnow()
    lower = raw.lower()
    import re

    m = re.search(r"(\d+)\+?\s*days?\s*ago", lower)
    if m:
        return (now - timedelta(days=int(m.group(1)))).strftime("%Y-%m-%d")
    if "today" in lower:
        return now.strftime("%Y-%m-%d")
    if "yesterday" in lower:
        return (now - timedelta(days=1)).strftime("%Y-%m-%d")
    m = re.search(r"(\d+)\s*weeks?\s*ago", lower)
    if m:
        return (now - timedelta(days=int(m.group(1)) * 7)).strftime("%Y-%m-%d")
    m = re.search(r"(\d+)\s*months?\s*ago", lower)
    if m:
        return (now - timedelta(days=int(m.group(1)) * 30)).strftime("%Y-%m-%d")
    if "30+" in raw and "day" in lower:
        return (now - timedelta(days=30)).strftime("%Y-%m-%d")

    months = ["january", "february", "march", "april", "may", "june",
              "july", "august", "september", "october", "november", "december"]
    for i, mn in enumerate(months, 1):
        m = re.search(rf"{mn}\s+(\d{{1,2}}),\s*(\d{{4}})", lower)
        if m:
            return f"{int(m.group(2)):04d}-{i:02d}-{int(m.group(1)):02d}"
    return ""


def run_scrape(keywords: list[str]):
    from src.scrapers.career_pages import run_career_page_scrapers
    from src.scrapers.linkedin import LinkedInScraper
    from src.scrapers.amazon import AmazonScraper
    from src.scrapers.workday import WorkdayScraper
    from src.scrapers.workday import fetch_workday_descriptions
    from src.scrapers.zepto import fetch_zepto_descriptions
    from src.scrapers.intuit import fetch_intuit_descriptions
    from src.scrapers.microsoft import fetch_microsoft_descriptions
    from src.config import COMPANIES

    broad_keywords = keywords

    all_configs = COMPANIES

    print("[scrape] LinkedIn...")
    linkedin_jobs = LinkedInScraper(all_configs, broad_keywords).run()
    print(f"[scrape] LinkedIn: {len(linkedin_jobs)} jobs")

    print("[scrape] Amazon...")
    amazon_jobs = AmazonScraper(all_configs, broad_keywords).run()
    print(f"[scrape] Amazon: {len(amazon_jobs)} jobs")

    print("[scrape] Workday...")
    workday_jobs = WorkdayScraper(all_configs, broad_keywords).run()
    print(f"[scrape] Workday: {len(workday_jobs)} jobs")

    print("[scrape] Career pages...")
    career_jobs = run_career_page_scrapers(all_configs, broad_keywords)
    print(f"[scrape] Career pages: {len(career_jobs)} jobs")

    all_jobs = linkedin_jobs + amazon_jobs + workday_jobs + career_jobs
    print(f"[scrape] Total raw jobs: {len(all_jobs)}")

    seen_urls = set()
    unique_jobs = []
    for job in all_jobs:
        if not job.url or not job.url.strip():
            continue
        if job.url in seen_urls:
            continue
        seen_urls.add(job.url)
        unique_jobs.append(job)

    print(f"[scrape] Unique jobs (non-empty URL): {len(unique_jobs)}")

    career_with_desc = [j for j in unique_jobs if j.source != "linkedin"]
    if career_with_desc:
        try:
            fetch_workday_descriptions(career_with_desc)
        except Exception as e:
            print(f"[scrape] Workday desc fetch error: {e}")
        try:
            fetch_zepto_descriptions(career_with_desc)
        except Exception as e:
            print(f"[scrape] Zepto desc fetch error: {e}")
        try:
            fetch_intuit_descriptions(career_with_desc)
        except Exception as e:
            print(f"[scrape] Intuit desc fetch error: {e}")
        try:
            fetch_microsoft_descriptions(career_with_desc)
        except Exception as e:
            print(f"[scrape] Microsoft desc fetch error: {e}")

    db = SessionLocal()
    new_count = 0
    today = datetime.utcnow().strftime("%Y-%m-%d")
    try:
        for job in unique_jobs:
            normalized_date = _normalize_date(job.posted_date) if job.posted_date else ""
            if not normalized_date:
                normalized_date = today

            existing = db.query(ScrapeCache).filter(ScrapeCache.url == job.url).first()
            if existing:
                existing.title = job.title
                existing.location = job.location or ""
                existing.posted_date = normalized_date
                existing.description = job.description or ""
                existing.last_updated = datetime.utcnow()
            else:
                db.add(ScrapeCache(
                    url=job.url,
                    company=job.company,
                    title=job.title,
                    location=job.location or "",
                    posted_date=normalized_date,
                    source=job.source,
                    description=job.description or "",
                ))
                new_count += 1
        db.commit()
    finally:
        db.close()

    print(f"[scrape] New jobs cached: {new_count}")
    return new_count


if __name__ == "__main__":
    print("[scrape] Initializing database...")
    init_db()
    db = SessionLocal()
    keywords = get_user_keywords(db)
    db.close()
    print("[scrape] Starting scrape cycle...")
    count = run_scrape(keywords)
    print(f"[scrape] Complete — {count} new jobs cached")