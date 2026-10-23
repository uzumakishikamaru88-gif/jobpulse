import requests, json
from src.scrapers.base import BaseScraper, Job, title_matches, clean_html

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False


ORG_ID = "4d757ba0-3d57-448a-b82c-238ed87ac90f"
TOKEN_URL = "https://api.turbohire.co/api/token/noauth"
JOBS_URL = f"https://api.turbohire.co/api/careerpagev2/filteredjobs?orgId={ORG_ID}&pageType=0"

SEARCH_PAYLOAD = {
    "SortByV2": {"Key": "PostedDate", "Order": 2},
    "BunitIds": {"Value": None, "FilterType": 0},
    "Experience": {"Value": None, "FilterType": 0},
    "JobTypes": {"Value": None, "FilterType": 0},
    "JobTypeV2": {"Value": None, "FilterType": 0},
    "Locations": {"Value": None, "FilterType": 0},
    "CreatedDate": {"Value": None, "FilterType": 0},
    "Compensation": {"Value": None, "FilterType": 0},
    "Skills": {"Value": None, "FilterType": 0},
    "Keyword": "",
    "ClientIds": {"Value": None, "FilterType": 0},
    "Department": "",
    "CustomFields": {},
}


class FlipkartScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def _get_token(self) -> str:
        headers = {"Referer": "https://flipkart.turbohire.co/"}
        resp = self._session.get(TOKEN_URL, headers=headers, timeout=15)
        return resp.json()["access_token"]

    def run(self) -> list[Job]:
        if not any(c["name"] == "Flipkart" for c in self.companies):
            return []
        all_jobs: list[Job] = []
        seen: set[str] = set()
        try:
            token = self._get_token()
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }
            resp = self._session.post(JOBS_URL, headers=headers, json=SEARCH_PAYLOAD, timeout=15)
            if resp.status_code != 200:
                return []
            data = resp.json()
            for item in data.get("Result", []):
                title = item.get("JobTitle", "")
                if not title:
                    continue
                match = any(title_matches(title, kw) for kw in self.keywords)
                if not match:
                    continue
                loc_list = item.get("Location", [])
                if loc_list and isinstance(loc_list, list):
                    location = loc_list[0].get("Address", "India")
                else:
                    location = "India"
                job_id = item.get('JobIdObfuscated', '')
                job_url = f"https://flipkart.turbohire.co/job/publicjobs/{job_id}"
                posted_date = (item.get("PublishedDate") or "")[:10]
                key = f"Flipkart|{title}|{job_url}"
                if key in seen:
                    continue
                seen.add(key)
                description = clean_html(item.get("JobDescV2", ""))
                if len(description) < 50 and HAS_PLAYWRIGHT:
                    description = self._fetch_full_description(job_id, description)
                all_jobs.append(Job(
                    company="Flipkart", title=title, location=location,
                    url=job_url, posted_date=posted_date,
                    source="flipkart_careers",
                    description=description,
                ))
        except Exception as e:
            print(f"    Error fetching Flipkart: {e}")
        return all_jobs

    @staticmethod
    def _fetch_full_description(job_id: str, fallback: str = "") -> str:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(viewport={'width': 1280, 'height': 800})
                page.goto(
                    f"https://flipkart.turbohire.co/job/publicjobs/{job_id}",
                    timeout=20000, wait_until='domcontentloaded'
                )
                page.wait_for_timeout(3000)
                text = page.inner_text('body')
                browser.close()
                if text and len(text) > len(fallback):
                    return text
        except Exception:
            pass
        return fallback

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
