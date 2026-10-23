import json
from typing import Any

import requests

from src.scrapers.base import BaseScraper, Job, clean_html


SEARCH_URL = "https://www.google.com/about/careers/applications/jobs/results/"


def _extract_jobs_data(html: str) -> tuple[list[list[Any]], int]:
    idx = html.find("AF_initDataCallback({key: 'ds:1',")
    if idx == -1:
        return [], 0
    end = html.find("});</script>", idx)
    if end == -1:
        return [], 0
    chunk = html[idx:end + 2]
    data_start = chunk.find("data:")
    if data_start == -1:
        return [], 0
    rest = chunk[data_start + 5:].strip()
    depth = 0
    pos = 0
    in_str = False
    esc = False
    for i, c in enumerate(rest):
        if esc:
            esc = False
            continue
        if c == "\\":
            esc = True
            continue
        if c == '"' and not in_str:
            in_str = True
            continue
        if c == '"' and in_str:
            in_str = False
            continue
        if not in_str:
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    pos = i + 1
                    break
    if pos == 0:
        return [], 0
    data = json.loads(rest[:pos])
    jobs = data[0] if data and isinstance(data[0], list) else []
    total = data[2] if len(data) > 2 and isinstance(data[2], int) else 0
    return jobs, total


class GoogleScraper(BaseScraper):

    def scrape_keyword(self, keyword: str) -> list[Job]:
        all_jobs: list[Job] = []
        seen: set[str] = set()
        page = 1

        while True:
            try:
                r = requests.get(
                    SEARCH_URL,
                    params={"q": keyword, "location": "India", "page": page},
                    timeout=15,
                    headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
                )
                if r.status_code != 200:
                    break
                entries, total = _extract_jobs_data(r.text)
                if not entries:
                    break
            except Exception as e:
                print(f"    Google request error: {e}")
                break

            for entry in entries:
                title = entry[1] if len(entry) > 1 else ""
                if not title:
                    continue
                job_id = entry[0] if len(entry) > 0 else ""
                key = f"Google|{title}|{job_id}"
                if key in seen:
                    continue
                seen.add(key)
                location = entry[9] if len(entry) > 9 and isinstance(entry[9], str) else "India"
                desc_parts = []
                if len(entry) > 3 and isinstance(entry[3], list) and len(entry[3]) > 1 and entry[3][1]:
                    desc_parts.append(entry[3][1])
                if len(entry) > 4 and isinstance(entry[4], list) and len(entry[4]) > 1 and entry[4][1]:
                    desc_parts.append(entry[4][1])
                if len(entry) > 10 and isinstance(entry[10], list) and len(entry[10]) > 1 and entry[10][1]:
                    desc_parts.append(entry[10][1])
                description = clean_html("\n".join(desc_parts))
                job_url = f"https://www.google.com/about/careers/applications/jobs/results/{job_id}"
                all_jobs.append(Job(
                    company="Google",
                    title=title,
                    location=location,
                    url=job_url,
                    posted_date="",
                    source="google_careers",
                    description=description,
                ))

            if len(seen) >= total:
                break
            page += 1

        return all_jobs

    def run(self) -> list[Job]:
        if not any(c["name"] == "Google" for c in self.companies):
            return []
        return super().run()
