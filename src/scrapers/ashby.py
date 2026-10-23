import requests
from src.scrapers.base import BaseScraper, Job, title_matches


ASHBY_MAP = {
    "Sarvam AI": "sarvam",
}


class AshbyScraper(BaseScraper):
    API_BASE = "https://api.ashbyhq.com/posting-api/job-board/{slug}"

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
            slug = ASHBY_MAP.get(company["name"])
            if not slug:
                continue
            name = company["name"]
            url = self.API_BASE.format(slug=slug)
            try:
                resp = self._session.get(url, params={"includeCompensation": "true"}, timeout=15)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                for item in data.get("jobs", []):
                    title = item.get("title", "")
                    if not title or not item.get("isListed", True):
                        continue
                    match = any(title_matches(title, kw) for kw in self.keywords)
                    if not match:
                        continue
                    location = self._extract_location(item)
                    posted_date = item.get("publishedAt", "")[:10]
                    job_id = item.get("id", "")
                    job_url = item.get("jobUrl", "") or f"https://jobs.ashbyhq.com/{slug}/{job_id}"
                    key = f"{name}|{title}|{job_url}"
                    if key in seen:
                        continue
                    seen.add(key)
                    all_jobs.append(Job(
                        company=name, title=title, location=location,
                        url=job_url, posted_date=posted_date,
                        source=f"{name.lower().replace(' ', '_')}_careers",
                        description=item.get("descriptionPlain", "") or "",
                    ))
            except Exception as e:
                print(f"    Error fetching {name}: {e}")
        return all_jobs

    def _extract_location(self, item: dict) -> str:
        loc = item.get("location", "") or ""
        address = item.get("address", {})
        postal = address.get("postalAddress", {})
        city = postal.get("addressLocality", "")
        country = postal.get("addressCountry", "")
        parts = [p for p in [city, country] if p]
        if parts:
            return ", ".join(parts)
        return loc or "India"

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
