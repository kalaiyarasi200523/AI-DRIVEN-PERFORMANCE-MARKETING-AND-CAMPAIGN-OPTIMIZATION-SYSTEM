"""End-to-end backend, ML, analytics, reporting, and API tests for MarketMind AI."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.ml.anomaly_detector import detect_anomalies  # noqa: E402
from app.ml.conversion_predictor import (  # noqa: E402
    predict_conversion_probability,
    train_conversion_model,
)
from app.services.analytics import get_overview_analytics  # noqa: E402
from app.services.budget_optimizer import optimize_budget  # noqa: E402
from app.services.creative_analysis import (  # noqa: E402
    analyze_and_store_creative_image,
    analyze_creatives_text,
)
from app.services.ingestion import generate_synthetic_dataset, ingest_csv_bytes  # noqa: E402
from app.services.recommendations import generate_recommendations  # noqa: E402
from app.services.reporting import generate_pdf_report  # noqa: E402
from app.services.segmentation import get_segmented_campaigns  # noqa: E402
from app.services.strategy import generate_campaign_strategy  # noqa: E402
from app.utils.metrics import calculate_all_metrics, compute_cpa, compute_cpc, compute_ctr, compute_roas  # noqa: E402


@pytest.fixture()
def isolated_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_marketmind.db"
    generate_synthetic_dataset(days=90, seed=42, reset_existing=True, db_path=db_file)
    return db_file


def test_zero_denominator_and_metric_math():
    assert compute_ctr(0, 0) == 0.0
    assert compute_cpc(1000.0, 0) == 0.0
    assert compute_cpa(1000.0, 0) == 0.0
    assert compute_roas(5000.0, 0.0) == 0.0

    m = calculate_all_metrics(
        impressions=10000,
        clicks=250,
        conversions=10,
        ad_spend=2500.0,
        revenue=10000.0,
    )
    assert m["ctr"] == 2.5
    assert m["cpc"] == 10.0
    assert m["cpm"] == 250.0
    assert m["cpa"] == 250.0
    assert m["roas"] == 4.0


def test_synthetic_90_day_dataset_and_scenarios(isolated_db: Path):
    csv_path = PROJECT_ROOT / "data" / "synthetic_campaign_data.csv"
    assert csv_path.exists()
    df = pd.read_csv(csv_path)
    assert df["Date"].nunique() >= 90
    assert set(df["Campaign Name"].unique()) == {
        "Brand Awareness Campaign",
        "Lead Generation Campaign",
        "Product Sales Campaign",
    }

    # Verify mathematical consistency in generated rows
    sample = df.iloc[0]
    expected_ctr = round((sample["Clicks"] / sample["Impressions"]) * 100.0, 4)
    assert abs(sample["CTR"] - expected_ctr) < 0.01


def test_csv_upload_validation_missing_values_and_dedup(isolated_db: Path):
    csv_text = (
        "Reporting starts,Campaign name,Amount spent,Impressions,Link clicks,Website purchases,Purchase conversion value\n"
        "2026-10-01,Holiday Promo Meta,1500,10000,300,12,6000\n"
        "2026-10-01,Holiday Promo Meta,1500,10000,300,12,6000\n"
        "2026-10-02,Holiday Promo Meta,1200,8000,,8,\n"
    )
    res = ingest_csv_bytes(
        csv_text.encode("utf-8"),
        filename="meta_export.csv",
        db_path=isolated_db,
    )
    assert res["platform_detected"] == "Meta Ads"
    assert res["rows_inserted"] == 2
    assert res["duplicates_skipped"] >= 1
    assert res["missing_values_filled"] >= 1

    with pytest.raises(ValueError):
        ingest_csv_bytes(b"BadCol1,BadCol2\n1,2\n", filename="bad.csv", db_path=isolated_db)


def test_analytics_and_segmentation(isolated_db: Path):
    overview = get_overview_analytics(days=30, db_path=isolated_db)
    assert overview["kpis"]["total_campaigns"] == 3
    assert overview["kpis"]["overall_roas"] > 0

    seg = get_segmented_campaigns(days=90, db_path=isolated_db)
    by_name = {c["campaign_name"]: c for c in seg["campaigns"]}
    assert by_name["Lead Generation Campaign"]["segment"] == "High Performing"
    assert by_name["Product Sales Campaign"]["segment"] == "Underperforming"
    assert len(by_name["Product Sales Campaign"]["reasons"]) >= 2


def test_ml_training_evaluation_and_prediction(isolated_db: Path, tmp_path: Path):
    model_dir = tmp_path / "conv_model"
    report = train_conversion_model(db_path=isolated_db, model_dir=model_dir)
    assert (model_dir / "rf_conversion_model.joblib").exists()
    assert (model_dir / "evaluation_report.json").exists()
    assert 0.0 <= report["metrics"]["accuracy"] <= 1.0
    assert len(report["confusion_matrix"]["matrix"]) == 2
    assert report["is_synthetic_evaluation"] is True

    pred = predict_conversion_probability(
        impressions=12000,
        clicks=360,
        ad_spend=2400.0,
        audience="Working Professionals",
        platform="Meta Ads",
        campaign_type="Lead Generation",
        historical_conversions=15,
        db_path=isolated_db,
        model_dir=model_dir,
    )
    assert 0.0 <= pred["conversion_probability_pct"] <= 100.0
    assert "does not guarantee" in pred["disclaimer"].lower()


def test_anomaly_detection_and_recommendations(isolated_db: Path, tmp_path: Path):
    anom_dir = tmp_path / "anom_model"
    anomalies = detect_anomalies(days=90, db_path=isolated_db, model_dir=anom_dir)
    assert anomalies["anomalies_detected"] >= 1
    assert (anom_dir / "isolation_forest.joblib").exists()
    first = anomalies["alerts"][0]
    assert "possible_explanation" in first and first["possible_explanation"]

    recs = generate_recommendations(days=90, db_path=isolated_db)
    assert recs["total_count"] >= 3
    for rec in recs["recommendations"]:
        assert rec["campaign_name"]
        assert rec["identified_problem"]
        assert rec["supporting_metrics"]
        assert rec["recommended_action"]
        assert rec["expected_impact"]
        assert rec["confidence_level"]
        assert rec["explanation"]


def test_budget_optimization_and_strategy(isolated_db: Path):
    budget = 200000.0
    opt = optimize_budget(
        total_budget=budget,
        min_allocation_pct=0.10,
        max_allocation_pct=0.60,
        days=90,
        db_path=isolated_db,
    )
    allocs = opt["allocations"]
    assert len(allocs) == 3
    total_allocated = round(sum(a["recommended_budget"] for a in allocs), 2)
    assert abs(total_allocated - budget) < 0.05
    for a in allocs:
        assert a["recommended_budget"] >= budget * 0.10 - 1.0
        assert a["recommended_budget"] <= budget * 0.60 + 1.0
        assert a["recommended_budget"] >= 0

    strat = generate_campaign_strategy(days=90, db_path=isolated_db)
    assert "Product Sales Campaign" in strat["executive_summary"]["underperforming_campaigns"]
    assert len(strat["decline_root_causes"]) >= 1


def test_creative_text_image_and_pdf_reporting(isolated_db: Path, tmp_path: Path):
    text_res = analyze_creatives_text(days=90, db_path=isolated_db)
    assert len(text_res["creatives"]) >= 6
    assert len(text_res["keyword_frequency"]) >= 3

    img = Image.new("RGB", (600, 600), color=(45, 95, 220))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    img_res = analyze_and_store_creative_image(
        content=buf.getvalue(),
        filename="unit_test_banner.png",
        campaign_id="CMP-102",
        db_path=isolated_db,
    )
    assert img_res["width"] == 600
    assert img_res["height"] == 600
    assert img_res["image_format"] == "PNG"

    report_dir = tmp_path / "pdfs"
    pdf_meta = generate_pdf_report(
        days=90,
        db_path=isolated_db,
        output_dir=report_dir,
    )
    pdf_file = Path(pdf_meta["file_path"])
    assert pdf_file.exists()
    assert pdf_file.stat().st_size > 2000


def test_fastapi_endpoints_end_to_end():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/analytics/overview?days=30").status_code == 200
        assert client.get("/api/analytics/segmentation?days=90").status_code == 200
        assert client.get("/api/campaigns").status_code == 200
        assert client.get("/api/campaigns/CMP-103").status_code == 200
        assert client.get("/api/ml/evaluation").status_code == 200
        assert client.get("/api/anomalies?days=90").status_code == 200
        assert client.get("/api/recommendations?days=90").status_code == 200
        opt_res = client.post(
            "/api/budget/optimize",
            json={"total_budget": 160000, "min_allocation_pct": 0.1, "max_allocation_pct": 0.6, "days": 90},
        )
        assert opt_res.status_code == 200
        assert client.get("/api/creatives/text-analysis").status_code == 200
        assert client.get("/api/strategy").status_code == 200
        rep_res = client.post("/api/reports/generate", json={"days": 90, "campaign_ids": []})
        assert rep_res.status_code == 200
        report_name = rep_res.json()["report_name"]
        dl_res = client.get(f"/api/reports/download/{report_name}")
        assert dl_res.status_code == 200
        assert dl_res.headers["content-type"] == "application/pdf"
