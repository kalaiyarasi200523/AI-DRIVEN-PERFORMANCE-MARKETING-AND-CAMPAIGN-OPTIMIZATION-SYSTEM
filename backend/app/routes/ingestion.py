"""Data ingestion and synthetic dataset API routes."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..config import SYNTHETIC_CSV_PATH
from ..database import db_session
from ..ml.conversion_predictor import train_conversion_model
from ..models.schemas import GenerateDatasetRequest
from ..services.ingestion import generate_synthetic_dataset, ingest_csv_bytes

router = APIRouter(prefix="/api/ingestion", tags=["Ingestion"])


@router.post("/generate")
def generate_dataset_endpoint(payload: GenerateDatasetRequest):
    """Generate synthetic Google Ads & Meta Ads dataset and retrain ML model."""
    result = generate_synthetic_dataset(
        days=payload.days,
        seed=payload.seed,
        reset_existing=payload.reset_existing,
    )
    ml_report = train_conversion_model()
    return {
        **result,
        "ml_retrained": True,
        "ml_accuracy": ml_report["metrics"]["accuracy"],
    }


@router.post("/upload-csv")
async def upload_csv_endpoint(
    file: UploadFile = File(...),
    platform: str | None = Form(default=None),
):
    """Upload and ingest a Google Ads, Meta Ads, or unified campaign CSV."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")
    content = await file.read()
    try:
        result = ingest_csv_bytes(
            content=content,
            filename=file.filename,
            platform_hint=platform,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Retrain conversion model safely when new records are added
    if result["rows_inserted"] > 0:
        try:
            train_conversion_model()
        except ValueError:
            pass
    return result


@router.get("/logs")
def get_ingestion_logs():
    """Return historical CSV and synthetic dataset ingestion logs."""
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM ingestion_logs ORDER BY id DESC LIMIT 30"
        ).fetchall()
    return {"logs": [dict(r) for r in rows]}


@router.get("/export-synthetic")
def download_synthetic_csv():
    """Download the generated synthetic campaign CSV."""
    if not SYNTHETIC_CSV_PATH.exists():
        generate_synthetic_dataset(days=90)
    return FileResponse(
        path=str(SYNTHETIC_CSV_PATH),
        filename=SYNTHETIC_CSV_PATH.name,
        media_type="text/csv",
    )
