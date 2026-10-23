import functools
import html
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

__all__ = ["Job", "BaseScraper", "title_matches", "clean_html"]


@dataclass
class Job:
    company: str
    title: str
    location: str
    url: str
    posted_date: str
    source: str
    experience_min: float | None = None
    experience_max: float | None = None
    description: str = ""
    score: float | None = None


_GENERIC_WORDS = frozenset({"engineer", "developer", "manager", "architect"})


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _keyword_parts(keyword: str) -> list[str]:
    kw = keyword.replace("+", " ").lower()
    if " or " in kw:
        return [p.strip() for p in kw.split(" or ")]
    return [kw]


def _non_generic_words(text: str) -> set[str]:
    return {w for w in text.lower().split() if w.isalpha() and w not in _GENERIC_WORDS}


@functools.cache
def _get_model():
    try:
        from sentence_transformers import SentenceTransformer, util
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model, util
    except Exception:
        return None, None


def _embedding_matches(key_part: str, title: str) -> bool:
    model, util = _get_model()
    if model is None:
        return False
    kw_emb = model.encode(key_part, convert_to_tensor=True)
    title_emb = model.encode(title.lower(), convert_to_tensor=True)
    score = float(util.cos_sim(kw_emb, title_emb).item())
    if score < 0.5:
        return False
    kw_words = _non_generic_words(key_part)
    if not kw_words:
        return True
    title_words = set(title.lower().split())
    return bool(kw_words & title_words)


def title_matches(title: str, keyword: str) -> bool:
    parts = _keyword_parts(keyword)
    t = title.lower()
    for part in parts:
        if part in t:
            return True
    for part in parts:
        if _embedding_matches(part, title):
            return True
    return False


class BaseScraper(ABC):
    def __init__(self, companies: list[dict], keywords: list[str]):
        self.companies = companies
        self.keywords = keywords

    @abstractmethod
    def scrape_keyword(self, keyword: str) -> list[Job]:
        ...

    def run(self) -> list[Job]:
        all_jobs: list[Job] = []
        seen: set[str] = set()
        for keyword in self.keywords:
            print(f"  Searching '{keyword.replace('+', ' ')}'...")
            try:
                jobs = self.scrape_keyword(keyword)
                for job in jobs:
                    key = f"{job.company}|{job.title}|{job.url}"
                    if key not in seen:
                        seen.add(key)
                        all_jobs.append(job)
            except Exception as e:
                print(f"    Error: {e}")
        return all_jobs
