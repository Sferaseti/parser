#!/usr/bin/env python3
"""
TED Tender Monitor SaaS Platform
Launch script
"""

import uvicorn
import sys
from pathlib import Path

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    print("=" * 70)
    print("  TED TENDER MONITOR - SAAS PLATFORM")
    print("=" * 70)
    print("")
    print("Starting server...")
    print("Web Interface: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("")
    print("Background monitoring: Every 1 hour")
    print("")
    print("Press CTRL+C to stop")
    print("=" * 70)
    print("")

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
