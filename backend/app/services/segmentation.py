"""Campaign performance segmentation service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .analytics import get_overview_analytics


def classify_campaign_segment(
    campaign: dict[str, Any],
    median_cpa: float,
) -> dict[str, Any]:
    """Classify a campaign into High, Moderate, or Underperforming with reasons."""
    roas = float(campaign.get("overall_roas", 0.0))
    ctr = float(campaign.get("avg_ctr", 0.0))
    cpa = float(campaign.get("avg_cpa", 0.0))
    conv_trend = float(campaign.get("conversion_trend_pct", 0.0))
    roas_change = float(campaign.get("roas_change_pct", 0.0))
    ctr_change = float(campaign.get("ctr_change_pct", 0.0))
    conversions = int(campaign.get("total_conversions", 0))

    # Weighted health score (0 to 100)
    roas_score = min(40.0, (roas / 4.5) * 40.0)
    ctr_score = min(25.0, (ctr / 3.5) * 25.0)
    cpa_ratio = (median_cpa / cpa) if cpa > 0 and median_cpa > 0 else 1.0
    cpa_score = min(20.0, max(2.0, cpa_ratio * 12.0))
    trend_score = max(0.0, min(15.0, 10.0 + (conv_trend * 0.2)))
    health_score = round(min(100.0, max(5.0, roas_score + ctr_score + cpa_score + trend_score)), 1)

    reasons: list[str] = []

    if roas >= 3.2:
        reasons.append(f"Strong overall ROAS of {roas:.2f}x exceeds the 3.0x high-efficiency benchmark.")
    elif roas >= 1.8:
        reasons.append(f"Moderate ROAS of {roas:.2f}x generates positive return with room to scale.")
    else:
        reasons.append(f"Low ROAS of {roas:.2f}x indicates inefficient ad spend relative to revenue.")

    if ctr >= 2.5:
        reasons.append(f"High audience engagement with {ctr:.2f}% average CTR.")
    elif ctr >= 1.4:
        reasons.append(f"Steady click-through engagement at {ctr:.2f}% CTR.")
    else:
        reasons.append(f"Weak {ctr:.2f}% CTR suggests creative fatigue or audience mismatch.")

    if conv_trend <= -18.0 or roas_change <= -18.0:
        reasons.append(
            f"Recent decline detected: conversions shifted {conv_trend:+.1f}% and ROAS shifted {roas_change:+.1f}%."
        )
    elif conv_trend >= 8.0:
        reasons.append(f"Positive momentum with conversions trending {conv_trend:+.1f}% in recent days.")
    else:
        reasons.append(f"Stable conversion velocity ({conv_trend:+.1f}% recent change) across {conversions} conversions.")

    if cpa > 0 and median_cpa > 0:
        if cpa > median_cpa * 1.25:
            reasons.append(f"CPA of ₹{cpa:,.0f} is {((cpa / median_cpa) - 1) * 100:.0f}% above portfolio median (₹{median_cpa:,.0f}).")
        elif cpa < median_cpa * 0.85:
            reasons.append(f"Cost-efficient CPA of ₹{cpa:,.0f}, well below portfolio median (₹{median_cpa:,.0f}).")

    if ctr_change <= -20.0:
        reasons.append(f"CTR dropped {ctr_change:.1f}% recently, signaling ad fatigue.")

    # Classification thresholds
    if roas >= 3.0 and ctr >= 2.2 and conv_trend > -15.0 and health_score >= 70.0:
        segment = "High Performing"
        status_color = "emerald"
        health_label = "Healthy & Scaling"
    elif roas < 1.65 or ctr < 1.35 or conv_trend <= -20.0 or health_score < 48.0:
        segment = "Underperforming"
        status_color = "rose"
        health_label = "At Risk / Declining"
    else:
        segment = "Moderate Performing"
        status_color = "amber"
        health_label = "Stable / Optimizable"

    trend_direction = (
        "Improving"
        if conv_trend >= 5.0 and roas_change >= 3.0
        else "Declining"
        if conv_trend <= -12.0 or roas_change <= -12.0
        else "Stable"
    )

    return {
        **campaign,
        "segment": segment,
        "status_color": status_color,
        "health_label": health_label,
        "health_score": health_score,
        "trend_direction": trend_direction,
        "reasons": reasons,
    }


def get_segmented_campaigns(
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Return all campaigns segmented into High, Moderate, and Underperforming tiers."""
    analytics = get_overview_analytics(
        days=days,
        start_date=start_date,
        end_date=end_date,
        platform=platform,
        db_path=db_path,
    )
    campaigns = analytics["campaign_comparison"]
    if not campaigns:
        return {
            "summary": {"High Performing": 0, "Moderate Performing": 0, "Underperforming": 0},
            "median_cpa": 0.0,
            "campaigns": [],
            "date_range": analytics["date_range"],
        }

    cpas = sorted([float(c["avg_cpa"]) for c in campaigns if float(c["avg_cpa"]) > 0])
    median_cpa = cpas[len(cpas) // 2] if cpas else 0.0

    segmented = [classify_campaign_segment(c, median_cpa) for c in campaigns]
    summary = {
        "High Performing": sum(1 for c in segmented if c["segment"] == "High Performing"),
        "Moderate Performing": sum(1 for c in segmented if c["segment"] == "Moderate Performing"),
        "Underperforming": sum(1 for c in segmented if c["segment"] == "Underperforming"),
    }

    return {
        "summary": summary,
        "median_cpa": round(median_cpa, 2),
        "campaigns": segmented,
        "date_range": analytics["date_range"],
    }
