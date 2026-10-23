import re
import json
import requests
from src.scrapers.base import BaseScraper, Job, clean_html, _keyword_parts


WORKDAY_CONFIGS: dict[str, dict] = {
    "Adobe": {
        "api_url": "https://adobe.wd5.myworkdayjobs.com/wday/cxs/adobe/external_experienced/jobs",
        "site_url": "https://adobe.wd5.myworkdayjobs.com/en-US/external_experienced",
    },
    "Expedia": {
        "api_url": "https://expedia.wd108.myworkdayjobs.com/wday/cxs/expedia/search/jobs",
        "site_url": "https://expedia.wd108.myworkdayjobs.com/en-US/search",
    },
    "Visa": {
        "api_url": "https://visa.wd5.myworkdayjobs.com/wday/cxs/visa/Visa/jobs",
        "site_url": "https://visa.wd5.myworkdayjobs.com/en-US/Visa",
    },
    "Salesforce": {
        "api_url": "https://salesforce.wd12.myworkdayjobs.com/wday/cxs/salesforce/External_Career_Site/jobs",
        "site_url": "https://salesforce.wd12.myworkdayjobs.com/External_Career_Site",
    },
    "Target": {
        "api_url": "https://target.wd5.myworkdayjobs.com/wday/cxs/target/targetcareers/jobs",
        "site_url": "https://target.wd5.myworkdayjobs.com/targetcareers",
    },
    "Walmart": {
        "api_url": "https://walmart.wd504.myworkdayjobs.com/wday/cxs/walmart/WalmartExternal/jobs",
        "site_url": "https://walmart.wd504.myworkdayjobs.com/en-US/WalmartExternal",
    },
}


def _find_india_filter(facets: list) -> tuple[str | None, list[str] | None, str]:
    country_matches: list[tuple[str, str]] = []
    city_matches: dict[str, list[str]] = {}

    def _walk(values, parent_param=None):
        for v in values:
            fp = v.get("facetParameter") or parent_param
            desc = v.get("descriptor", "")
            inner = v.get("values", [])
            vid = v.get("id")
            if vid and desc and "India" in desc:
                if fp and "country" in fp.lower():
                    country_matches.append((fp, vid))
                elif fp:
                    city_matches.setdefault(fp, []).append(vid)
            if inner:
                _walk(inner, fp)

    for facet in facets:
        _walk(facet.get("values", []), facet.get("facetParameter"))

    if country_matches:
        return country_matches[0][0], [id for _, id in country_matches], "country"

    if city_matches:
        param = next(iter(city_matches))
        return param, city_matches[param], "cities"

    return None, None, "none"


class WorkdayScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
        self._facet_cache: dict[str, tuple[str | None, list[str] | None, str]] = {}

    def _get_india_filter(self, company: str, api_url: str) -> tuple[str | None, list[str] | None, str]:
        if company in self._facet_cache:
            return self._facet_cache[company]
        try:
            r = self._session.post(api_url, json={"searchText": "a", "limit": 1}, timeout=15)
            if r.status_code != 200:
                return None, None, "none"
            facets = r.json().get("facets", [])
            result = _find_india_filter(facets)
            self._facet_cache[company] = result
            return result
        except:
            return None, None, "none"

    def _fetch_search_page(self, name: str, site_url: str, api_url: str,
                           search_text: str, filter_info: tuple) -> list[Job]:
        jobs: list[Job] = []
        limit = 20
        max_results = 400
        offset = 0
        india_param, india_ids, filter_type = filter_info

        while True:
            payload = {
                "searchText": search_text,
                "limit": limit,
                "offset": offset,
            }
            if filter_type != "none":
                payload["appliedFacets"] = {india_param: india_ids}
            try:
                r = self._session.post(api_url, json=payload, timeout=30)
                if r.status_code != 200:
                    break
                data = r.json()
                if offset == 0:
                    total = data.get("total", 0)
                    if total == 0:
                        break

                for item in data.get("jobPostings", []):
                    title = item.get("title", "")
                    if not title:
                        continue
                    location = item.get("locationsText", "India")
                    job_id = item.get("externalPath", "") or item.get("id", "")
                    if not job_id:
                        continue
                    if job_id.startswith("/"):
                        job_url = f"{site_url}{job_id}"
                    else:
                        job_url = f"{site_url}/job/{job_id}"
                    posted_date = item.get("postedOn", item.get("postedOnDate", item.get("postingDate", "")))
                    desc_raw = item.get("jobDescription", item.get("description", ""))
                    description = desc_raw.get("text", desc_raw) if isinstance(desc_raw, dict) else (desc_raw or "")
                    jobs.append(Job(name, title, location, job_url, posted_date,
                                    f"{name.lower().replace(' ', '_')}_careers", description=description))

                fetched = len(data.get("jobPostings", []))
                if fetched < limit:
                    break
                offset += limit
                if offset >= max_results:
                    break
            except:
                break

        return jobs

    def _fetch_company(self, name: str, cfg: dict, keyword: str) -> list[Job]:
        api_url = cfg["api_url"]
        site_url = cfg["site_url"]
        filter_info = self._get_india_filter(name, api_url)
        if filter_info[2] == "none":
            return []

        jobs: list[Job] = []
        parts = _keyword_parts(keyword)
        for part in parts:
            part_jobs = self._fetch_search_page(name, site_url, api_url, part, filter_info)
            jobs.extend(part_jobs)
        return jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        for company in self.companies:
            cfg = WORKDAY_CONFIGS.get(company["name"])
            if not cfg:
                continue
            company_jobs = self._fetch_company(company["name"], cfg, keyword)
            jobs.extend(company_jobs)
        return jobs


WORKDAY_NAMES = frozenset(WORKDAY_CONFIGS.keys())


def fetch_workday_descriptions(jobs: list[Job]) -> None:
    _session = requests.Session()
    _session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    })
    for job in jobs:
        if job.source == "linkedin" or job.company not in WORKDAY_NAMES:
            continue
        if job.description:
            continue
        try:
            r = _session.get(job.url, timeout=15)
            if r.status_code != 200:
                continue
            m = re.search(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', r.text, re.DOTALL)
            if not m:
                continue
            data = json.loads(m.group(1).strip())
            desc = data.get("description", "")
            if desc:
                job.description = clean_html(desc)
        except Exception:
            continue
