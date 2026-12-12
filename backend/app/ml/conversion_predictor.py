"""Random Forest conversion probability prediction and evaluation module."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ..config import CONVERSION_MODEL_DIR
from ..database import utc_now_iso
from ..services.analytics import load_metrics_dataframe
from ..utils.metrics import compute_cpc, compute_cpm, compute_ctr

NUMERIC_FEATURES = [
    "impressions",
    "clicks",
    "ctr",
    "cpc",
    "cpm",
    "ad_spend",
    "historical_conversions",
]
CATEGORICAL_FEATURES = [
    "audience",
    "platform",
    "campaign_type",
]

MODEL_LIMITATIONS = [
    "Trained on historical / synthetic campaign records; synthetic evaluation metrics do not represent proven real-world ad network accuracy.",
    "Predictions assume auction dynamics, landing page conversion rates, and audience composition remain comparable to the training window.",
    "Does not observe external factors such as competitor bidding wars, seasonal holidays, stockouts, or tracking pixel outages.",
    "Conversion probability scores represent statistical likelihoods rather than guaranteed conversions or revenue.",
]


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create strictly lagged historical_conversions to prevent target leakage."""
    work = df.copy()
    work = work.sort_values(["campaign_id", "creative_text", "date"]).reset_index(drop=True)

    # Shifted 7-day rolling mean of prior conversions per campaign
    daily_camp = (
        work.groupby(["campaign_id", "date"], as_index=False)["conversions"]
        .sum()
        .sort_values(["campaign_id", "date"])
    )
    daily_camp["historical_conversions"] = (
        daily_camp.groupby("campaign_id")["conversions"]
        .transform(lambda s: s.shift(1).rolling(window=7, min_periods=1).mean())
        .fillna(0.0)
    )

    work = work.merge(
        daily_camp[["campaign_id", "date", "historical_conversions"]],
        on=["campaign_id", "date"],
        how="left",
    )
    work["historical_conversions"] = work["historical_conversions"].fillna(0.0).round(2)
    return work


