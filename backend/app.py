import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from backend.config import FRONTEND_URL, JWT_SECRET
from backend.models import init_db
from backend.telegram_bot import setup_webhook
from backend.routes.auth import router as auth_router
from backend.routes.config import router as config_router
from backend.routes.jobs import router as jobs_router
from backend.routes.telegram import router as telegram_router
from backend.routes.notify import router as notify_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    await setup_webhook()
    yield


app = FastAPI(
    title="JobPulse API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=JWT_SECRET,
    session_cookie="session",
    max_age=86400,
)

allowed_origins = [FRONTEND_URL, "http://localhost:3000", "http://127.0.0.1:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(config_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(telegram_router, prefix="/api")
app.include_router(notify_router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}