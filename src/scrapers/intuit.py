import json
import re
from playwright.sync_api import sync_playwright

from src.scrapers.base import BaseScraper, Job, clean_html, title_matches


INTUIT_BASE = "https://jobs.intuit.com"


class IntuitScraper(BaseScraper):

    def run(self) -> list[Job]:
        if not any(c["name"] == "Intuit" for c in self.companies):
            return []
        all_jobs: list[Job] = []
        seen: set[str] = set()
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                viewport={"width": 1280, "height": 800},
            )
            try:
                for keyword in self.keywords:
                    print(f"  Searching '{keyword.replace('+', ' ')}'...")
                    try:
                        page.goto(
                            f"{INTUIT_BASE}/search-jobs?k={keyword}&loc=India",
                            timeout=15000,
                            wait_until="domcontentloaded",
                        )
                        page.wait_for_timeout(2000)
                        jobs = self._parse_all_pages(page, keyword, seen)
                        all_jobs.extend(jobs)
                        print(f"    Found {len(jobs)} jobs")
                    except Exception as e:
                        print(f"    Error: {e}")
            finally:
                browser.close()
        return all_jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []

    def _parse_all_pages(self, page, keyword: str, seen: set[str]) -> list[Job]:
        jobs: list[Job] = []
        total_pages = 1
        current = 1
        max_pages = 5

        total_text = page.inner_text("nav.pagination") or ""
        m = re.search(r"of\s+(\d+)", total_text)
        if m:
            total_pages = int(m.group(1))

        while current <= min(total_pages, max_pages):
            if current > 1:
                next_link = page.query_selector("a.next:not(.disabled)")
                if not next_link:
                    break
                try:
                    next_link.click(timeout=5000)
                    page.wait_for_timeout(1500)
                except Exception:
                    break

            items = page.query_selector_all("ul.search-list > li")
            for item in items:
                try:
                    job = self._parse_listing(item)
                except Exception:
                    continue
                if not job:
                    continue
                if not title_matches(job.title, keyword):
                    continue
                key = f"Intuit|{job.title}|{job.url}"
                if key in seen:
                    continue
                seen.add(key)
                jobs.append(job)

            current += 1

        return jobs

    def _parse_listing(self, item) -> Job | None:
        link = item.query_selector("a[href*='/job/']")
        if not link:
            return None
        title_el = link.query_selector("h2")
        if not title_el:
            return None
        title = title_el.inner_text().strip()
        href = link.get_attribute("href") or ""
        job_url = href.split("?")[0]
        job_url = f"{INTUIT_BASE}{job_url}" if job_url.startswith("/") else job_url
        loc_el = item.query_selector("span.job-location")
        location = loc_el.inner_text().strip() if loc_el else ""
        if not location:
            location = "India"
        return Job(
            company="Intuit",
            title=title,
            location=location,
            url=job_url,
            posted_date="",
            source="intuit_careers",
            description="",
        )


def fetch_intuit_descriptions(jobs: list[Job]) -> None:
    intuit_jobs = [j for j in jobs if j.company == "Intuit" and not j.description]
    if not intuit_jobs:
        return
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 800},
        )
        try:
            for job in intuit_jobs:
                try:
                    page.goto(job.url, timeout=15000, wait_until="domcontentloaded")
                    page.wait_for_timeout(1500)

                    ldjson = page.evaluate("""() => {
                        const s = document.querySelector('script[type="application/ld+json"]');
                        return s ? s.textContent : null;
                    }""")
                    if ldjson:
                        data = json.loads(ldjson)
                        desc = data.get("description", "")
                        if desc:
                            job.description = clean_html(desc)
                            continue

                    text = page.inner_text("body")
                    lines = [l.strip() for l in text.split("\n") if l.strip()]
                    desc_lines = []
                    capture = False
                    for line in lines:
                        lower = line.lower()
                        if any(kw in lower for kw in ("job overview", "responsibilities", "qualifications")):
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
            browser.close()
