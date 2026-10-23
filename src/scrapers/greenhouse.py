import requests
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


GREENHOUSE_MAP = {
    "Groww": "groww",
    "Uber Freight": "uberfreight",
}


class GreenhouseScraper(BaseScraper):
    API_BASE = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def run(self) -> list[Job]:
        all_jobs: list[Job] = []
        seen: set[str] = set()
        for company in self.companies:
            token = GREENHOUSE_MAP.get(company["name"])
            if not token:
                continue
            name = company["name"]
            url = self.API_BASE.format(token=token)
            try:
                resp = self._session.get(url, params={"content": "true"}, timeout=15)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                for item in data.get("jobs", []):
                    title = item.get("title", "")
                    if not title:
                        continue
                    match = any(title_matches(title, kw) for kw in self.keywords)
                    if not match:
                        continue
                    location = item.get("location", {}).get("name", "") or "India"
                    job_url = item.get("absolute_url", "")
                    posted_date = item.get("first_published", "")[:10] or item.get("updated_at", "")[:10]
                    key = f"{name}|{title}|{job_url}"
                    if key in seen:
                        continue
                    seen.add(key)
                    all_jobs.append(Job(
                        company=name, title=title, location=location,
                        url=job_url, posted_date=posted_date,
                        source=f"{name.lower().replace(' ', '')}_careers",
                        description=clean_html(item.get("content", "")),
                    ))
            except Exception as e:
                print(f"    Error fetching {name}: {e}")
        return all_jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
