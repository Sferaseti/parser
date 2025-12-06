"""
Recreate database with new schema
"""
import os
from app.database import engine
from app.models import Base

# Remove old database
db_path = "/data/saas_tenders.db"
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Removed old database: {db_path}")

# Create new schema
Base.metadata.create_all(bind=engine)
print("Database recreated with new schema including date_from and date_to columns")
