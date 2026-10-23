"""Per-user Telegram notifier. Sends job notifications to a specific chat_id."""
import asyncio
from collections import defaultdict
from telegram import Bot
from src.scrapers.base import Job

MAX_COMPANY_MESSAGES = 20

ROLE_EMOJIS = {
    "data scientist": "\U0001f52c",
    "machine learning": "\U0001f916",
    "ai engineer": "\U0001f9e0",
    "ai scientist": "\U0001f9ea",
    "applied scientist": "\u2693\ufe0f",
    "data engineer": "\U0001f4e1",
    "research scientist": "\U0001f52d",
}


def _get_emoji(title: str) -> str:
    t = title.lower()
    for keyword, emoji in ROLE_EMOJIS.items():
        if keyword in t:
            return emoji
    return "\U0001f4bc"


def _truncate(text: str, max_len: int = 4000) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


async def send_user_notification(bot_token: str, chat_id: str, jobs: list[Job], user_name: str = "") -> list[Job]:
    """Send jobs via Telegram. Returns only the jobs that were successfully sent."""
    if not bot_token or not chat_id:
        print("[notify] Missing bot token or chat_id")
        return []
    return await _send(bot_token, chat_id, jobs, user_name)


async def _send(bot_token: str, chat_id: str, jobs: list[Job], user_name: str) -> list[Job]:
    bot = Bot(token=bot_token)

    career_jobs = [j for j in jobs if j.source != "linkedin"]
    linkedin_jobs = [j for j in jobs if j.source == "linkedin"]

    sent_jobs: list[Job] = []

    for group, label in [(career_jobs, "Career Pages"), (linkedin_jobs, "LinkedIn")]:
        if not group:
            continue

        grouped: dict[str, list[Job]] = defaultdict(list)
        for job in group:
            grouped[job.company].append(job)

        total_companies = len(grouped)
        if len(grouped) > MAX_COMPANY_MESSAGES:
            grouped = dict(list(grouped.items())[:MAX_COMPANY_MESSAGES])

        total_jobs = sum(len(g) for g in grouped.values())

        try:
            await bot.send_message(
                chat_id=chat_id,
                text=f"\U0001f381 *{total_jobs} new jobs* from {total_companies} companies ({label})",
                parse_mode="Markdown",
            )
        except Exception as e:
            print(f"[notify] Overview send error: {e}")
        await asyncio.sleep(0.3)

        for company, job_list in sorted(grouped.items()):
            job_list.sort(key=lambda j: j.score or 0, reverse=True)
            lines = [f"\U0001f539 *{company}*"]
            for job in job_list:
                emoji = _get_emoji(job.title)
                score_part = f" (Score: {job.score:.0f}/10)" if job.score else ""
                loc_part = f" \U0001f4cd {job.location}" if job.location else ""
                date_part = f" \U0001f4c5 {job.posted_date}" if job.posted_date else ""
                lines.append(f"{emoji} {job.title}{score_part}{loc_part}{date_part}")
                lines.append(f"\U0001f517 [Apply]({job.url})")

            msg = _truncate("\n".join(lines))
            try:
                await bot.send_message(
                    chat_id=chat_id,
                    text=msg,
                    parse_mode="Markdown",
                    disable_web_page_preview=True,
                )
                sent_jobs.extend(job_list)
            except Exception as e:
                print(f"[notify] Send error for {company}: {e}")
            await asyncio.sleep(0.3)

    return sent_jobs