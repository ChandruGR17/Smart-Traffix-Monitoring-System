"""
FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .core.config import settings
from .core.database import init_db
from .api import junctions, videos, analytics

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initialising Traffix API...")
    init_db()
    # Pre-load risk model on startup
    from .services.analysis_pipeline import get_risk_predictor
    get_risk_predictor()
    logger.info("Traffix API ready")
    yield
    logger.info("Shutting down Traffix API")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Traffix – AI-powered smart traffic safety API. "
        "Analyses CCTV footage for violations, near-misses and risk forecasting."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving for processed videos / thumbnails
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount(
    "/processed", StaticFiles(directory=str(settings.PROCESSED_DIR)), name="processed"
)

# Routers
app.include_router(junctions.router, prefix="/api/v1")
app.include_router(videos.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
