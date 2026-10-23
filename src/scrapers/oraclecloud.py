import re
import json
import requests
from urllib.parse import quote
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


ORACLE_COMPANIES = {
    "JPMorgan": {
        "domain": "jpmc.fa.oraclecloud.com",
        "site_number": "CX_1001",
    },
}

SEARCH_FMT = (
    "https://{domain}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    "?onlyData=true"
    "&expand=requisitionList.workLocation,requisitionList.otherWorkLocations,"
    "requisitionList.secondaryLocations,flexFieldsFacet.values,"
    "requisitionList.requisitionFlexFields"
    "&finder=findReqs;siteNumber={site},facetsList=LOCATIONS%3BWORK_LOCATIONS"
    "%3BWORKPLACE_TYPES%3BTITLES%3BCATEGORIES%3BORGANIZATIONS%3BPOSTING_DATES"
    "%3BFLEX_FIELDS,limit=25,keyword={keyword},location=India,sortBy=RELEVANCY"
)

DETAIL_FMT = (
    "https://{domain}/hcmRestApi/resources/latest/"
    "recruitingCEJobRequisitionDetails"
    "?finder=ById;Id={job_id}&onlyData=true"
)


class OracleCloudScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
            "Origin": "https://jpmc.fa.oraclecloud.com",
            "Referer": "https://jpmc.fa.oraclecloud.com/",
        })

    def run(self) -> list[Job]:
        all_jobs: list[Job] = []
        seen: set[str] = set()

        for company in self.companies:
            cfg = ORACLE_COMPANIES.get(company["name"])
            if not cfg:
                continue
            domain = cfg["domain"]
            site = cfg["site_number"]
            name = company["name"]

            for keyword in self.keywords:
                kw_parts = [p.strip() for p in keyword.replace("+", " ").lower().split(" or ")]
                for part in kw_parts:
                    try:
                        jobs = self._search(domain, site, name, part, seen)
                        all_jobs.extend(jobs)
                    except Exception as e:
                        print(f"    Error searching '{part}' for {name}: {e}")

        return all_jobs

    def _search(self, domain: str, site: str, name: str, keyword_part: str, seen: set[str]) -> list[Job]:
        quoted_kw = quote(f'"{keyword_part}"')
        url = SEARCH_FMT.format(domain=domain, site=site, keyword=quoted_kw)

        resp = self._session.get(url, timeout=15)
        if resp.status_code != 200:
            return []

        data = resp.json()
        items = data.get("items", [])
        if not items:
            return []

        jobs: list[Job] = []
        for r in items[0].get("requisitionList", []):
            job_id = str(r.get("Id", ""))
            title = r.get("Title", "")
            if not title or not job_id:
                continue

            if not title_matches(title, keyword_part):
                continue

            key = f"{name}|{title}|{job_id}"
            if key in seen:
                continue
            seen.add(key)

            location = r.get("PrimaryLocation", "India")
            posted_raw = r.get("PostedDate", "")
            posted_date = posted_raw[:10] if posted_raw else ""
            description = ""
            job_url = f"https://{domain}/hcmUI/CandidateExperience/en/sites/{site}/job/{job_id}"

            jobs.append(Job(
                company=name,
                title=title,
                location=location,
                url=job_url,
                posted_date=posted_date,
                source=f"{name.lower().replace(' ', '')}_careers",
                description=description,
            ))

        return jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []


def fetch_oraclecloud_descriptions(jobs: list[Job]) -> None:
    _session = requests.Session()
    _session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/json",
        "Origin": "https://jpmc.fa.oraclecloud.com",
        "Referer": "https://jpmc.fa.oraclecloud.com/",
    })
    for job in jobs:
        cfg = ORACLE_COMPANIES.get(job.company)
        if not cfg:
            continue
        if job.description:
            continue
        job_id = job.url.rstrip("/").split("/")[-1]
        detail_url = DETAIL_FMT.format(domain=cfg["domain"], job_id=job_id)
        try:
            resp = _session.get(detail_url, timeout=15)
            if resp.status_code != 200:
                continue
            data = resp.json()
            items = data.get("items", [])
            if items:
                desc_raw = items[0].get("ExternalDescriptionStr", "")
                if desc_raw:
                    job.description = clean_html(desc_raw)
        except Exception:
            continue
    _session.close()
