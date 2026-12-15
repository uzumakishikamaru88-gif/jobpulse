"""Telegram bot — webhook mode.

Commands:
  /start, /help        — Returns chat ID (for dashboard setup)
  /pause, /resume      — Toggle notifications
  /settings, /status   — Show current config
  /add company <name>  — Add company to tracking list
  /remove company <name> — Remove company
  /add keyword <word>  — Add search keyword
  /remove keyword <word> — Remove keyword
  /companies           — List all available companies
  /keywords            — Show current keywords
"""
import os
import httpx
from telegram import Bot

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

_bot: Bot | None = None


async def setup_webhook():
    global _bot
    if not TELEGRAM_BOT_TOKEN:
        print("[telegram] No bot token set — skipping webhook")
        return

    backend_url = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("BACKEND_URL") or "http://localhost:8000"
    webhook_url = f"{backend_url}/api/telegram/webhook"

    _bot = Bot(token=TELEGRAM_BOT_TOKEN)

    await _bot.delete_webhook(drop_pending_updates=True)
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook",
            params={"url": webhook_url},
        )
        print(f"[telegram] Webhook response: {r.json() if r.is_success else r.text}")


def _get_db():
    from backend.models import SessionLocal
    return SessionLocal()


def _get_curated_companies():
    from backend.config import CURATED_COMPANIES
    return CURATED_COMPANIES


async def _reply(chat_id: int, text: str):
    try:
        await _bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
    except Exception as e:
        print(f"[telegram] Reply error: {e}")


def _find_user_config(chat_id: int):
    from backend.models import UserConfig
    db = _get_db()
    try:
        return db.query(UserConfig).filter(UserConfig.telegram_chat_id == str(chat_id)).first()
    finally:
        db.close()


def _get_user_and_config(chat_id: int):
    from backend.models import User, UserConfig
    db = _get_db()
    try:
        config = db.query(UserConfig).filter(UserConfig.telegram_chat_id == str(chat_id)).first()
        if not config:
            return None, None
        user = db.query(User).filter(User.id == config.user_id).first()
        return user, config
    finally:
        db.close()


def _verify_and_link(token: str, chat_id: str) -> bool:
    """Verify a one-time token and link this chat_id to the user's account."""
    from datetime import datetime
    from backend.models import UserConfig
    db = _get_db()
    try:
        config = db.query(UserConfig).filter(
            UserConfig.verify_token == token,
            UserConfig.verify_token_expires > datetime.utcnow(),
        ).first()
        if not config:
            return False
        config.telegram_chat_id = chat_id
        config.verify_token = None
        config.verify_token_expires = None
        db.commit()
        return True
    finally:
        db.close()


async def process_update(update_data: dict):
    if not update_data or "update_id" not in update_data:
        return

    msg = update_data.get("message", {})
    text = (msg.get("text", "") or "").strip()
    chat_id = msg.get("chat", {}).get("id")
    if not chat_id:
        return

    lower = text.lower()

    # /start and /help — no auth needed
    if lower.startswith("/start") or lower.startswith("/help"):
        # Check for verification token: /start TOKEN123
        parts = text.split(None, 1)
        if len(parts) == 2:
            token = parts[1].strip()
            if token:
                linked = _verify_and_link(token, str(chat_id))
                if linked:
                    await _reply(chat_id, f"✅ Telegram linked! Your Chat ID: *{chat_id}*\n\nYou'll receive job alerts at your scheduled times. Use /settings to check your config.")
                    print(f"[telegram] Linked chat {chat_id} via token {token}")
                    return
                else:
                    await _reply(chat_id, "❌ Invalid or expired verification token. Go to the dashboard to generate a new one.")
                    return

        user_name = msg.get("from", {}).get("first_name", "there")
        reply = (
            f"Hi {user_name}!\n\n"
            f"Your Telegram Chat ID is: *{chat_id}*\n\n"
            f"Copy this ID and paste it in the dashboard settings "
            f"to receive job notifications.\n\n"
            f"*Commands:*\n"
            f"/settings — View your config\n"
            f"/pause — Stop notifications\n"
            f"/resume — Resume notifications\n"
            f"/add company <name> — Add company\n"
            f"/remove company <name> — Remove company\n"
            f"/add keyword <word> — Add keyword\n"
            f"/remove keyword <word> — Remove keyword\n"
            f"/companies — List available companies\n"
            f"/keywords — Show your keywords\n"
            f"/set time 9 — 1x/day at 9 AM IST\n"
            f"/set time 9 18 — 2x/day at 9 AM & 6 PM IST"
        )
        await _reply(chat_id, reply)
        return

    # All other commands require linked account
    config = _find_user_config(chat_id)
    if not config:
        await _reply(
            chat_id,
            "⚠️ Your Telegram is not linked to an account.\n\n"
            "Go to the dashboard → Settings → paste your Chat ID and save.\n\n"
            "Your Chat ID is: *" + str(chat_id) + "*",
        )
        return

    # Dispatch commands
    if lower == "/pause":
        await _handle_pause(chat_id, config.user_id)
    elif lower == "/resume":
        await _handle_resume(chat_id, config.user_id)
    elif lower in ("/settings", "/status"):
        await _handle_settings(chat_id, config)
    elif lower == "/companies":
        await _handle_list_companies(chat_id)
    elif lower == "/keywords":
        await _handle_list_keywords(chat_id, config)
    elif lower.startswith("/add "):
        await _handle_add(chat_id, config, text[5:].strip())
    elif lower.startswith("/remove "):
        await _handle_remove(chat_id, config, text[8:].strip())
    elif lower.startswith("/set time"):
        await _handle_set_time(chat_id, config, text[len("/set time"):].strip())
    elif lower.startswith("/set frequency"):
        await _handle_set_frequency(chat_id, config, text[len("/set frequency"):].strip())
    else:
        await _reply(chat_id, "Unknown command. Send /start to see available commands.")


