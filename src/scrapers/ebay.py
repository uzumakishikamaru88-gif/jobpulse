import re, json, requests
from urllib.parse import urljoin
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


EBAY_INDIA_URL = "https://jobs.ebayinc.com/us/en/jobs-in-india"


class EbayScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def run(self) -> list[Job]:
        if not any(c["name"] == "eBay" for c in self.companies):
            return []
        all_jobs: list[Job] = []
        seen: set[str] = set()
        page = 0
        while True:
            url = EBAY_INDIA_URL
            if page > 0:
                url = f"{EBAY_INDIA_URL}?from={page * 10}&s={page + 1}"
            try:
                resp = self._session.get(url, timeout=15)
                if resp.status_code != 200:
                    break
                jobs = self._parse_ddo(resp.text)
                if not jobs:
                    break
                for item in jobs:
                    title = item.get("title", "")
                    if not title:
                        continue
                    match = any(title_matches(title, kw) for kw in self.keywords)
                    if not match:
                        continue
                    country = (item.get("country") or "").strip().lower()
                    if country not in ("", "india"):
                        continue
                    location = item.get("location") or item.get("cityStateCountry") or "India"
                    job_id = item.get("jobId", "")
                    if job_id:
                        job_url = f"https://jobs.ebayinc.com/us/en/job/{job_id}"
                    else:
                        job_url = ""
                    posted_date = (item.get("postedDate") or "")[:10]
                    key = f"eBay|{title}|{job_url}"
                    if key in seen:
                        continue
                    seen.add(key)
                    all_jobs.append(Job(
                        company="eBay", title=title, location=location,
                        url=job_url, posted_date=posted_date,
                        source="ebay_careers",
                        description=self._fetch_description(job_url),
                    ))
                page += 1
            except Exception as e:
                print(f"    Error fetching eBay page {page}: {e}")
                break
        return all_jobs

    def _parse_ddo(self, html: str) -> list[dict]:
        match = re.search(r"phApp\.ddo\s*=\s*({.*?});", html, re.DOTALL)
        if not match:
            return []
        ddo = json.loads(match.group(1))
        return ddo.get("eagerLoadRefineSearch", {}).get("data", {}).get("jobs", [])

    def _fetch_description(self, job_url: str) -> str:
        if not job_url:
            return ""
        try:
            resp = self._session.get(job_url, timeout=15)
            if resp.status_code != 200:
                return ""
            m = re.search(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', resp.text, re.DOTALL)
            if not m:
                return ""
            ld = json.loads(m.group(1))
            return clean_html(ld.get("description", ""))
        except Exception:
            return ""

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
