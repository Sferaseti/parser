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

# Simple ASGI to WSGI adapter for Vercel
from typing import Any, Dict

async def asgi_app(scope: Dict[str, Any], receive, send):
    """ASGI application wrapper"""
    await app(scope, receive, send)

# Vercel requires a handler function or WSGI app
# For ASGI apps like FastAPI, we need an adapter
try:
    from mangum import Mangum
    handler = Mangum(app, lifespan="off")
except ImportError:
    # Fallback if mangum not available
    handler = asgi_app
