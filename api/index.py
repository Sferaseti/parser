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

# Import FastAPI app
from app.main import app

# Vercel expects 'app' or 'handler' variable
# Using 'app' directly works with Vercel Python runtime
__all__ = ['app']
