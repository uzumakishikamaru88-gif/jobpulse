import requests
from src.scrapers.base import BaseScraper, Job, clean_html, _keyword_parts


class AmazonScraper(BaseScraper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        })

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        parts = _keyword_parts(keyword)
        for part in parts:
            query = part.replace(" ", "+")
            url = f"https://www.amazon.jobs/en/search.json?base_query={query}&loc_query=India&country=IND&result_limit=50"
            try:
                r = self._session.get(url, timeout=15)
                if r.status_code != 200:
                    continue
                data = r.json()
                for item in data.get("jobs", []):
                    title = item.get("title", "")
                    job_path = item.get("job_path", "")
                    if not title or not job_path:
                        continue
                    location = item.get("location", item.get("normalized_location", "India"))
                    job_url = f"https://www.amazon.jobs{job_path}"
                    posted_date = item.get("posted_date", "")
                    description = clean_html(item.get("description", item.get("description_short", "")))
                    jobs.append(Job(
                        company="Amazon",
                        title=title,
                        location=location,
                        url=job_url,
                        posted_date=posted_date,
                        source="amazon_api",
                        description=description,
                    ))
            except Exception as e:
                print(f"    Amazon API error: {e}")
        return jobs
