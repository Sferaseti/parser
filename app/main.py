"""
TED Tender Monitor SaaS Platform
Main FastAPI application
"""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path
import logging
import os

from .database import init_db, SessionLocal
from .api import auth, subscriptions, search, admin, user_settings

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Check if running on Vercel
IS_VERCEL = os.getenv('VERCEL') == '1'


def monitor_tenders_job():
    """Background job to monitor tenders - only for non-serverless environments"""
    if IS_VERCEL:
        logger.warning("Background jobs not supported in serverless environment")
        return

    logger.info("Running tender monitoring job...")
    from .services.tender_monitor import TenderMonitorService

    db = SessionLocal()
    try:
        monitor = TenderMonitorService(db)
        monitor.check_all_subscriptions()
    except Exception as e:
        logger.error(f"Error in tender monitoring job: {e}")
    finally:
        db.close()

def digest_job():
    """Check scheduled digests and send at configured times"""
    if IS_VERCEL:
        return
    from .services.digest_service import run_digest_once
    db = SessionLocal()
    try:
        import asyncio
        asyncio.run(run_digest_once(db))
    except Exception as e:
        logger.error(f"Error in digest job: {e}")
    finally:
        db.close()

# Global scheduler reference
scheduler = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    global scheduler

    # Startup
    logger.info("Starting TED Tender Monitor SaaS...")
    logger.info(f"Environment: {'Vercel Serverless' if IS_VERCEL else 'Local/Traditional Server'}")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Background scheduler only works in non-serverless environments
    if not IS_VERCEL:
        try:
            from apscheduler.schedulers.background import BackgroundScheduler
            from apscheduler.triggers.interval import IntervalTrigger

            scheduler = BackgroundScheduler()
            scheduler.add_job(
                monitor_tenders_job,
                trigger=IntervalTrigger(hours=1),
                id='tender_monitor',
                name='Monitor tenders for all subscriptions',
                replace_existing=True
            )
            scheduler.add_job(
                digest_job,
                trigger=IntervalTrigger(minutes=1),
                id='tender_digest',
                name='Send scheduled digests',
                replace_existing=True
            )
            scheduler.start()
            logger.info("Background scheduler started (checking every hour)")

            yield

            scheduler.shutdown()
        except Exception as e:
            logger.warning(f"Background scheduler not available: {e}")
            yield
    else:
        logger.info("Serverless mode: Background jobs disabled. Use Vercel Cron Jobs instead.")
        yield

    logger.info("Application shutdown")


# Create FastAPI app
app = FastAPI(
    title="TED Tender Monitor",
    description="SaaS platform for monitoring European tenders",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files and templates - use absolute paths for Vercel compatibility
BASE_DIR = Path(__file__).resolve().parent

static_dir = BASE_DIR / "static"
templates_dir = BASE_DIR / "templates"

# Only mount static files if directory exists
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
else:
    logger.warning(f"Static directory not found: {static_dir}")

templates = Jinja2Templates(directory=str(templates_dir))

# Include API routers
app.include_router(auth.router)
app.include_router(subscriptions.router)
app.include_router(search.router)
app.include_router(admin.router)
app.include_router(user_settings.router)


@app.get("/")
async def root(request: Request):
    """Homepage"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/subscriptions")
async def subscriptions_page(request: Request):
    """Subscriptions page"""
    return templates.TemplateResponse("subscriptions.html", {"request": request})


@app.get("/admin")
async def admin_page(request: Request):
    """Admin page - redirects to main page (admin section shown there)"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/settings")
async def settings_page(request: Request):
    """User settings page"""
    return templates.TemplateResponse("settings.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": "vercel" if IS_VERCEL else "local",
        "scheduler_running": scheduler.running if scheduler else False
    }


@app.post("/api/admin/trigger-monitoring")
async def trigger_monitoring_manually():
    """Manually trigger tender monitoring (for testing)"""
    monitor_tenders_job()
    return {"message": "Tender monitoring triggered"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
