"""
Database configuration and session management
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from .models import Base

# SQLite database - use /tmp for Vercel serverless
IS_VERCEL = os.getenv('VERCEL') == '1'
IS_FLY = os.path.exists('/data')  # Fly.io persistent volume

if IS_VERCEL:
    # In Vercel, use /tmp directory (ephemeral, but writable)
    DATABASE_URL = "sqlite:////tmp/saas_tenders.db"
elif IS_FLY:
    # On Fly.io, use persistent volume
    DATABASE_URL = "sqlite:////data/saas_tenders.db"
else:
    # Local development
    DATABASE_URL = "sqlite:///./saas_tenders.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # Needed for SQLite
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _table_exists(conn, table_name: str) -> bool:
    row = conn.exec_driver_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=:name",
        {"name": table_name}
    ).first()
    return row is not None


def _table_columns(conn, table_name: str) -> set[str]:
    rows = conn.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()
    return {r[1] for r in rows}


def _ensure_sqlite_schema():
    if not DATABASE_URL.startswith("sqlite:"):
        return
    migrations = {
        "users": {
            "trial_unlocked": "BOOLEAN DEFAULT 0",
            "preferred_language": "TEXT DEFAULT 'en'",
        },
        "subscriptions": {
            "date_from": "TEXT",
            "date_to": "TEXT",
            "notification_email": "TEXT",
            "telegram_username": "TEXT",
            "delivery_time": "TEXT",
            "delivery_timezone": "TEXT",
            "last_digest_date": "TEXT",
        },
        "user_preferences": {
            "attach_excel_email": "BOOLEAN DEFAULT 1",
            "attach_pdf_email": "BOOLEAN DEFAULT 1",
        },
    }
    with engine.begin() as conn:
        for table_name, columns in migrations.items():
            if not _table_exists(conn, table_name):
                continue
            existing = _table_columns(conn, table_name)
            for column_name, sql_type in columns.items():
                if column_name not in existing:
                    conn.exec_driver_sql(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {sql_type}"
                    )


def init_db():
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        _ensure_sqlite_schema()
    except Exception as e:
        print(f"WARNING: Failed to initialize database: {e}")
        # Don't raise - allow app to start even if DB init fails


def get_db() -> Generator[Session, None, None]:
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