# ── Command handlers ──────────────────────────────────────────

async def _handle_pause(chat_id: int, user_id: int):
    from backend.models import User
    db = _get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_active = False
            db.commit()
            await _reply(chat_id, "⏸ *Notifications paused.*\nYou won't receive job alerts until you /resume.")
        else:
            await _reply(chat_id, "⚠️ Account not found.")
    finally:
        db.close()


async def _handle_resume(chat_id: int, user_id: int):
    from backend.models import User
    db = _get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_active = True
            db.commit()
            await _reply(chat_id, "▶ *Notifications resumed.*\nYou'll get job alerts at your scheduled times.")
        else:
            await _reply(chat_id, "⚠️ Account not found.")
    finally:
        db.close()


async def _handle_settings(chat_id: int, config):
    from backend.models import User
    db = _get_db()
    try:
        user = db.query(User).filter(User.id == config.user_id).first()
    finally:
        db.close()

    companies = ", ".join(config.companies or []) or "None"
    keywords = ", ".join(config.keywords or []) or "None"
    freq = "2x/day" if config.frequency == 2 else "1x/day"
    h1_ist = (config.notify_hour_1 + 6) % 24
    h2_ist = (config.notify_hour_2 + 6) % 24
    times = f"{h1_ist}:00 IST" if config.frequency == 1 else f"{h1_ist}:00 & {h2_ist}:00 IST"
    status = "Active" if (user and user.is_active) else "Paused"

    await _reply(chat_id, (
        f"📋 *Your Settings*\n\n"
        f"*Companies:* {companies}\n"
        f"*Keywords:* {keywords}\n"
        f"*Frequency:* {freq} at {times}\n"
        f"*Max age:* {config.max_days} days\n"
        f"*Status:* {status}\n\n"
        f"/pause · /resume · /add company · /add keyword"
    ))


async def _handle_list_companies(chat_id: int):
    companies = _get_curated_companies()
    await _reply(chat_id, f"📋 *Available Companies ({len(companies)})*\n\n{', '.join(companies)}")


async def _handle_list_keywords(chat_id: int, config):
    kw = ", ".join(config.keywords or []) or "None"
    await _reply(chat_id, f"🔑 *Your Keywords*\n\n{kw}\n\n/add keyword <word> · /remove keyword <word>")


async def _handle_add(chat_id: int, config, raw: str):
    parts = raw.split(None, 1)
    if len(parts) < 2:
        await _reply(chat_id, "Usage:\n`/add company Amazon`\n`/add keyword python`")
        return

    target_type = parts[0].lower()
    value = parts[1].strip()

    if target_type == "company":
        companies = _get_curated_companies()
        match = [c for c in companies if c.lower() == value.lower()]
        if not match:
            await _reply(chat_id, f"❌ '{value}' is not in the curated list.\nUse /companies to see available options.")
            return
        name = match[0]
        current = set(config.companies or [])
        if name in current:
            await _reply(chat_id, f"⚠️ {name} is already in your tracking list.")
            return
        current.add(name)
        config.companies = sorted(current)
        await _save_and_reply(chat_id, config, f"✅ Added *{name}*. Now tracking: {', '.join(sorted(current))}")

    elif target_type == "keyword":
        kw = value.lower().strip()
        current = list(config.keywords or [])
        if kw in current:
            await _reply(chat_id, f"⚠️ '{kw}' is already in your keyword list.")
            return
        current.append(kw)
        config.keywords = current
        await _save_and_reply(chat_id, config, f"✅ Added '*{kw}*'. Keywords: {', '.join(current)}")

    else:
        await _reply(chat_id, "Usage:\n`/add company Amazon`\n`/add keyword python`")


