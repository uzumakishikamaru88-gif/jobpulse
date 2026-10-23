import asyncio, json
from playwright.async_api import async_playwright
from src.scrapers.base import BaseScraper, Job, title_matches


GS_RESULTS = "https://higher.gs.com/results"
GS_GRAPHQL = "https://api-higher.gs.com/gateway/api/v1/graphql"
PAGE_SIZE = 50

ROLES_QUERY = """
query GetRoles($sq: RoleSearchQueryInput!) {
  roleSearch(searchQueryInput: $sq) {
    totalCount
    items {
      roleId
      corporateTitle
      jobTitle
      jobDescription
      locations { city state country }
      division
      externalSource { sourceId }
    }
  }
}
"""


class GoldmanSachsScraper(BaseScraper):
    def run(self) -> list[Job]:
        if not any(c["name"] == "Goldman Sachs" for c in self.companies):
            return []
        return asyncio.run(self._scrape())

    async def _scrape(self) -> list[Job]:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                viewport={"width": 1280, "height": 800},
            )
            try:
                await page.goto(GS_RESULTS, timeout=30000, wait_until="domcontentloaded")
                await page.wait_for_timeout(5000)
                all_jobs: list[Job] = []
                seen: set[str] = set()
                page_num = 0
                while True:
                    result = await page.evaluate(self._make_query(page_num))
                    items = result.get("data", {}).get("roleSearch", {}).get("items", [])
                    if not items:
                        break
                    for item in items:
                        title = item.get("jobTitle", "")
                        if not title:
                            continue
                        match = any(title_matches(title, kw) for kw in self.keywords)
                        if not match:
                            continue
                        locs = item.get("locations", [])
                        city = locs[0].get("city", "") if locs else ""
                        country = locs[0].get("country", "") if locs else ""
                        location = f"{city}, {country}" if city and country else country or city or "India"
                        source_id = item.get("externalSource", {}).get("sourceId", "")
                        job_url = f"https://higher.gs.com/roles/{source_id}" if source_id else ""
                        key = f"Goldman Sachs|{title}|{job_url}"
                        if key in seen:
                            continue
                        seen.add(key)
                        all_jobs.append(Job(
                            company="Goldman Sachs", title=title, location=location,
                            url=job_url, posted_date="",
                            source="goldmansachs_careers",
                            description=item.get("jobDescription", item.get("description", "")),
                        ))
                    page_num += 1
                    if page_num * PAGE_SIZE >= result.get("data", {}).get("roleSearch", {}).get("totalCount", 0):
                        break
                return all_jobs
            finally:
                await browser.close()

    def _make_query(self, page_num: int):
        payload = {
            "operationName": "GetRoles",
            "variables": {
                "sq": {
                    "page": {"pageSize": PAGE_SIZE, "pageNumber": page_num},
                    "sort": {"sortStrategy": "RELEVANCE", "sortOrder": "DESC"},
                    "filters": [{"filterCategoryType": "LOCATION", "filters": [{"filter": "India", "subFilters": []}]}],
                    "experiences": ["PROFESSIONAL", "EARLY_CAREER"],
                    "searchTerm": "",
                }
            },
            "query": ROLES_QUERY,
        }
        return f"""
            async () => {{
                const r = await fetch('{GS_GRAPHQL}', {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({json.dumps(payload)})
                }});
                return await r.json();
            }}
        """

    def scrape_keyword(self, keyword: str) -> list[Job]:
        return []
