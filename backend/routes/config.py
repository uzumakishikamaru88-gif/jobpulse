from fastapi import APIRouter, HTTPException, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime
from backend.auth import get_current_user
from backend.models import get_db, User, UserConfig, JobHistory
from backend.config import CURATED_COMPANIES, DEFAULT_KEYWORDS, TELEGRAM_BOT_USERNAME

router = APIRouter(prefix="/config")


def _utc_to_ist(hour: int) -> int:
    return (hour + 6) % 24


def _ist_to_utc(hour: int) -> int:
    return (hour - 6 + 24) % 24


@router.post("/resume-upload")
async def upload_resume(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload PDF resume — parse with pypdf, save raw bytes + extracted text."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    pdf_bytes = await file.read()
    if len(pdf_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Max file size is 5MB")

    import io
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join(p.extract_text() or "" for p in reader.pages).strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {e}")

    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if not config:
        config = UserConfig(user_id=user.id)
        db.add(config)

    config.resume_pdf = pdf_bytes
    config.resume_text = text
    db.commit()

    return {
        "status": "ok",
        "filename": file.filename,
        "text": text,
        "chars": len(text),
    }


@router.delete("/resume")
async def clear_resume(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete uploaded resume (text + PDF bytes)."""
    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if config:
        config.resume_text = ""
        config.resume_pdf = None
        db.commit()
    return {"status": "ok"}


@router.post("/generate-verify-token")
async def generate_verify_token(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a one-time token for Telegram chat ID verification."""
    import uuid
    from datetime import datetime, timedelta

    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if not config:
        config = UserConfig(user_id=user.id)
        db.add(config)

    token = uuid.uuid4().hex[:12]
    config.verify_token = token
    config.verify_token_expires = datetime.utcnow() + timedelta(minutes=10)
    db.commit()

    return {
        "token": token,
        "url": f"https://t.me/{TELEGRAM_BOT_USERNAME}?start={token}",
        "expires_in": 600,
    }


@router.post("/disconnect-telegram")
async def disconnect_telegram(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Unlink Telegram chat ID from account."""
    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if config:
        config.telegram_chat_id = ""
        config.verify_token = None
        config.verify_token_expires = None
        db.commit()
    return {"status": "ok"}


class ConfigUpdate(BaseModel):
    companies: list[str] | None = None
    keywords: list[str] | None = None
    frequency: int | None = None
    notify_hour_1: int | None = None
    notify_hour_2: int | None = None
    telegram_chat_id: str | None = None
    resume_text: str | None = None
    optional_zen_api_key: str | None = None
    max_days: int | None = None


class ResumeUpload(BaseModel):
    resume_text: str


@router.get("")
async def get_config(user=Depends(get_current_user), db: Session = Depends(get_db)):
    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if not config:
        config = UserConfig(user_id=user.id)
        db.add(config)
        db.commit()
        db.refresh(config)
    return {
        "companies": config.companies or [],
        "keywords": config.keywords or [],
        "frequency": config.frequency,
        "notify_hour_1": _utc_to_ist(config.notify_hour_1),
        "notify_hour_2": _utc_to_ist(config.notify_hour_2),
        "telegram_chat_id": config.telegram_chat_id or "",
        "telegram_verified": bool(config.telegram_chat_id),
        "verify_pending": bool(config.verify_token and config.verify_token_expires and config.verify_token_expires > datetime.utcnow()),
        "resume_text": config.resume_text or "",
        "optional_zen_api_key": config.optional_zen_api_key or "",
        "max_days": config.max_days,
    }


@router.put("")
async def update_config(
    update: ConfigUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    config = db.query(UserConfig).filter(UserConfig.user_id == user.id).first()
    if not config:
        config = UserConfig(user_id=user.id)
        db.add(config)

    if update.companies is not None:
        invalid = [c for c in update.companies if c not in CURATED_COMPANIES]
        if invalid:
            raise HTTPException(status_code=400, detail=f"Invalid companies: {invalid}")
        config.companies = update.companies

    if update.keywords is not None:
        config.keywords = [kw.strip().lower() for kw in update.keywords if kw.strip()]

    if update.frequency is not None:
        if update.frequency not in (1, 2):
            raise HTTPException(status_code=400, detail="Frequency must be 1 or 2")
        config.frequency = update.frequency

    if update.notify_hour_1 is not None:
        if not 0 <= update.notify_hour_1 <= 23:
            raise HTTPException(status_code=400, detail="Hour must be 0-23")
        config.notify_hour_1 = _ist_to_utc(update.notify_hour_1)

    if update.notify_hour_2 is not None:
        if not 0 <= update.notify_hour_2 <= 23:
            raise HTTPException(status_code=400, detail="Hour must be 0-23")
        config.notify_hour_2 = _ist_to_utc(update.notify_hour_2)

    if update.telegram_chat_id is not None:
        config.telegram_chat_id = update.telegram_chat_id.strip()

    if update.resume_text is not None:
        config.resume_text = update.resume_text.strip()

    if update.optional_zen_api_key is not None:
        config.optional_zen_api_key = update.optional_zen_api_key.strip()

    if update.max_days is not None:
        if not 1 <= update.max_days <= 90:
            raise HTTPException(status_code=400, detail="max_days must be 1-90")
        config.max_days = update.max_days

    db.commit()
    return {"status": "ok"}


@router.get("/companies")
async def list_companies():
    """Return the curated list of supported companies."""
    from backend.config import CURATED_COMPANIES as companies
    return {"companies": companies}


@router.get("/keywords/defaults")
async def list_default_keywords():
    return {"keywords": DEFAULT_KEYWORDS}