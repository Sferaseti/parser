#!/usr/bin/env python3
"""
Script to create admin and regular users for TED Tender Monitor
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal, engine, init_db
from app.models import User, Base
from app.auth import get_password_hash
from datetime import datetime


def create_user(db, email: str, username: str, password: str, company_name: str = None, is_admin: bool = False):
    """Create a new user"""

    # Check if user already exists
    existing_user = db.query(User).filter(
        (User.email == email) | (User.username == username)
    ).first()

    if existing_user:
        print(f"❌ User already exists: {username} ({email})")
        return None

    # Hash password
    hashed_password = get_password_hash(password)

    # Create user
    user = User(
        email=email,
        username=username,
        hashed_password=hashed_password,
        company_name=company_name,
        is_admin=is_admin,
        is_active=True,
        created_at=datetime.utcnow()
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    role = "👑 Admin" if is_admin else "👤 User"
    print(f"✅ {role} created: {username} ({email})")
    return user


def main():
    """Main function"""
    print("=" * 70)
    print("  TED Tender Monitor - Create Users")
    print("=" * 70)
    print()

    # Initialize database
    print("📊 Initializing database...")
    init_db()
    print("✅ Database initialized")
    print()

    # Create database session
    db = SessionLocal()

    try:
        # Create admin user
        print("Creating admin user...")
        admin = create_user(
            db=db,
            email="admin@ted-monitor.com",
            username="admin",
            password="Admin123!",
            company_name="TED Monitor Administration",
            is_admin=True
        )

        print()

        # Create regular user
        print("Creating regular user...")
        user = create_user(
            db=db,
            email="user@example.com",
            username="demo_user",
            password="User123!",
            company_name="Demo Company Ltd",
            is_admin=False
        )

        print()
        print("=" * 70)
        print("  👥 Users Created Successfully!")
        print("=" * 70)
        print()

        if admin:
            print("👑 ADMIN CREDENTIALS:")
            print(f"   Email:    admin@ted-monitor.com")
            print(f"   Username: admin")
            print(f"   Password: Admin123!")
            print()

        if user:
            print("👤 USER CREDENTIALS:")
            print(f"   Email:    user@example.com")
            print(f"   Username: demo_user")
            print(f"   Password: User123!")
            print()

        print("🌐 Login at: https://ted-tender-monitor.fly.dev/")
        print("📚 API Docs: https://ted-tender-monitor.fly.dev/docs")
        print()
        print("=" * 70)

    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
