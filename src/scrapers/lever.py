import re
import json
import requests
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


LEVER_COMPANIES = {
    "Meesho": "meesho",
    "JioStar": "jiostar",
    "Netomi": "netomi",
}


class LeverScraper(BaseScraper):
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
            slug = LEVER_COMPANIES.get(company["name"])
            if not slug:
                continue
            name = company["name"]
            url = f"https://jobs.lever.co/{slug}"
            try:
                resp = self._session.get(url, timeout=15)
                if resp.status_code != 200:
                    continue
                html = resp.text
                pattern = re.compile(
                    r'<a class="posting-title" href="(https://jobs\.lever\.co/[^/]+/[^"]+)"[^>]*>\s*(.*?)\s*</a>',
                    re.DOTALL,
                )
                for match in pattern.finditer(html):
                    job_url = match.group(1)
                    title_html = match.group(2)
                    raw = re.sub(r"<[^>]+>", " ", title_html).strip()
                    raw = re.sub(r"\s+", " ", raw)
                    title = re.split(r'\s*(?:On-?site|Remote|Hybrid)\s*(?:—|–|-)?', raw)[0].strip()
                    if not title:
                        continue
                    match_found = any(title_matches(title, kw) for kw in self.keywords)
                    if not match_found:
                        continue
                    key = f"{name}|{title}|{job_url}"
                    if key in seen:
                        continue
                    seen.add(key)
                    location = self._extract_location(html, job_url, title)
                    description = self._fetch_description(job_url)
                    all_jobs.append(Job(
                        company=name, title=title, location=location,
                        url=job_url, posted_date="",
                        source=f"{name.lower().replace(' ', '')}_careers",
                        description=description,
                    ))
            except Exception as e:
                print(f"    Error fetching {name}: {e}")
        return all_jobs

    def _extract_location(self, html: str, job_url: str, title: str) -> str:
        idx = html.find(job_url)
        if idx == -1:
            return "India"
        snippet = html[idx:idx + 800]
        cats = re.findall(r'<span[^>]*class="[^"]*posting-category[^"]*"[^>]*>([^<]+)</span>', snippet)
        if len(cats) >= 2:
            loc = cats[-1].strip()
            loc = re.sub(r'\s*\(.*?\)', '', loc).strip()
            if loc and not loc.startswith("Full Time") and not loc.startswith("Part Time") and not loc.startswith("Contract"):
                return loc
            return "India"
        return "India"

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []

    def _fetch_description(self, job_url: str) -> str:
        try:
            resp = self._session.get(job_url, timeout=15)
            if resp.status_code != 200:
                return ""
            html = resp.text
            m = re.search(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.DOTALL)
            if m:
                ld = json.loads(m.group(1))
                return clean_html(ld.get("description", ""))
            return ""
        except Exception:
            return ""
