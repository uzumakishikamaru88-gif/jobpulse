import requests
from src.scrapers.base import BaseScraper, Job

API_BASE = "https://apply.careers.microsoft.com/api/pcsx/search"


class MicrosoftScraper(BaseScraper):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        query = keyword.replace("+", " ")
        start = 0
        seen: set[str] = set()

        while True:
            try:
                r = self._session.get(API_BASE, params={
                    "domain": "microsoft.com",
                    "query": query,
                    "location": "India",
                    "start": start,
                }, timeout=15)
                if r.status_code != 200:
                    break
                data = r.json()
                positions = data.get("data", {}).get("positions", [])
                if not positions:
                    break
                for pos in positions:
                    title = pos.get("name", "")
                    job_id = pos.get("id", "")
                    locs = pos.get("locations", "India")
                    if isinstance(locs, list):
                        locs = ", ".join(locs)
                    raw_ts = pos.get("postedTs", "")
                    if isinstance(raw_ts, int) and raw_ts:
                        from datetime import datetime
                        posted = datetime.fromtimestamp(raw_ts).strftime("%Y-%m-%d")
                    else:
                        posted = pos.get("postingDate", "")
                        if posted:
                            posted = posted[:10]
                    rel_url = pos.get("positionUrl", f"/careers/job/{job_id}")
                    job_url = f"https://apply.careers.microsoft.com{rel_url}"
                    key = f"Microsoft|{title}|{job_url}"
                    if key in seen:
                        continue
                    seen.add(key)
                    jobs.append(Job(
                        company="Microsoft",
                        title=title,
                        location=locs,
                        url=job_url,
                        posted_date=posted,
                        source="microsoft_careers",
                        description="",
                    ))
                count = data.get("data", {}).get("count", 0)
                if start + len(positions) >= count:
                    break
                start += len(positions)
            except Exception as e:
                print(f"    Microsoft API error: {e}")
                break

        return jobs

    def run(self) -> list[Job]:
        if not any(c["name"] == "Microsoft" for c in self.companies):
            return []
        return super().run()


def fetch_microsoft_descriptions(jobs: list[Job]) -> None:
    ms_jobs = [j for j in jobs if j.company == "Microsoft" and not j.description]
    if not ms_jobs:
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 800},
        )
        try:
            for job in ms_jobs:
                try:
                    page.goto(job.url, timeout=15000, wait_until="domcontentloaded")
                    page.wait_for_timeout(2000)
                    text = page.evaluate("""() => {
                        const el = document.getElementById('job-description-container');
                        return el ? el.innerText : '';
                    }""")
                    if text:
                        job.description = text
                except Exception:
                    continue
        finally:
            browser.close()
