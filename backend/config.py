import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://localhost:5432/jobscraper")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/callback")

JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24 * 7

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "")
DEFAULT_ZEN_API_KEY = os.getenv("ZEN_API_KEY", "")
ZEN_API_URL = os.getenv("ZEN_API_URL", "https://openrouter.ai/api/v1/chat/completions")
ZEN_MODEL = os.getenv("ZEN_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free")

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

SCRAPE_INTERVAL_HOURS = 3
FERNET_KEY = os.getenv("FERNET_KEY", "")
NOTIFY_SECRET = os.getenv("NOTIFY_SECRET", "")

CURATED_COMPANIES = [
    "Google", "Microsoft", "Amazon", "Apple", "Meta", "Adobe", "eBay",
    "Salesforce", "Uber", "LinkedIn", "Expedia", "Target", "Visa",
    "Goldman Sachs", "JPMorgan", "Razorpay", "PhonePe", "Groww",
    "Flipkart", "Swiggy", "Myntra", "Zomato", "Meesho", "Nykaa",
    "Zepto", "Delhivery", "Zoho", "Freshworks", "Urban Company",
    "Sarvam AI", "Intuit", "JioStar", "Netomi", "Uber Freight", "Walmart",
]

DEFAULT_KEYWORDS = [
    "data scientist",
    "machine learning",
    "ml engineer",
    "ai engineer",
    "ai scientist",
    "data engineer",
    "applied scientist",
    "research scientist",
    "research engineer",
]