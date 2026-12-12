"""Analytics and segmentation API routes."""

from __future__ import annotations

from fastapi import APIRouter, Query

from ..services.analytics import get_overview_analytics
from ..services.segmentation import get_segmented_campaigns

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def analytics_overview(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
    campaign_id: str | None = None,
):
    """Return portfolio KPIs, daily trends, campaign comparisons, and platform metrics."""
    effective_days = None if (start_date and end_date) else days
    return get_overview_analytics(
        days=effective_days,
        start_date=start_date,
        end_date=end_date,
        platform=platform,
        campaign_id=campaign_id,
    )


@router.get("/segmentation")
def analytics_segmentation(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
):
    """Return campaign segmentation (High, Moderate, Underperforming) with health & reasons."""
    effective_days = None if (start_date and end_date) else days
    return get_segmented_campaigns(
        days=effective_days,
        start_date=start_date,
        end_date=end_date,
        platform=platform,
    )
