"""Revised Campaign Strategy service (Advanced Challenge module)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..ml.anomaly_detector import detect_anomalies
from ..ml.conversion_predictor import get_conversion_evaluation
from .budget_optimizer import optimize_budget
from .segmentation import get_segmented_campaigns


def generate_campaign_strategy(
    days: int | None = 90,
    total_budget: float | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Produce current vs. revised strategy distinguishing observed vs predicted outcomes."""
    seg_data = get_segmented_campaigns(days=days, db_path=db_path)
    campaigns = seg_data["campaigns"]
    budget_plan = optimize_budget(total_budget=total_budget, days=days, db_path=db_path)
    anomalies = detect_anomalies(days=days, db_path=db_path)
    ml_eval = get_conversion_evaluation(db_path=db_path)

    alloc_map = {a["campaign_id"]: a for a in budget_plan["allocations"]}
    pred_map = {p["campaign_id"]: p for p in ml_eval.get("campaign_predictions", [])}
    anom_map: dict[str, list[dict[str, Any]]] = {}
    for alert in anomalies["alerts"]:
        anom_map.setdefault(alert["campaign_id"], []).append(alert)

    underperforming = [c for c in campaigns if c["segment"] == "Underperforming"]
    top_performing = sorted(campaigns, key=lambda x: x["overall_roas"], reverse=True)

    decline_root_causes: list[dict[str, Any]] = []
    for uc in underperforming:
        cid = uc["campaign_id"]
        c_alerts = anom_map.get(cid, [])
        causes = [
            f"CTR dropped {uc['ctr_change_pct']:+.1f}% (early {uc['early_ctr']:.2f}% → recent {uc['recent_ctr']:.2f}%), signaling ad copy fatigue.",
            f"CPA escalated {uc['cpa_change_pct']:+.1f}% (early ₹{uc['early_cpa']:,.0f} → recent ₹{uc['recent_cpa']:,.0f}) due to rising CPC and lower CVR.",
            f"ROAS declined from {uc['early_roas']:.2f}x to {uc['recent_roas']:.2f}x ({uc['roas_change_pct']:+.1f}%).",
        ]
        if c_alerts:
            latest_a = c_alerts[0]
            causes.append(
                f"Isolation Forest flagged {len(c_alerts)} anomalies; latest on {latest_a['date']}: "
                f"{latest_a['metric_affected']} shifted {latest_a['percentage_change']:+.1f}%."
            )
        decline_root_causes.append(
            {
                "campaign_id": cid,
                "campaign_name": uc["campaign_name"],
                "platform": uc["platform"],
                "audience": uc["audience"],
                "causes": causes,
            }
        )

    campaign_strategies: list[dict[str, Any]] = []
    for c in campaigns:
        cid = c["campaign_id"]
        alloc = alloc_map.get(cid, {})
        pred = pred_map.get(cid, {})
        seg = c["segment"]

        if seg == "High Performing":
            revised_audience = f"Expand '{c['audience']}' via 1%–2% lookalikes & high-intent professional job titles."
            revised_creative = "Scale top-performing Video & Carousel assets; refresh testimonial hooks every 21 days."
            revised_bidding = "Increase monthly budget within risk cap; use Target CPA guardrails."
        elif seg == "Underperforming":
            revised_audience = f"Narrow '{c['audience']}' to high-intent cart abandoners & active shoppers; add negative keyword exclusions."
            revised_creative = "Retire fatigued static search/image copy; deploy fresh urgency + price-value comparison creatives."
            revised_bidding = "Reduce budget allocation to baseline testing floor; enforce strict max CPC caps until ROAS > 1.8x."
        else:
            revised_audience = f"Layer behavioral & affinity sub-segments within '{c['audience']}' to lift click intent."
            revised_creative = "A/B test problem-solution Video hooks against Display Banners and track assisted conversions."
            revised_bidding = "Hold budget steady; reallocate intra-campaign spend to highest-CTR creative placement."

        campaign_strategies.append(
            {
                "campaign_id": cid,
                "campaign_name": c["campaign_name"],
                "platform": c["platform"],
                "segment": seg,
                "observed_metrics": {
                    "data_type": "Observed (Historical)",
                    "budget": c["budget"],
                    "ad_spend": c["total_ad_spend"],
                    "revenue": c["total_revenue"],
                    "roas": c["overall_roas"],
                    "recent_roas": c["recent_roas"],
                    "ctr": c["avg_ctr"],
                    "cpa": c["avg_cpa"],
                    "conversions": c["total_conversions"],
                    "conversion_trend_pct": c["conversion_trend_pct"],
                },
                "predicted_and_recommended": {
                    "data_type": "Predicted / Recommended (Uncertain)",
                    "recommended_budget": alloc.get("recommended_budget", c["budget"]),
                    "budget_delta": alloc.get("budget_delta", 0.0),
                    "ml_conversion_probability_pct": pred.get("predicted_high_conversion_prob", 50.0),
                    "ml_tier": pred.get("predicted_label", "Moderate Conversion Likelihood"),
                    "uncertainty_pct": alloc.get("uncertainty_pct", 15.0),
                    "expected_impact": alloc.get("expected_impact", ""),
                },
                "current_strategy": {
                    "audience": c["audience"],
                    "budget": f"₹{c['budget']:,.0f}",
                    "focus": c["campaign_type"],
                    "status": c["health_label"],
                },
                "revised_strategy": {
                    "audience_adjustment": revised_audience,
                    "creative_adjustment": revised_creative,
                    "budget_and_bidding": revised_bidding,
                    "recommended_budget": f"₹{alloc.get('recommended_budget', c['budget']):,.0f}",
                },
            }
        )

    return {
        "executive_summary": {
            "total_campaigns": len(campaigns),
            "underperforming_count": len(underperforming),
            "top_campaign": top_performing[0]["campaign_name"] if top_performing else None,
            "underperforming_campaigns": [u["campaign_name"] for u in underperforming],
            "current_total_budget": budget_plan["current_total_budget"],
            "recommended_total_budget": budget_plan["total_budget"],
            "projected_portfolio_roas_range": budget_plan["portfolio_summary"]["projected_roas_range"],
        },
        "decline_root_causes": decline_root_causes,
        "campaign_strategies": campaign_strategies,
        "disclaimer": (
            "IMPORTANT: Observed historical metrics are factual aggregates from stored campaign records. "
            "Predicted conversion probabilities, budget impact estimates, and revised strategy outcomes carry statistical uncertainty "
            "and NEVER guarantee future conversions or revenue."
        ),
    }
