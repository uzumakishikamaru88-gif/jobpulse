import re
from datetime import datetime, timedelta


def normalize_company_name(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9\s]", "", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip()


def parse_posted_date(date_str: str) -> datetime | None:
    if not date_str:
        return None
    date_str = date_str.strip()

    # ISO format: "2026-05-14"
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        pass

    # US format: "May 13, 2026"
    try:
        return datetime.strptime(date_str, "%B %d, %Y")
    except ValueError:
        pass

    try:
        return datetime.strptime(date_str, "%b %d, %Y")
    except ValueError:
        pass

    now = datetime.now()

    # Relative: "Posted 30+ Days Ago", "Posted 2 Days Ago"
    m = re.search(r"(\d+)\+?\s*days?\s*ago", date_str, re.IGNORECASE)
    if m:
        return now - timedelta(days=int(m.group(1)))

    # Relative: "Posted Today", "Posted Yesterday"
    if re.search(r"\btoday\b", date_str, re.IGNORECASE):
        return now
    if re.search(r"\byesterday\b", date_str, re.IGNORECASE):
        return now - timedelta(days=1)

    # Relative (LinkedIn style): "2 weeks ago", "1 week ago", "4 days ago"
    m = re.search(r"(\d+)\+?\s*weeks?\s*ago", date_str, re.IGNORECASE)
    if m:
        return now - timedelta(weeks=int(m.group(1)))

    m = re.search(r"(\d+)\+?\s*days?\s*ago", date_str, re.IGNORECASE)
    if m:
        return now - timedelta(days=int(m.group(1)))

    m = re.search(r"(\d+)\+?\s*months?\s*ago", date_str, re.IGNORECASE)
    if m:
        return now - timedelta(days=int(m.group(1)) * 30)

    return None


def is_within_days(date_str: str, max_days: int = 15) -> bool:
    if not date_str:
        return True
    dt = parse_posted_date(date_str)
    if dt is None:
        return True
    return (datetime.now() - dt).days <= max_days
