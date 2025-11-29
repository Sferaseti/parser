"""
Vercel serverless function entry point
"""
import sys
import os
from pathlib import Path
from mangum import Mangum

# Add project root to Python path
root_path = str(Path(__file__).parent.parent)
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Set VERCEL environment variable
os.environ['VERCEL'] = '1'

# Import FastAPI app
from app.main import app

# Wrap FastAPI app with Mangum for AWS Lambda/Vercel compatibility
handler = Mangum(app, lifespan="off")
