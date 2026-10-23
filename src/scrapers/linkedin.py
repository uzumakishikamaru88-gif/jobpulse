import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from src.scrapers.base import BaseScraper, Job, _keyword_parts
from src.utils import normalize_company_name


class LinkedInScraper(BaseScraper):
    GUEST_API = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

    def __init__(self, companies: list[dict], keywords: list[str]):
        super().__init__(companies, keywords)
        self._company_names: dict[str, str] = {}
        for c in companies:
            normalized = normalize_company_name(c["name"])
            self._company_names[normalized] = c["name"]
            for alias in c.get("linkedin_names", []):
                alias_norm = normalize_company_name(alias)
                self._company_names[alias_norm] = c["name"]

    def _match_company(self, raw_name: str) -> str | None:
        n = normalize_company_name(raw_name)
        if n in self._company_names:
            return self._company_names[n]
        for alias, display in self._company_names.items():
            if alias in n or n in alias:
                return display
        return None

    def _parse_card(self, html: str) -> dict | None:
        id_m = re.search(r'data-entity-urn="urn:li:jobPosting:(\d+)"', html)
        if not id_m:
            return None
        job_id = id_m.group(1)

        title_m = re.search(r'<span class="sr-only">\s*([^<]+?)\s*</span>', html)
        title = title_m.group(1).strip() if title_m else ""
        if not title:
            return None

        company_m = re.search(
            r'data-tracking-control-name="public_jobs_jserp-result_job-search-card-subtitle"[^>]*>\s*([^<]+?)\s*<',
            html
        )
        company_raw = company_m.group(1).strip() if company_m else ""
        company_display = self._match_company(company_raw)
        if not company_display:
            return None

        loc_m = re.search(
            r'class="[^"]*job-search-card__location[^"]*"[^>]*>\s*([^<]+?)\s*<',
            html
        )
        location = loc_m.group(1).strip() if loc_m else "India"

        time_m = re.search(r'<time[^>]*datetime="([^"]*)"', html)
        posted_date = time_m.group(1).strip() if time_m else ""

        return {
            "id": job_id,
            "title": title,
            "company": company_display,
            "location": location,
            "posted_date": posted_date,
        }

    def _fetch_company(self, keyword: str, company_name: str) -> list[Job]:
        jobs: list[Job] = []
        seen_ids: set[str] = set()
        parts = _keyword_parts(keyword)

        for part in parts:
            query = part.replace(" ", "+")
            encoded_company = company_name.replace(" ", "+")
            params = f"?keywords={query}+{encoded_company}&location=India&start=0"

            try:
                r = requests.get(self.GUEST_API + params, timeout=15,
                    headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"})
                if r.status_code != 200:
                    continue

                cards = re.split(r'<li[^>]*>', r.text)[1:]
                for card_html in cards:
                    parsed = self._parse_card(card_html)
                    if not parsed or parsed["id"] in seen_ids:
                        continue
                    seen_ids.add(parsed["id"])
                    job_url = f"https://www.linkedin.com/jobs/view/{parsed['id']}/"
                    jobs.append(Job(
                        parsed["company"],
                        parsed["title"],
                        parsed["location"],
                        job_url,
                        parsed.get("posted_date", ""),
                        "linkedin",
                    ))
            except:
                pass

        return jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        seen_ids: set[str] = set()

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {
                executor.submit(self._fetch_company, keyword, c["name"]): c["name"]
                for c in self.companies
            }
            for future in as_completed(futures):
                company_jobs = future.result()
                for j in company_jobs:
                    if j.url not in seen_ids:
                        seen_ids.add(j.url)
                        jobs.append(j)

        return jobs
