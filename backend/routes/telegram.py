from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from backend.auth import get_current_user
from backend.models import get_db, User, UserConfig
from backend.telegram_bot import send_test_notification, process_update

router = APIRouter(prefix="/telegram")


class TestNotify(BaseModel):
    chat_id: str


@router.post("/webhook")
async def telegram_webhook(request: Request):
    """Receive Telegram updates via webhook. No auth — called by Telegram servers."""
    update_data = await request.json()
    await process_update(update_data)
    return {"ok": True}


@router.get("/setup-webhook")
async def re_setup_webhook(user=Depends(get_current_user)):
    """Force re-registration of the Telegram webhook. Debug endpoint — auth required."""
    from backend.telegram_bot import setup_webhook
    await setup_webhook()
    return {"status": "ok"}


@router.post("/test")
async def test_notification(
    data: TestNotify,
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Send a test Telegram message to verify the chat_id."""
    success = await send_test_notification(data.chat_id)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to send test notification. Check chat_id and bot token.")
    return {"status": "ok", "message": "Test notification sent!"}