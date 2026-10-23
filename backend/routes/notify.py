"""Notify endpoint — triggered by external cron (cron-job.org) every hour.

Requires a secret token via ?token= query param to prevent abuse.
No user auth — the caller is cron-job.org, not a logged-in user.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from backend.models import get_db
from backend.config import NOTIFY_SECRET

router = APIRouter()


@router.get("/notify")
async def trigger_notifications(
    db: Session = Depends(get_db),
    token: str | None = None,
):
    if NOTIFY_SECRET and token != NOTIFY_SECRET:
        raise HTTPException(status_code=403, detail="Invalid notify token")

    from backend.scraper_runner import notify_all_users_for_hour

    current_hour = datetime.utcnow().hour
    result = await notify_all_users_for_hour(db, current_hour)

    return {
        "status": "ok",
        "hour_utc": current_hour,
        "users_checked": result["users_checked"],
        "users_notified": result["users_notified"],
        "total_jobs_sent": result["total_jobs_sent"],
    }