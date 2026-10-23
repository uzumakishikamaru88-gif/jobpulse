from datetime import datetime
import time
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, DateTime, ForeignKey, JSON, LargeBinary
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from backend.config import DATABASE_URL


def _build_engine_url(url: str) -> str:
    url = url.replace("postgresql://", "postgresql+psycopg://")
    if "?" not in url:
        url += "?sslmode=require"
    return url


engine = create_engine(
    _build_engine_url(DATABASE_URL),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    connect_args={"connect_timeout": 10},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    google_id = Column(String, unique=True, nullable=True)
    email = Column(String, unique=True, nullable=False)
    name = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class UserConfig(Base):
    __tablename__ = "user_configs"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    companies = Column(JSONB, default=[])
    keywords = Column(JSONB, default=[])
    frequency = Column(Integer, default=1)
    notify_hour_1 = Column(Integer, default=3)
    notify_hour_2 = Column(Integer, default=12)
    telegram_chat_id = Column(String, default="")
    verify_token = Column(String, nullable=True)
    verify_token_expires = Column(DateTime, nullable=True)
    resume_text = Column(Text, default="")
    resume_pdf = Column(LargeBinary, nullable=True)
    optional_zen_api_key = Column(String, default="")
    max_days = Column(Integer, default=15)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ScrapeCache(Base):
    __tablename__ = "scrape_cache"
    id = Column(Integer, primary_key=True)
    url = Column(String, unique=True, nullable=False)
    company = Column(String, nullable=False)
    title = Column(String, nullable=False)
    location = Column(String, default="")
    posted_date = Column(String, default="")
    source = Column(String, default="")
    description = Column(Text, default="")
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class JobHistory(Base):
    __tablename__ = "job_history"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_url = Column(String, nullable=False)
    job_title = Column(String, nullable=False)
    company = Column(String, nullable=False)
    score = Column(Integer, default=0)
    location = Column(String, default="")
    sent_at = Column(DateTime, default=datetime.utcnow)
    feedback = Column(String(4), nullable=True)


def _run_migrations():
    """Run manual migrations for columns added after initial table creation."""
    from sqlalchemy import text
    with engine.connect() as conn:
        # resume_pdf column added to user_configs
        result = conn.execute(text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name='user_configs' AND column_name='resume_pdf'"
        ))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN resume_pdf BYTEA"))
            conn.commit()
            print("[db] Migration: added resume_pdf column to user_configs")

        # verify_token columns added to user_configs
        result = conn.execute(text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name='user_configs' AND column_name='verify_token'"
        ))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN verify_token TEXT"))
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN verify_token_expires TIMESTAMP"))
            conn.commit()
            print("[db] Migration: added verify_token columns to user_configs")

        # feedback column added to job_history
        result = conn.execute(text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name='job_history' AND column_name='feedback'"
        ))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE job_history ADD COLUMN feedback VARCHAR(4)"))
            conn.commit()
            print("[db] Migration: added feedback column to job_history")


def init_db(max_retries: int = 5, delay: int = 5):
    """Create tables, with retry on connection failure.

    On Render free tier, the DB connection might fail on cold start.
    Retry up to max_retries times with delay seconds between attempts.
    """
    for attempt in range(1, max_retries + 1):
        try:
            Base.metadata.create_all(engine)
            _run_migrations()
            print(f"[db] Tables ready (attempt {attempt})")
            return
        except Exception as e:
            print(f"[db] Init attempt {attempt}/{max_retries} failed: {e}")
            if attempt < max_retries:
                time.sleep(delay)
    print("[db] WARNING: Could not initialize tables — app will start but DB operations may fail")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()