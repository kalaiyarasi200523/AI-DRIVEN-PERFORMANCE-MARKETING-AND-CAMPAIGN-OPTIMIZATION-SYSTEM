"""ML prediction and Isolation Forest anomaly detection routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..database import db_session
from ..ml.anomaly_detector import detect_anomalies
from ..ml.conversion_predictor import (
    get_conversion_evaluation,
    predict_conversion_probability,
    train_conversion_model,
)
from ..models.schemas import MLPredictRequest

router = APIRouter(prefix="/api", tags=["ML & Anomalies"])


@router.get("/ml/evaluation")
def ml_evaluation(retrain: bool = Query(default=False)):
    """Return Random Forest evaluation metrics, confusion matrix, predictions, and limitations."""
    try:
        return get_conversion_evaluation(force_retrain=retrain)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ml/train")
def ml_train():
    """Explicitly retrain the Random Forest conversion prediction model."""
    try:
        return train_conversion_model()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ml/predict")
def ml_predict(payload: MLPredictRequest):
    """Predict conversion probability for custom campaign inputs."""
    try:
        return predict_conversion_probability(
            impressions=payload.impressions,
            clicks=payload.clicks,
            ad_spend=payload.ad_spend,
            audience=payload.audience,
            platform=payload.platform,
            campaign_type=payload.campaign_type,
            historical_conversions=payload.historical_conversions,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/anomalies")
def get_anomalies(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
    contamination: float | None = Query(default=None, ge=0.02, le=0.20),
):
    """Detect CTR, conversion, ROAS, CPC, CPA, and spend anomalies via Isolation Forest."""
    if contamination is None:
        with db_session() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = 'anomaly_contamination'"
            ).fetchone()
            contamination = float(row["value"]) if row else 0.06
    effective_days = None if (start_date and end_date) else days
    return detect_anomalies(
        days=effective_days,
        start_date=start_date,
        end_date=end_date,
        contamination=contamination,
    )
