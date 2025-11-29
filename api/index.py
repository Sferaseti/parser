"""
Vercel serverless function entry point
"""
import sys
import os
from pathlib import Path

# Add project root to Python path
root_path = str(Path(__file__).parent.parent)
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Set VERCEL environment variable BEFORE importing app
os.environ['VERCEL'] = '1'

# Import FastAPI app
from app.main import app

# Export app for Vercel - Vercel's @vercel/python automatically detects and uses this
__all__ = ['app']
