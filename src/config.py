import os

COMPANIES = [
    # MNC Tech (13)
    {"name": "Google", "type": "bigtech", "linkedin_names": ["Google"]},
    {"name": "Microsoft", "type": "bigtech", "linkedin_names": ["Microsoft"]},
    {"name": "Amazon", "type": "bigtech", "linkedin_names": ["Amazon"]},
    {"name": "Apple", "type": "bigtech", "linkedin_names": ["Apple"]},
    {"name": "Meta", "type": "bigtech", "linkedin_names": ["Meta"]},
    {"name": "Adobe", "type": "bigtech", "linkedin_names": ["Adobe"]},
    {"name": "eBay", "type": "bigtech", "linkedin_names": ["eBay"]},
    {"name": "Salesforce", "type": "bigtech", "linkedin_names": ["Salesforce"]},
    {"name": "Uber", "type": "bigtech", "linkedin_names": ["Uber"]},
    {"name": "LinkedIn", "type": "bigtech", "linkedin_names": ["LinkedIn"]},
    {"name": "Expedia", "type": "bigtech", "linkedin_names": ["Expedia Group"]},
    {"name": "Target", "type": "bigtech", "linkedin_names": ["Target"]},
    # Banks / Fintech (6)
    {"name": "Goldman Sachs", "type": "fintech", "linkedin_names": ["Goldman Sachs"]},
    {"name": "JPMorgan", "type": "fintech", "linkedin_names": ["JPMorgan", "JP Morgan", "JPMorgan Chase"]},
    {"name": "Visa", "type": "fintech", "linkedin_names": ["Visa"]},
    {"name": "Razorpay", "type": "fintech", "linkedin_names": ["Razorpay"]},
    {"name": "PhonePe", "type": "fintech", "linkedin_names": ["PhonePe"]},
    {"name": "Groww", "type": "fintech", "linkedin_names": ["Groww"]},
    # Indian Product (8)
    {"name": "Flipkart", "type": "indian_product", "linkedin_names": ["Flipkart"]},
    {"name": "Swiggy", "type": "indian_product", "linkedin_names": ["Swiggy"]},
    {"name": "Myntra", "type": "indian_product", "linkedin_names": ["Myntra"]},
    {"name": "Zomato", "type": "indian_product", "linkedin_names": ["Zomato"]},
    {"name": "Meesho", "type": "indian_product", "linkedin_names": ["Meesho"]},
    {"name": "Nykaa", "type": "indian_product", "linkedin_names": ["Nykaa"]},
    {"name": "Zepto", "type": "indian_product", "linkedin_names": ["Zepto"]},
    {"name": "Delhivery", "type": "indian_product", "linkedin_names": ["Delhivery"]},
    # SaaS / Other (3)
    {"name": "Zoho", "type": "saas", "linkedin_names": ["Zoho"]},
    {"name": "Freshworks", "type": "saas", "linkedin_names": ["Freshworks"]},
    {"name": "Urban Company", "type": "saas", "linkedin_names": ["Urban Company"]},
    {"name": "Netomi", "type": "saas", "linkedin_names": ["Netomi"]},
    {"name": "Sarvam AI", "type": "ai", "linkedin_names": ["Sarvam AI", "Sarvam"]},
    {"name": "Uber Freight", "type": "saas", "linkedin_names": ["Uber Freight"]},
    {"name": "Walmart", "type": "bigtech", "linkedin_names": ["Walmart", "Walmart Labs", "Walmart Global Tech"]},
    {"name": "Intuit", "type": "bigtech", "linkedin_names": ["Intuit"]},
    {"name": "JioStar", "type": "indian_product", "linkedin_names": ["JioStar", "Jio Star", "Viacom18", "JioHotstar"]},
]

ROLE_KEYWORDS = [
    "data+scientist",
    "machine+learning+OR+ml+engineer",
    "ai+engineer+OR+ai+scientist",
    "data+engineer",
    "applied+scientist",
    "research+scientist+OR+research+engineer",
]

ZEN_API_KEY = os.getenv("ZEN_API_KEY", "")
ZEN_API_URL = "https://opencode.ai/zen/v1/chat/completions"
# ZEN_MODEL = "deepseek-v4-flash-free"
ZEN_MODEL = "hy3-free"
