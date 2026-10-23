from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.auth import get_current_user
from backend.models import get_db, ScrapeCache, UserConfig

router = APIRouter(prefix="/jobs")


@router.get("/latest")
async def latest_jobs(
    limit: int = 100,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the latest cached jobs for the user's selected companies."""
    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    user_companies = set(config.companies or []) if config else set()

    query = db.query(ScrapeCache).order_by(ScrapeCache.first_seen.desc())
    if user_companies:
        query = query.filter(ScrapeCache.company.in_(user_companies))
    items = query.limit(limit).all()
    return {
        "jobs": [
            {
                "title": j.title,
                "company": j.company,
                "location": j.location,
                "posted_date": j.posted_date,
                "url": j.url,
                "source": j.source,
            }
            for j in items
        ]
    }