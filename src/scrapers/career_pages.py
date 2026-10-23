from src.scrapers.swiggy import SwiggyScraper
from src.scrapers.smartrecruiters import SmartRecruitersScraper
from src.scrapers.lever import LeverScraper
from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.ashby import AshbyScraper
from src.scrapers.flipkart import FlipkartScraper
from src.scrapers.ebay import EbayScraper
from src.scrapers.nykaa import NykaaScraper
from src.scrapers.zepto import ZeptoScraper
from src.scrapers.goldmansachs import GoldmanSachsScraper
from src.scrapers.intuit import IntuitScraper
from src.scrapers.microsoft import MicrosoftScraper
from src.scrapers.meta import MetaScraper
from src.scrapers.myntra import MyntraScraper
from src.scrapers.delhivery import DelhiveryScraper
from src.scrapers.google import GoogleScraper
from src.scrapers.oraclecloud import OracleCloudScraper


CAREER_SCRAPERS = [
    SwiggyScraper,
    SmartRecruitersScraper,
    LeverScraper,
    GreenhouseScraper,
    AshbyScraper,
    FlipkartScraper,
    EbayScraper,
    NykaaScraper,
    ZeptoScraper,
    GoldmanSachsScraper,
    IntuitScraper,
    MicrosoftScraper,
    MetaScraper,
    MyntraScraper,
    DelhiveryScraper,
    GoogleScraper,
]


def run_career_page_scrapers(companies: list[dict], keywords: list[str]) -> list:
    all_jobs = []
    for scraper_cls in CAREER_SCRAPERS:
        name = scraper_cls.__name__.replace("Scraper", "")
        print(f"\n{'='*40}")
        print(f" [{name}]")
        print(f"{'='*40}")
        try:
            instance = scraper_cls(companies, keywords)
            jobs = instance.run()
            print(f"  Total: {len(jobs)}")
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"  ERROR: {e}")
    return all_jobs
