import requests
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


class SwiggyScraper(BaseScraper):
    API_URL = "https://swiggy.mynexthire.com/employer/careers/reqlist/get"
    SITE_URL = "https://swiggy.mynexthire.com/employer/jobs"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

    def run(self) -> list[Job]:
        print("  Fetching Swiggy careers API...")
        try:
            resp = self._session.post(self.API_URL, json={"source": "careers"}, timeout=20)
            if resp.status_code != 200:
                print(f"    API error: {resp.status_code}")
                return []
            data = resp.json()
            all_items = data.get("reqDetailsBOList", [])
            print(f"    Got {len(all_items)} total jobs")
        except Exception as e:
            print(f"    Error: {e}")
            return []

        jobs: list[Job] = []
        seen: set[str] = set()

        for item in all_items:
            title = item.get("reqTitle", "")
            if not title:
                continue

            match = False
            for kw in self.keywords:
                if title_matches(title, kw):
                    match = True
                    break
            if not match:
                continue

            req_id = item.get("reqId")
            job_url = f"{self.SITE_URL}?reqId={req_id}" if req_id else ""

            key = f"Swiggy|{title}|{job_url}"
            if key in seen:
                continue
            seen.add(key)

            posted_date = item.get("approvedOn", "")[:10] if item.get("approvedOn") else ""
            location = item.get("location", "India")
            exp_min = item.get("expMin")
            exp_max = item.get("expMax")
            if exp_min is not None:
                exp_min = float(exp_min)
            if exp_max is not None:
                exp_max = float(exp_max)

            jobs.append(Job(
                company="Swiggy",
                title=title,
                location=location,
                url=job_url,
                posted_date=posted_date,
                source="swiggy_careers",
                experience_min=exp_min,
                experience_max=exp_max,
                description=clean_html(item.get("jdDisplay", "")),
            ))

        print(f"    Matched {len(jobs)} relevant jobs")
        return jobs

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
