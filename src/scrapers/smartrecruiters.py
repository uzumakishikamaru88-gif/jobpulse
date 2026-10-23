import requests
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


COUNTRY_MAP = {
    "in": "India", "us": "United States", "gb": "United Kingdom",
    "de": "Germany", "sg": "Singapore", "ae": "UAE",
    "au": "Australia", "ca": "Canada", "nl": "Netherlands",
}

SMARTRECRUITERS_MAP = {
    "Freshworks": "Freshworks",
}


class SmartRecruitersScraper(BaseScraper):
    API_BASE = "https://api.smartrecruiters.com/v1/companies/{slug}/postings"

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
            slug = SMARTRECRUITERS_MAP.get(company["name"])
            if not slug:
                continue
            name = company["name"]
            url = self.API_BASE.format(slug=slug)
            try:
                resp = self._session.get(url, timeout=15)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                for item in data.get("content", []):
                    title = item.get("name", "")
                    if not title:
                        continue
                    match = any(title_matches(title, kw) for kw in self.keywords)
                    if not match:
                        continue
                    key = f"{name}|{title}"
                    if key in seen:
                        continue
                    seen.add(key)
                    location_obj = item.get("location", {}) or {}
                    city = location_obj.get("city", "")
                    country_code = (location_obj.get("country") or "").lower()
                    country_name = COUNTRY_MAP.get(country_code, "" if country_code else "")
                    location_parts = [p for p in [city, country_name] if p]
                    location = ", ".join(location_parts)
                    if not location:
                        location = "India"
                    job_url = item.get("url") or ""
                    posted_date = item.get("publicationDate", "")[:10]
                    description = self._fetch_description(slug, item.get("id"))
                    all_jobs.append(Job(
                        company=name, title=title, location=location,
                        url=job_url, posted_date=posted_date,
                        source=f"{name.lower().replace(' ', '')}_careers",
                        description=description,
                    ))
            except Exception as e:
                print(f"    Error fetching {name}: {e}")
        return all_jobs

    def _fetch_description(self, slug: str, job_id: str) -> str:
        if not job_id:
            return ""
        try:
            resp = self._session.get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings/{job_id}", timeout=15)
            if resp.status_code != 200:
                return ""
            detail = resp.json()
            sections = detail.get("jobAd", {}).get("sections", {})
            if not isinstance(sections, dict):
                return ""
            parts = []
            for key, section in sections.items():
                if isinstance(section, dict) and section.get("text"):
                    parts.append(section["text"])
            return clean_html("\n\n".join(parts))
        except Exception:
            return ""

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
