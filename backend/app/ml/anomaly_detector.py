"""Isolation Forest anomaly detection module for marketing KPIs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ..config import ANOMALY_MODEL_DIR
from ..database import utc_now_iso
from ..services.analytics import load_metrics_dataframe
from ..utils.metrics import (
    compute_cpa,
    compute_cpc,
    compute_cpm,
    compute_ctr,
    compute_roas,
    safe_divide,
)


def _explain_anomaly(metric: str, pct_change: float, campaign_name: str) -> str:
    direction = "drop" if pct_change < 0 else "spike"
    abs_pct = abs(pct_change)
    if metric == "CTR":
        return (
            f"{campaign_name} experienced a {abs_pct:.1f}% CTR {direction}, "
            "commonly linked to creative fatigue, audience saturation, or lowered ad relevance."
        )
    if metric == "Conversions":
        return (
            f"Conversions shifted by {pct_change:+.1f}% compared to the 14-day baseline, "
            "pointing to funnel friction, landing page drop-offs, or traffic quality shifts."
        )
    if metric == "ROAS":
        return (
            f"ROAS moved {pct_change:+.1f}% from baseline, indicating either rising acquisition costs "
            "or declining average order / lead value."
        )
    if metric == "CPC":
        return (
            f"Cost per click jumped {pct_change:+.1f}%, suggesting increased auction competition, "
            "narrowing audience pools, or declining quality score."
        )
    if metric == "CPA":
        return (
            f"Cost per acquisition rose {pct_change:+.1f}% above baseline due to lower conversion efficiency "
            "or higher click costs."
        )
    return (
        f"Ad spend shifted {pct_change:+.1f}% relative to recent pacing, indicating abnormal budget acceleration or bidding spikes."
    )


def detect_anomalies(
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    contamination: float = 0.06,
    db_path: Path | None = None,
    model_dir: Path | None = None,
) -> dict[str, Any]:
    """Run Isolation Forest on campaign daily aggregates to identify metric anomalies."""
    target_dir = model_dir or ANOMALY_MODEL_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    df = load_metrics_dataframe(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    if df.empty or len(df) < 10:
        return {
            "model_type": "IsolationForest",
            "total_evaluated_points": 0,
            "anomalies_detected": 0,
            "alerts": [],
            "timeline": [],
            "summary_by_metric": {},
        }

    # Aggregate daily metrics per campaign so anomalies are evaluated at campaign-day granularity
    daily = (
        df.groupby(["date", "campaign_id", "campaign_name", "platform"], as_index=False)
        .agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            ad_spend=("ad_spend", "sum"),
            revenue=("revenue", "sum"),
        )
        .sort_values(["campaign_id", "date"])
        .reset_index(drop=True)
    )

    daily["ctr"] = daily.apply(lambda r: compute_ctr(r["clicks"], r["impressions"]), axis=1)
    daily["cpc"] = daily.apply(lambda r: compute_cpc(r["ad_spend"], r["clicks"]), axis=1)
    daily["cpm"] = daily.apply(lambda r: compute_cpm(r["ad_spend"], r["impressions"]), axis=1)
    daily["cpa"] = daily.apply(lambda r: compute_cpa(r["ad_spend"], r["conversions"]), axis=1)
    daily["roas"] = daily.apply(lambda r: compute_roas(r["revenue"], r["ad_spend"]), axis=1)

    # Calculate shifted 14-day rolling baselines per campaign
    metrics_tracked = ["ctr", "conversions", "roas", "cpc", "cpa", "ad_spend"]
    for col in metrics_tracked:
        base_col = f"{col}_baseline"
        dev_col = f"{col}_dev"
        daily[base_col] = (
            daily.groupby("campaign_id")[col]
            .transform(lambda s: s.shift(1).rolling(window=14, min_periods=3).mean())
        )
        daily[base_col] = daily[base_col].fillna(daily.groupby("campaign_id")[col].transform("median"))
        daily[dev_col] = daily.apply(
            lambda r: safe_divide(r[col] - r[base_col], r[base_col], 0.0),
            axis=1,
        )

    feature_cols = [
        "ctr",
        "conversions",
        "roas",
        "cpc",
        "cpa",
        "ad_spend",
        "ctr_dev",
        "conversions_dev",
        "roas_dev",
        "cpc_dev",
        "cpa_dev",
        "ad_spend_dev",
    ]
    X = daily[feature_cols].replace([np.inf, -np.inf], 0.0).fillna(0.0).values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    iso = IsolationForest(
        n_estimators=150,
        contamination=min(0.20, max(0.02, float(contamination))),
        random_state=42,
    )
    preds = iso.fit_predict(X_scaled)
    scores = iso.decision_function(X_scaled)

    daily["is_anomaly"] = preds == -1
    daily["anomaly_score"] = np.round(-scores, 4)

    # Persist trained Isolation Forest artifacts
    joblib.dump({"model": iso, "scaler": scaler}, target_dir / "isolation_forest.joblib")

    alerts: list[dict[str, Any]] = []
    metric_label_map = {
        "ctr": "CTR",
        "conversions": "Conversions",
        "roas": "ROAS",
        "cpc": "CPC",
        "cpa": "CPA",
        "ad_spend": "Ad Spend",
    }

    # Evaluate adverse directional impact for each anomaly row
    for _, row in daily[daily["is_anomaly"]].iterrows():
        adverse_scores = {
            "ctr": max(0.0, -float(row["ctr_dev"])),
            "conversions": max(0.0, -float(row["conversions_dev"])),
            "roas": max(0.0, -float(row["roas_dev"])),
            "cpc": max(0.0, float(row["cpc_dev"])),
            "cpa": max(0.0, float(row["cpa_dev"])),
            "ad_spend": abs(float(row["ad_spend_dev"])),
        }
        primary_key = max(adverse_scores, key=lambda k: adverse_scores[k])
        if adverse_scores[primary_key] < 0.08:
            # Fallback to largest absolute deviation
            primary_key = max(
                metrics_tracked,
                key=lambda k: abs(float(row[f"{k}_dev"])),
            )

        prev_val = round(float(row[f"{primary_key}_baseline"]), 2)
        curr_val = round(float(row[primary_key]), 2)
        pct_change = round(safe_divide(curr_val - prev_val, prev_val, 0.0) * 100.0, 2)
        metric_name = metric_label_map[primary_key]

        abs_pct = abs(pct_change)
        if abs_pct >= 50.0 or float(row["anomaly_score"]) >= 0.14:
            severity = "Critical"
        elif abs_pct >= 28.0 or float(row["anomaly_score"]) >= 0.07:
            severity = "High"
        else:
            severity = "Medium"

        alerts.append(
            {
                "date": row["date"],
                "campaign_id": row["campaign_id"],
                "campaign_name": row["campaign_name"],
                "platform": row["platform"],
                "metric_affected": metric_name,
                "previous_performance": prev_val,
                "current_performance": curr_val,
                "percentage_change": pct_change,
                "severity": severity,
                "anomaly_score": float(row["anomaly_score"]),
                "possible_explanation": _explain_anomaly(
                    metric_name, pct_change, row["campaign_name"]
                ),
            }
        )

    alerts.sort(key=lambda x: (x["date"], x["anomaly_score"]), reverse=True)

    summary_by_metric: dict[str, int] = {}
    for a in alerts:
        m = a["metric_affected"]
        summary_by_metric[m] = summary_by_metric.get(m, 0) + 1

    timeline = [
        {
            "date": r["date"],
            "campaign_id": r["campaign_id"],
            "campaign_name": r["campaign_name"],
            "ctr": round(float(r["ctr"]), 2),
            "roas": round(float(r["roas"]), 2),
            "cpc": round(float(r["cpc"]), 2),
            "cpa": round(float(r["cpa"]), 2),
            "conversions": int(r["conversions"]),
            "ad_spend": round(float(r["ad_spend"]), 2),
            "is_anomaly": bool(r["is_anomaly"]),
            "anomaly_score": float(r["anomaly_score"]),
        }
        for _, r in daily.sort_values("date").iterrows()
    ]

    result = {
        "model_type": "IsolationForest",
        "evaluated_at": utc_now_iso(),
        "total_evaluated_points": int(len(daily)),
        "anomalies_detected": int(len(alerts)),
        "alerts": alerts,
        "timeline": timeline,
        "summary_by_metric": summary_by_metric,
    }
    (target_dir / "anomaly_summary.json").write_text(
        json.dumps({k: v for k, v in result.items() if k != "timeline"}, indent=2),
        encoding="utf-8",
    )
    return result
