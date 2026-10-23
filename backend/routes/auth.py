from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from backend.auth import oauth, create_jwt, get_current_user
from backend.models import get_db, User, UserConfig
from backend.config import FRONTEND_URL, GOOGLE_REDIRECT_URI

router = APIRouter(prefix="/auth")


@router.get("/google")
async def login_google(request: Request):
    redirect_uri = GOOGLE_REDIRECT_URI
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/callback")
async def google_callback(request: Request, db=Depends(get_db)):
    token = await oauth.google.authorize_access_token(request)
    userinfo = token.get("userinfo")
    if not userinfo:
        userinfo = await oauth.google.parse_id_token(request, token)

    email = userinfo.get("email")
    google_id = userinfo.get("sub")
    name = userinfo.get("name", "")

    if not email:
        raise HTTPException(status_code=400, detail="No email from Google")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, google_id=google_id, name=name)
        db.add(user)
        db.commit()
        db.refresh(user)
        default_config = UserConfig(
            user_id=user.id,
            companies=[],
            keywords=[],
            frequency=1,
            notify_hour_1=3,   # 9 AM IST → 3 UTC
            notify_hour_2=12,  # 6 PM IST → 12 UTC
            max_days=15,
        )
        db.add(default_config)
        db.commit()
    else:
        if not user.google_id:
            user.google_id = google_id
        user.name = name or user.name
        db.commit()

    jwt_token = create_jwt(user.id, user.email)
    response = RedirectResponse(url=f"{FRONTEND_URL}/dashboard?token={jwt_token}")
    return response


@router.get("/me")
async def get_me(user=Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "is_active": user.is_active,
    }


@router.put("/toggle-active")
async def toggle_active(
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Pause or resume notifications. Flips is_active."""
    user.is_active = not user.is_active
    db.commit()
    return {"is_active": user.is_active, "message": "Paused" if not user.is_active else "Resumed"}