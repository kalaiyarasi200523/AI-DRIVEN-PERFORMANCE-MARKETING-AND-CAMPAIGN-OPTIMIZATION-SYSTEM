"""Campaign management API routes."""

from __future__ import annotations

import uuid
from fastapi import APIRouter, HTTPException, Query

from ..database import db_session, utc_now_iso
from ..ml.anomaly_detector import detect_anomalies
from ..models.schemas import CampaignCreateRequest
from ..services.analytics import load_metrics_dataframe
from ..services.segmentation import get_segmented_campaigns

router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])


@router.get("")
def list_campaigns(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
):
    """List all campaigns with observed KPIs and performance segmentation."""
    seg = get_segmented_campaigns(
        days=days,
        start_date=start_date,
        end_date=end_date,
        platform=platform,
    )
    # Include any newly created campaigns that have zero daily rows yet
    with db_session() as conn:
        master_rows = [dict(r) for r in conn.execute("SELECT * FROM campaigns ORDER BY campaign_id").fetchall()]

    existing_ids = {c["campaign_id"] for c in seg["campaigns"]}
    for m in master_rows:
        if platform and platform.lower() != "all" and m["platform"] != platform:
            continue
        if m["campaign_id"] not in existing_ids:
            seg["campaigns"].append(
                {
                    **m,
                    "days_tracked": 0,
                    "total_impressions": 0,
                    "total_clicks": 0,
                    "total_conversions": 0,
                    "total_ad_spend": 0.0,
                    "total_revenue": 0.0,
                    "avg_ctr": 0.0,
                    "avg_cpc": 0.0,
                    "avg_cpm": 0.0,
                    "avg_cpa": 0.0,
                    "overall_roas": 0.0,
                    "segment": "Moderate Performing",
                    "status_color": "amber",
                    "health_label": "Awaiting Data",
                    "health_score": 50.0,
                    "trend_direction": "Stable",
                    "reasons": ["No daily metrics ingested yet."],
                }
            )
    return seg


@router.post("")
def create_campaign(payload: CampaignCreateRequest):
    """Create a new campaign entry in SQLite."""
    cid = payload.campaign_id.strip() if payload.campaign_id else f"CMP-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    with db_session() as conn:
        existing = conn.execute("SELECT 1 FROM campaigns WHERE campaign_id = ?", (cid,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Campaign ID {cid} already exists.")
        conn.execute(
            """
            INSERT INTO campaigns (
                campaign_id, campaign_name, platform, audience,
                campaign_type, budget, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                payload.campaign_name,
                payload.platform,
                payload.audience,
                payload.campaign_type,
                payload.budget,
                payload.status,
                now,
                now,
            ),
        )
    return {"status": "created", "campaign_id": cid}


@router.get("/{campaign_id}")
def get_campaign_details(
    campaign_id: str,
    days: int | None = Query(default=90, ge=1, le=365),
):
    """Return detailed metrics, daily trend, creatives, and anomalies for one campaign."""
    seg = get_segmented_campaigns(days=days)
    match = next((c for c in seg["campaigns"] if c["campaign_id"] == campaign_id), None)

    with db_session() as conn:
        master = conn.execute(
            "SELECT * FROM campaigns WHERE campaign_id = ?", (campaign_id,)
        ).fetchone()
    if not master:
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_id}' not found.")

    df = load_metrics_dataframe(days=days, campaign_id=campaign_id)
    daily_history = []
    creatives = []
    if not df.empty:
        grouped = df.groupby("date", as_index=False).agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            ad_spend=("ad_spend", "sum"),
            revenue=("revenue", "sum"),
        )
        for _, r in grouped.sort_values("date").iterrows():
            imp = int(r["impressions"])
            clk = int(r["clicks"])
            conv = int(r["conversions"])
            spend = round(float(r["ad_spend"]), 2)
            rev = round(float(r["revenue"]), 2)
            daily_history.append(
                {
                    "date": r["date"],
                    "impressions": imp,
                    "clicks": clk,
                    "conversions": conv,
                    "ad_spend": spend,
                    "revenue": rev,
                    "ctr": round((clk / imp * 100.0), 2) if imp > 0 else 0.0,
                    "roas": round((rev / spend), 2) if spend > 0 else 0.0,
                    "cpc": round((spend / clk), 2) if clk > 0 else 0.0,
                }
            )

        cr_df = df.groupby(["creative_text", "creative_type"], as_index=False).agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            ad_spend=("ad_spend", "sum"),
            revenue=("revenue", "sum"),
        )
        for _, r in cr_df.iterrows():
            imp = int(r["impressions"])
            clk = int(r["clicks"])
            spend = float(r["ad_spend"])
            rev = float(r["revenue"])
            creatives.append(
                {
                    "creative_text": r["creative_text"],
                    "creative_type": r["creative_type"],
                    "impressions": imp,
                    "clicks": clk,
                    "conversions": int(r["conversions"]),
                    "ctr": round((clk / imp * 100.0), 2) if imp > 0 else 0.0,
                    "roas": round((rev / spend), 2) if spend > 0 else 0.0,
                }
            )

    anomalies = detect_anomalies(days=days)
    campaign_anomalies = [a for a in anomalies["alerts"] if a["campaign_id"] == campaign_id]

    return {
        "campaign": match or dict(master),
        "daily_history": daily_history,
        "creatives": creatives,
        "anomalies": campaign_anomalies,
    }
