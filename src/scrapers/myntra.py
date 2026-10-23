import re
from datetime import datetime

from src.scrapers.base import BaseScraper, Job, title_matches, clean_html


SEARCH_URL = "https://io.spire2grow.com/ies/v1/p/requisition/_search"
WORKSPACE = "MYNTRA-93as3"


class MyntraScraper(BaseScraper):

    def scrape_keyword(self, keyword: str) -> list[Job]:
        jobs: list[Job] = []
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                viewport={"width": 1280, "height": 800},
            )
            try:
                page.goto("https://jobs.myntra.com/home", timeout=20000, wait_until="domcontentloaded")
                page.wait_for_timeout(8000)

                result = page.evaluate("""
                    async (args) => {
                        return new Promise((resolve) => {
                            const xhr = new XMLHttpRequest();
                            const params = new URLSearchParams({
                                page: "1", size: "58",
                                selectedSortOrder: "desc", selectedSortField: "postedOn",
                            });
                            xhr.open("GET", args.url + "?" + params.toString(), true);
                            xhr.setRequestHeader("Content-Type", "application/json");
                            xhr.setRequestHeader("workspaceid", args.workspace);
                            xhr.setRequestHeader("language", "en");
                            xhr.withCredentials = true;
                            xhr.onload = function() {
                                if (xhr.status === 200) {
                                    const d = JSON.parse(xhr.responseText);
                                    resolve(d.entities || []);
                                } else {
                                    resolve([]);
                                }
                            };
                            xhr.onerror = function() { resolve([]); };
                            xhr.send();
                        });
                    }
                """, {"url": SEARCH_URL, "workspace": WORKSPACE})

                for entry in result or []:
                    title = (entry.get("jobTitle") or "").strip()
                    if not title or not title_matches(title, keyword):
                        continue
                    job_id = entry.get("displayId", entry.get("id", ""))
                    locations = entry.get("jobLocation") or []
                    city_parts = []
                    for loc in locations:
                        city = loc.get("city", "")
                        country = loc.get("country", "India")
                        if city:
                            city_parts.append(f"{city}, {country}")
                    location = "; ".join(city_parts) if city_parts else "India"
                    raw_desc = entry.get("jobDescription") or ""
                    description = clean_html(raw_desc)
                    posted_ts = entry.get("createdOn") or 0
                    if isinstance(posted_ts, int) and posted_ts > 0:
                        posted_date = datetime.fromtimestamp(posted_ts / 1000).strftime("%Y-%m-%d")
                    else:
                        posted_date = ""
                    job_url = f"https://jobs.myntra.com/jobs/{job_id}"
                    jobs.append(Job(
                        company="Myntra",
                        title=title,
                        location=location,
                        url=job_url,
                        posted_date=posted_date,
                        source="myntra_careers",
                        description=description,
                    ))
            finally:
                browser.close()
        return jobs

    def run(self) -> list[Job]:
        if not any(c["name"] == "Myntra" for c in self.companies):
            return []
        return super().run()
