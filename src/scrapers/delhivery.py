import requests
import xml.etree.ElementTree as ET
from src.scrapers.base import BaseScraper, Job, title_matches

RSS_URL = "https://delhivery.hire.trakstar.com/jobfeeds/delhivery"


class DelhiveryScraper(BaseScraper):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        try:
            r = self._session.get(RSS_URL, timeout=15)
            if r.status_code != 200:
                print(f"    Delhivery RSS: HTTP {r.status_code}")
                return jobs
            root = ET.fromstring(r.content)
            for item in root.iter("item"):
                title_el = item.find("title")
                link_el = item.find("link")
                desc_el = item.find("description")
                if title_el is None:
                    continue
                title = (title_el.text or "").strip()
                if not title_matches(title, keyword):
                    continue
                job_url = (link_el.text or "").strip() if link_el is not None else ""
                description = (desc_el.text or "").strip() if desc_el is not None else ""
                location = "India"
                if desc_el is not None and desc_el.text:
                    import re
                    loc_match = re.search(r'location[:\s]+([^\n,]+(?:,\s*[^\n,]+)*)', desc_el.text, re.IGNORECASE)
                    if loc_match:
                        location = loc_match.group(1).strip()
                jobs.append(Job(
                    company="Delhivery",
                    title=title,
                    location=location,
                    url=job_url,
                    posted_date="",
                    source="delhivery_careers",
                    description=description,
                ))
        except Exception as e:
            print(f"    Delhivery RSS error: {e}")
        return jobs

    def run(self) -> list[Job]:
        if not any(c["name"] == "Delhivery" for c in self.companies):
            return []
        return super().run()
