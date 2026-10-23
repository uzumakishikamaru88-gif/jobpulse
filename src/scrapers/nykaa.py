import re, json, html as html_mod, requests
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


NYKAA_BASE = "https://careers.nykaa.com"


def _find_job_detail_data(html: str) -> dict | None:
    for m in re.finditer(r'<astro-island[^>]*props="([^"]+)"', html):
        raw = html_mod.unescape(m.group(1))
        data = json.loads(raw)
        if "jobDescription" in data:
            desc = data["jobDescription"]
            if isinstance(desc, list) and len(desc) >= 2:
                inner = desc[1]
                if isinstance(inner, dict) and "data" in inner:
                    darr = inner["data"]
                    if isinstance(darr, list) and len(darr) >= 2:
                        return darr[1]
    return None


class NykaaScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def run(self) -> list[Job]:
        if not any(c["name"] == "Nykaa" for c in self.companies):
            return []
        matched_jobs: list[tuple[str, str, str, str, str]] = []
        seen: set[str] = set()
        page = 1
        while True:
            try:
                resp = self._session.get(f"{NYKAA_BASE}/?page={page}", timeout=15)
                if resp.status_code != 200:
                    break
                cards = self._parse_listing(resp.text)
                if not cards:
                    break
                for title, uuid, location in cards:
                    if not title:
                        continue
                    match = any(title_matches(title, kw) for kw in self.keywords)
                    if not match:
                        continue
                    key = f"Nykaa|{title}|{uuid}"
                    if key in seen:
                        continue
                    seen.add(key)
                    matched_jobs.append((title, uuid, location))
                page += 1
            except Exception as e:
                print(f"    Error fetching Nykaa page {page}: {e}")
                break
        all_jobs: list[Job] = []
        for title, uuid, location in matched_jobs:
            posted_date = self._fetch_posted_date(uuid)
            job_url = f"{NYKAA_BASE}/{uuid}"
            all_jobs.append(Job(
                company="Nykaa", title=title, location=location or "India",
                url=job_url, posted_date=posted_date,
                source="nykaa_careers",
                description=self._fetch_description(uuid),
            ))
        return all_jobs

    def _parse_listing(self, html: str) -> list[tuple[str, str, str]]:
        cards: list[tuple[str, str, str]] = []
        sections = re.split(r'<div class="flex flex-col space-y-3 border-offset-background p-5', html)[1:]
        for section in sections:
            m = re.search(
                r'href="/([a-f0-9-]{36})"[^>]*class="text-lg font-semibold text-primary[^"]*"[^>]*>\s*([^<]+)\s*</a>',
                section,
            )
            if not m:
                continue
            uuid = m.group(1)
            title = m.group(2).strip()
            locs = re.findall(r'<span class="break-all text-sm">\s*([^<]+?)\s*</span>', section)
            location = "India"
            for loc in locs:
                loc_clean = loc.strip()
                if loc_clean not in ("In Office", "Full Time", "Part Time", "Internship", "Not Specified"):
                    location = loc_clean
                    break
            cards.append((title, uuid, location))
        return cards

    def _fetch_posted_date(self, uuid: str) -> str:
        try:
            resp = self._session.get(f"{NYKAA_BASE}/{uuid}", timeout=15)
            if resp.status_code == 200:
                m = re.search(r'"posted_on":\[0,"(\d{4}-\d{2}-\d{2})"', resp.text)
                if m:
                    return m.group(1)
        except Exception:
            pass
        return ""

    def _fetch_description(self, uuid: str) -> str:
        try:
            resp = self._session.get(f"{NYKAA_BASE}/{uuid}", timeout=15)
            if resp.status_code != 200:
                return ""
            job_data = _find_job_detail_data(resp.text)
            if job_data is None:
                return ""
            raw_desc = job_data.get("description", "")
            if isinstance(raw_desc, list) and len(raw_desc) >= 2:
                raw_desc = raw_desc[1]
            if isinstance(raw_desc, str):
                return clean_html(raw_desc)
            return ""
        except Exception:
            return ""

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
