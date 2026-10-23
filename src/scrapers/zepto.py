import json
import re
from datetime import datetime, timedelta
from playwright.async_api import async_playwright
from src.scrapers.base import BaseScraper, Job, clean_html, title_matches


ZEPTO_MAIN = "https://www.zeptonow.com/careers"


class ZeptoScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._today = datetime.utcnow()

    def run(self) -> list[Job]:
        if not any(c["name"] == "Zepto" for c in self.companies):
            return []
        all_jobs: list[Job] = []
        seen: set[str] = set()
        import asyncio
        return asyncio.run(self._scrape(seen))

    async def _scrape(self, seen: set[str]) -> list[Job]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                viewport={"width": 1280, "height": 800},
            )
            try:
                await page.goto(ZEPTO_MAIN, timeout=30000, wait_until="domcontentloaded")
                target = None
                for _ in range(20):
                    for f in page.frames:
                        if "appcareer" in f.url:
                            target = f
                            break
                    if target:
                        break
                    await page.wait_for_timeout(1000)
                if not target:
                    print("    Zepto iframe not found")
                    return []
                await target.wait_for_timeout(3000)
                text = await target.inner_text("body")
                return self._parse_jobs(text, seen)
            finally:
                await browser.close()

    def _parse_jobs(self, text: str, seen: set[str]) -> list[Job]:
        jobs: list[Job] = []
        sections = text.split("View Details")
        for section in sections:
            section = section.strip()
            if not section or len(section) < 10:
                continue
            lines = [l.strip() for l in section.split("\n") if l.strip()]
            title = ""
            job_id = ""
            posted_raw = ""
            location = ""
            for j, line in enumerate(lines):
                if line.startswith("ID "):
                    job_id = line[3:]
                    if j > 0:
                        title = lines[j - 1]
                elif line.startswith("Posted"):
                    posted_raw = line
            if not title and not job_id:
                continue
            locs = [l for l in lines if l in ("Bengaluru", "Coimbatore", "Chennai", "Ahmedabad", "Mumbai", "Delhi", "Pune", "Hyderabad", "Gurgaon", "Kolkata", "Noida", "India")]
            if locs:
                location = locs[0]
            match = any(title_matches(title, kw) for kw in self.keywords)
            if not match:
                continue
            posted_date = self._normalize_posted(posted_raw)
            job_url = f"https://appcareer.talentrecruit.com/career-page/?sortName=zepto#/position/{job_id}"
            key = f"Zepto|{title}|{job_url}"
            if key in seen:
                continue
            seen.add(key)
            jobs.append(Job(
                company="Zepto", title=title, location=location or "India",
                url=job_url, posted_date=posted_date,
                source="zepto_careers",
                description="",
            ))
        return jobs

    def _normalize_posted(self, raw: str) -> str:
        raw = raw.lower().replace("posted", "").strip()
        if "today" in raw:
            return self._today.strftime("%Y-%m-%d")
        if "yesterday" in raw:
            return (self._today - timedelta(days=1)).strftime("%Y-%m-%d")
        m = re.search(r"(\d+)\s+days?\s+ago", raw)
        if m:
            days = int(m.group(1))
            return (self._today - timedelta(days=days)).strftime("%Y-%m-%d")
        return ""

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []


async def _fetch_zepto_descriptions_async(jobs: list[Job]) -> None:
    zepto_jobs = [j for j in jobs if j.company == "Zepto" and not j.description]
    if not zepto_jobs:
        return
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 800},
        )
        try:
            for job in zepto_jobs:
                try:
                    await page.goto(job.url, timeout=30000, wait_until="domcontentloaded")
                    await page.wait_for_timeout(5000)

                    ldjson = await page.evaluate("""() => {
                        const s = document.querySelector('script[type="application/ld+json"]');
                        return s ? s.textContent : null;
                    }""")
                    if ldjson:
                        data = json.loads(ldjson)
                        desc = data.get("description", "")
                        if desc:
                            job.description = clean_html(desc)
                            continue

                    text = await page.inner_text("body")
                    lines = [l.strip() for l in text.split("\n") if l.strip()]
                    desc_lines = []
                    capture = False
                    for line in lines:
                        lower = line.lower()
                        if any(kw in lower for kw in ("about", "description", "qualifications", "responsibilities", "role", "job description")):
                            capture = True
                            desc_lines.append(line)
                        elif capture:
                            if lower.startswith("apply now") or lower.rstrip(".,!;") in ("share", "share this job"):
                                break
                            desc_lines.append(line)
                    if desc_lines:
                        job.description = "\n".join(desc_lines)
                except Exception:
                    continue
        finally:
            await browser.close()


def fetch_zepto_descriptions(jobs: list[Job]) -> None:
    import asyncio
    asyncio.run(_fetch_zepto_descriptions_async(jobs))
