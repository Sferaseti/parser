"""
Migration: Add date_from and date_to fields to Subscription model
"""

from sqlalchemy import create_engine, text
import os

# Get database URL from environment or use default
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./data/ted_monitor.db')

# Handle Heroku/Fly.io postgres URL format
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

engine = create_engine(DATABASE_URL)

def upgrade():
    """Add date_from and date_to columns to subscriptions table"""
    with engine.connect() as conn:
        # Check if columns already exist
        result = conn.execute(text("PRAGMA table_info(subscriptions)"))
        columns = [row[1] for row in result]

        if 'date_from' not in columns:
            conn.execute(text("ALTER TABLE subscriptions ADD COLUMN date_from VARCHAR"))
            print("✓ Added date_from column")
        else:
            print("✓ date_from column already exists")

        if 'date_to' not in columns:
            conn.execute(text("ALTER TABLE subscriptions ADD COLUMN date_to VARCHAR"))
            print("✓ Added date_to column")
        else:
            print("✓ date_to column already exists")

        conn.commit()
        print("Migration completed successfully!")

def downgrade():
    """Remove date_from and date_to columns (SQLite doesn't support DROP COLUMN easily)"""
    print("Downgrade not supported for SQLite. Manual intervention required.")

if __name__ == "__main__":
    print("Running migration: add_date_filters")
    upgrade()