async def _handle_remove(chat_id: int, config, raw: str):
    parts = raw.split(None, 1)
    if len(parts) < 2:
        await _reply(chat_id, "Usage:\n`/remove company Amazon`\n`/remove keyword python`")
        return

    target_type = parts[0].lower()
    value = parts[1].strip()

    if target_type == "company":
        current = list(config.companies or [])
        match = [c for c in current if c.lower() == value.lower()]
        if not match:
            await _reply(chat_id, f"❌ '{value}' is not in your tracking list.")
            return
        name = match[0]
        current.remove(name)
        config.companies = current
        remaining = ", ".join(current) if current else "None"
        await _save_and_reply(chat_id, config, f"✅ Removed *{name}*. Tracking: {remaining}")

    elif target_type == "keyword":
        kw = value.lower().strip()
        current = list(config.keywords or [])
        if kw not in current:
            await _reply(chat_id, f"❌ '{kw}' not found in your keywords. Use /keywords to see your list.")
            return
        current.remove(kw)
        config.keywords = current
        remaining = ", ".join(current) if current else "None"
        await _save_and_reply(chat_id, config, f"✅ Removed '*{kw}*'. Keywords: {remaining}")

    else:
        await _reply(chat_id, "Usage:\n`/remove company Amazon`\n`/remove keyword python`")


async def _handle_set_time(chat_id: int, config, raw: str):
    """Set notification time(s). /set time 9 → 1x/day at 9 AM IST. /set time 9 18 → 2x/day."""
    parts = raw.split()
    if not parts or parts[0] == "":
        h1_ist = (config.notify_hour_1 + 6) % 24
        h2_ist = (config.notify_hour_2 + 6) % 24
        freq = "once/day" if config.frequency == 1 else "twice/day"
        if config.frequency == 1:
            times = f"{h1_ist}:00 IST ({freq})"
        else:
            times = f"{h1_ist}:00 & {h2_ist}:00 IST ({freq})"
        await _reply(chat_id, f"🕐 *Current schedule:* {times}\n\n`/set time 9` — 1x/day at 9 AM IST\n`/set time 9 18` — 2x/day at 9 AM & 6 PM IST")
        return

    def _ist_to_utc(h):
        return (h - 6 + 24) % 24

    try:
        hours = [int(p) for p in parts[:2] if p]
    except ValueError:
        await _reply(chat_id, "❌ Hours must be numbers (0-23).\n`/set time 9` or `/set time 9 18`")
        return

    # Validate
    for h in hours:
        if h < 0 or h > 23:
            await _reply(chat_id, "❌ Hour must be between 0-23.\n`/set time 9` or `/set time 9 18`")
            return

    config.notify_hour_1 = _ist_to_utc(hours[0])
    if len(hours) >= 2:
        config.notify_hour_2 = _ist_to_utc(hours[1])
        config.frequency = 2
        await _save_and_reply(chat_id, config, f"✅ Notifications set to *{hours[0]}:00 & {hours[1]}:00 IST* (twice/day)")
    else:
        config.frequency = 1
        await _save_and_reply(chat_id, config, f"✅ Notification set to *{hours[0]}:00 IST* (once/day)")


async def _handle_set_frequency(chat_id: int, config, raw: str):
    """Set frequency only. /set frequency 1 or /set frequency 2."""
    raw = raw.strip()
    if raw not in ("1", "2"):
        await _reply(chat_id, f"Current: *{config.frequency}x/day*\n\n`/set frequency 1` — once/day\n`/set frequency 2` — twice/day")
        return

    new_freq = int(raw)
    if new_freq == config.frequency:
        await _reply(chat_id, f"Already set to *{new_freq}x/day*.")
        return

    config.frequency = new_freq
    h1_ist = (config.notify_hour_1 + 6) % 24
    h2_ist = (config.notify_hour_2 + 6) % 24
    if new_freq == 1:
        await _save_and_reply(chat_id, config, f"✅ Switched to *once/day* at {h1_ist}:00 IST.")
    else:
        await _save_and_reply(chat_id, config, f"✅ Switched to *twice/day* at {h1_ist}:00 & {h2_ist}:00 IST.")


async def _save_and_reply(chat_id: int, config, reply: str):
    db = _get_db()
    try:
        from backend.models import UserConfig
        db.merge(config)
        db.commit()
    finally:
        db.close()
    await _reply(chat_id, reply)


# ── Test notification ─────────────────────────────────────────

async def send_test_notification(chat_id: str) -> bool:
    if not TELEGRAM_BOT_TOKEN:
        return False
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    try:
        await bot.send_message(
            chat_id=chat_id,
            text="\u2705 Test notification from Job Scraper Bot! Your chat ID is configured correctly.",
        )
        return True
    except Exception as e:
        print(f"[telegram] Test notification error: {e}")
        return False