def train_conversion_model(
    db_path: Path | None = None,
    model_dir: Path | None = None,
) -> dict[str, Any]:
    """Train Random Forest Classifier with chronological split to prevent leakage."""
    target_dir = model_dir or CONVERSION_MODEL_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    df = load_metrics_dataframe(days=None, db_path=db_path)
    if df.empty or len(df) < 20:
        raise ValueError("Insufficient campaign records (minimum 20 rows required) to train ML model.")

    prepared = _prepare_features(df)
    prepared = prepared.sort_values("date").reset_index(drop=True)

    # Chronological 75/25 split by date to prevent future data leakage
    unique_dates = sorted(prepared["date"].unique())
    if len(unique_dates) >= 8:
        split_date = unique_dates[int(len(unique_dates) * 0.75)]
        train_df = prepared[prepared["date"] < split_date].copy()
        test_df = prepared[prepared["date"] >= split_date].copy()
    else:
        split_idx = int(len(prepared) * 0.75)
        train_df = prepared.iloc[:split_idx].copy()
        test_df = prepared.iloc[split_idx:].copy()

    if len(train_df) < 10 or len(test_df) < 4:
        split_idx = int(len(prepared) * 0.75)
        train_df = prepared.iloc[:split_idx].copy()
        test_df = prepared.iloc[split_idx:].copy()

    # Compute target threshold strictly from training data
    train_median_conv = float(train_df["conversions"].median())
    threshold = max(1.0, train_median_conv)
    y_train = (train_df["conversions"] >= threshold).astype(int)
    y_test = (test_df["conversions"] >= threshold).astype(int)

    # Fallback if single-class in train
    if y_train.nunique() < 2:
        train_mean = float(train_df["conversions"].mean())
        y_train = (train_df["conversions"] >= train_mean).astype(int)
        y_test = (test_df["conversions"] >= train_mean).astype(int)
        threshold = train_mean

    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X_train = train_df[feature_cols]
    X_test = test_df[feature_cols]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )

    clf = RandomForestClassifier(
        n_estimators=160,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
        class_weight="balanced",
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", clf),
        ]
    )
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    if len(pipeline.classes_) == 2:
        y_prob = pipeline.predict_proba(X_test)[:, 1]
    else:
        y_prob = np.ones(len(X_test)) if pipeline.classes_[0] == 1 else np.zeros(len(X_test))

    acc = round(float(accuracy_score(y_test, y_pred)), 4)
    prec = round(float(precision_score(y_test, y_pred, zero_division=0)), 4)
    rec = round(float(recall_score(y_test, y_pred, zero_division=0)), 4)
    f1 = round(float(f1_score(y_test, y_pred, zero_division=0)), 4)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist()

    roc_auc = None
    if y_test.nunique() == 2:
        roc_auc = round(float(roc_auc_score(y_test, y_prob)), 4)

    # Feature importances
    ohe = pipeline.named_steps["preprocessor"].named_transformers_["cat"]
    cat_names = list(ohe.get_feature_names_out(CATEGORICAL_FEATURES))
    all_feature_names = NUMERIC_FEATURES + cat_names
    importances = pipeline.named_steps["classifier"].feature_importances_
    feature_importance_list = sorted(
        [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in zip(all_feature_names, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:10]

    # Campaign-level recent conversion probability predictions
    campaign_predictions: list[dict[str, Any]] = []
    for cid, cdf in prepared.groupby("campaign_id"):
        recent = cdf.sort_values("date").tail(7)
        X_camp = recent[feature_cols]
        probs = (
            pipeline.predict_proba(X_camp)[:, 1]
            if len(pipeline.classes_) == 2
            else np.array([float(pipeline.classes_[0])])
        )
        avg_prob = round(float(np.mean(probs)) * 100.0, 2)
        first = recent.iloc[-1]
        campaign_predictions.append(
            {
                "campaign_id": cid,
                "campaign_name": first["campaign_name"],
                "platform": first["platform"],
                "audience": first["audience"],
                "campaign_type": first["campaign_type"],
                "predicted_high_conversion_prob": avg_prob,
                "predicted_label": "High Conversion Likelihood"
                if avg_prob >= 60.0
                else "Moderate Conversion Likelihood"
                if avg_prob >= 38.0
                else "Low Conversion Likelihood",
                "recent_avg_conversions": round(float(recent["conversions"].mean()), 1),
                "recent_ctr": round(float(recent["ctr"].mean()), 2),
                "recent_cpc": round(float(recent["cpc"].mean()), 2),
            }
        )

    report = {
        "model_type": "RandomForestClassifier",
        "trained_at": utc_now_iso(),
        "split_strategy": "Chronological 75% Train / 25% Test (zero future leakage)",
        "target_definition": f"High daily conversion output (>= {threshold:.1f} conversions/ad-row, derived solely from training median)",
        "train_samples": int(len(train_df)),
        "test_samples": int(len(test_df)),
        "total_samples": int(len(prepared)),
        "metrics": {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "roc_auc": roc_auc,
        },
        "confusion_matrix": {
            "labels": ["Low/Standard (0)", "High Conversion (1)"],
            "matrix": cm,
        },
        "feature_importances": feature_importance_list,
        "campaign_predictions": campaign_predictions,
        "limitations": MODEL_LIMITATIONS,
        "is_synthetic_evaluation": True,
    }

    joblib.dump(pipeline, target_dir / "rf_conversion_model.joblib")
    (target_dir / "evaluation_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def get_conversion_evaluation(
    db_path: Path | None = None,
    model_dir: Path | None = None,
    force_retrain: bool = False,
) -> dict[str, Any]:
    """Load cached evaluation report or train model if missing."""
    target_dir = model_dir or CONVERSION_MODEL_DIR
    report_path = target_dir / "evaluation_report.json"
    model_path = target_dir / "rf_conversion_model.joblib"

    if not force_retrain and report_path.exists() and model_path.exists():
        return json.loads(report_path.read_text(encoding="utf-8"))
    return train_conversion_model(db_path=db_path, model_dir=target_dir)


def predict_conversion_probability(
    impressions: int,
    clicks: int,
    ad_spend: float,
    audience: str,
    platform: str,
    campaign_type: str,
    historical_conversions: int,
    db_path: Path | None = None,
    model_dir: Path | None = None,
) -> dict[str, Any]:
    """Predict conversion probability for a single scenario using saved Random Forest model."""
    target_dir = model_dir or CONVERSION_MODEL_DIR
    model_path = target_dir / "rf_conversion_model.joblib"
    if not model_path.exists():
        train_conversion_model(db_path=db_path, model_dir=target_dir)

    pipeline = joblib.load(model_path)
    ctr = compute_ctr(clicks, impressions)
    cpc = compute_cpc(ad_spend, clicks)
    cpm = compute_cpm(ad_spend, impressions)

    input_df = pd.DataFrame(
        [
            {
                "impressions": impressions,
                "clicks": clicks,
                "ctr": ctr,
                "cpc": cpc,
                "cpm": cpm,
                "ad_spend": ad_spend,
                "historical_conversions": float(historical_conversions),
                "audience": audience,
                "platform": platform,
                "campaign_type": campaign_type,
            }
        ]
    )

    if len(pipeline.classes_) == 2:
        prob = float(pipeline.predict_proba(input_df)[0][1])
    else:
        prob = float(pipeline.classes_[0])

    prob_pct = round(prob * 100.0, 2)
    predicted_class = int(prob >= 0.5)

    # Conservative expected conversion band based on historical CVR and probability
    observed_cvr = (clicks * 0.035) if clicks > 0 else 0.0
    hist_anchor = float(historical_conversions)
    estimated_range_low = max(0, int(round(0.65 * (0.5 * hist_anchor + 0.5 * observed_cvr) * (0.7 + 0.6 * prob))))
    estimated_range_high = max(estimated_range_low + 1, int(round(1.25 * (0.5 * hist_anchor + 0.5 * observed_cvr) * (0.8 + 0.6 * prob))))

    return {
        "conversion_probability_pct": prob_pct,
        "predicted_tier": "High Conversion Likelihood"
        if prob_pct >= 60.0
        else "Moderate Conversion Likelihood"
        if prob_pct >= 38.0
        else "Low Conversion Likelihood",
        "predicted_class": predicted_class,
        "derived_inputs": {
            "ctr": ctr,
            "cpc": cpc,
            "cpm": cpm,
        },
        "estimated_conversion_range": {
            "low": estimated_range_low,
            "high": estimated_range_high,
        },
        "disclaimer": (
            "Probability is generated by a Random Forest model trained on historical/synthetic patterns. "
            "It is a statistical estimate and does not guarantee conversions or revenue."
        ),
    }
