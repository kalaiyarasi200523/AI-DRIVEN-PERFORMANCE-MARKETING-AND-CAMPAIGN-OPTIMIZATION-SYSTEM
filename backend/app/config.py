"""Central configuration for MarketMind AI."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

APP_NAME = os.getenv("APP_NAME", "MarketMind AI")
APP_TITLE = os.getenv(
    "APP_TITLE",
    "AI-Driven Performance Marketing and Campaign Optimization System",
)
APP_ENV = os.getenv("APP_ENV", "development")

BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))
FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", "5173"))

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SYNTHETIC_CSV_PATH = PROJECT_ROOT / os.getenv(
    "SYNTHETIC_CSV_PATH", "data/synthetic_campaign_data.csv"
)
DATABASE_PATH = PROJECT_ROOT / os.getenv("DATABASE_PATH", "data/marketmind.db")

MODELS_DIR = PROJECT_ROOT / "models"
CONVERSION_MODEL_DIR = MODELS_DIR / "conversion_model"
ANOMALY_MODEL_DIR = MODELS_DIR / "anomaly_model"

REPORTS_DIR = PROJECT_ROOT / "reports"
GENERATED_REPORTS_DIR = REPORTS_DIR / "generated"
REPORT_TEMPLATES_DIR = REPORTS_DIR / "templates"

UPLOADS_DIR = PROJECT_ROOT / "uploads"
CURRENCY_SYMBOL = os.getenv("CURRENCY_SYMBOL", "₹")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(",")
    if origin.strip()
]


def ensure_directories() -> None:
    """Create required runtime directories inside the sparkdig root."""
    for directory in (
        DATA_DIR,
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        CONVERSION_MODEL_DIR,
        ANOMALY_MODEL_DIR,
        GENERATED_REPORTS_DIR,
        REPORT_TEMPLATES_DIR,
        UPLOADS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


ensure_directories()
