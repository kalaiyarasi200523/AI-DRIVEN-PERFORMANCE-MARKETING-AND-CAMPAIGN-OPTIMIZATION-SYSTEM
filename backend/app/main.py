"""MarketMind AI FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_NAME, APP_TITLE, CORS_ORIGINS
from .ml.conversion_predictor import get_conversion_evaluation
from .routes import (
    analytics,
    campaigns,
    creatives_reports,
    ingestion,
    ml_anomalies,
    optimization,
    settings,
)
from .services.ingestion import ensure_seed_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite DB, seed 90-day synthetic data, and prepare ML model."""
    ensure_seed_data()
    try:
        get_conversion_evaluation()
    except Exception:
        pass
    yield


app = FastAPI(
    title=APP_NAME,
    description=APP_TITLE,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(campaigns.router)
app.include_router(ingestion.router)
app.include_router(analytics.router)
app.include_router(ml_anomalies.router)
app.include_router(optimization.router)
app.include_router(creatives_reports.router)
app.include_router(settings.router)


@app.get("/api/health")
def health_check():
    """Verify backend service availability."""
    return {
        "status": "healthy",
        "app": APP_NAME,
        "title": APP_TITLE,
    }
