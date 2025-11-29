"""
Vercel serverless function entry point
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app

# Export the app for Vercel
handler = app
