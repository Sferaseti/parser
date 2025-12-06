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


def init_db():
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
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
