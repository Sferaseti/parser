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

try:
    # Import FastAPI app
    from app.main import app

    # For Vercel, we export the app directly - Vercel's Python runtime handles ASGI
    # No need for Mangum adapter
    # Vercel will call this as: from api.index import app

    # Also create handler for compatibility
    from mangum import Mangum
    handler = Mangum(app, lifespan="off")

except Exception as e:
    print(f"ERROR importing app: {e}")
    import traceback
    traceback.print_exc()
    raise
