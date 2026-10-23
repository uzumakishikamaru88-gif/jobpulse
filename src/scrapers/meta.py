from src.scrapers.base import BaseScraper, Job


class MetaScraper(BaseScraper):

    def scrape_keyword(self, keyword: str) -> list[Job]:
        print(f"    BLOCKED: Meta careers site returns HTTP 429 (rate-limited) from headless browser. Cannot scrape.")
        return []

    def run(self) -> list[Job]:
        if not any(c["name"] == "Meta" for c in self.companies):
            return []
        print("  Meta careers is blocked by anti-bot protection (HTTP 429). Skipping.")
        return super().run()
