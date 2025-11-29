"""
TED Tender Monitor SaaS Platform
Main FastAPI application
"""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from contextlib import asynccontextmanager
import logging

from .database import init_db, SessionLocal
from .api import auth, subscriptions, search
from .services.tender_monitor import TenderMonitorService

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global scheduler
scheduler = BackgroundScheduler()


def monitor_tenders_job():
    """Background job to monitor tenders"""
    logger.info("Running tender monitoring job...")

    db = SessionLocal()
    try:
        monitor = TenderMonitorService(db)
        monitor.check_all_subscriptions()
    except Exception as e:
        logger.error(f"Error in tender monitoring job: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting TED Tender Monitor SaaS...")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Start background scheduler
    scheduler.add_job(
        monitor_tenders_job,
        trigger=IntervalTrigger(hours=1),  # Run every hour
        id='tender_monitor',
        name='Monitor tenders for all subscriptions',
        replace_existing=True
    )
    scheduler.start()
    logger.info("Background scheduler started (checking every hour)")

    yield

    # Shutdown
    scheduler.shutdown()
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

# Static files and templates
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# Include API routers
app.include_router(auth.router)
app.include_router(subscriptions.router)
app.include_router(search.router)


@app.get("/")
async def root(request: Request):
    """Homepage"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "scheduler_running": scheduler.running
    }


@app.post("/api/admin/trigger-monitoring")
async def trigger_monitoring_manually():
    """Manually trigger tender monitoring (for testing)"""
    monitor_tenders_job()
    return {"message": "Tender monitoring triggered"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
