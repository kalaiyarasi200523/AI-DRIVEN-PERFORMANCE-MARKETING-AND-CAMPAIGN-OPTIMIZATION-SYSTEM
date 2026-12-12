"""Uncertainty-aware multi-campaign budget allocation optimizer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from .analytics import load_metrics_dataframe
from .segmentation import get_segmented_campaigns
from ..utils.metrics import compute_roas, safe_divide


def optimize_budget(
    total_budget: float | None = None,
    min_allocation_pct: float = 0.10,
    max_allocation_pct: float = 0.60,
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Recommend constrained, uncertainty-adjusted budget allocation across campaigns."""
    seg_data = get_segmented_campaigns(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    campaigns = seg_data["campaigns"]
    if not campaigns:
        return {
            "total_budget": 0.0,
            "current_total_budget": 0.0,
            "allocations": [],
            "portfolio_summary": {},
            "disclaimer": "No campaign data available for optimization.",
        }

    n = len(campaigns)
    current_total_budget = round(sum(float(c["budget"]) for c in campaigns), 2)
    target_budget = round(float(total_budget if total_budget and total_budget > 0 else current_total_budget), 2)

    # Ensure feasibility of min/max bounds
    eff_min_pct = min(max(0.0, float(min_allocation_pct)), 0.99 / n)
    eff_max_pct = max(min(1.0, float(max_allocation_pct)), 1.01 / n)
    if eff_min_pct > eff_max_pct:
        eff_min_pct = 1.0 / n
        eff_max_pct = 1.0 / n

    df = load_metrics_dataframe(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )

    # Calculate daily ROAS volatility per campaign for uncertainty penalty
    scores: list[float] = []
    uncertainty_metrics: dict[str, dict[str, float]] = {}

    for c in campaigns:
        cid = c["campaign_id"]
        roas = float(c["overall_roas"])
        recent_roas = float(c["recent_roas"])
        ctr = float(c["avg_ctr"])
        conv_trend = float(c["conversion_trend_pct"])

        roas_std = 0.35
        if not df.empty:
            cdf = df[df["campaign_id"] == cid]
            if not cdf.empty:
                daily_c = cdf.groupby("date", as_index=False).agg(
                    ad_spend=("ad_spend", "sum"),
                    revenue=("revenue", "sum"),
                )
                daily_roas = [
                    compute_roas(r["revenue"], r["ad_spend"])
                    for _, r in daily_c.iterrows()
                ]
                if len(daily_roas) >= 3:
                    roas_std = float(np.std(daily_roas))

        # Uncertainty-adjusted performance score:
        # Blends overall ROAS (45%), recent ROAS (35%), CTR efficiency (20%),
        # penalized by volatility (roas_std) and negative conversion trend.
        blended_roas = 0.55 * roas + 0.45 * recent_roas
        volatility_penalty = 1.0 / (1.0 + 0.35 * roas_std)
        trend_multiplier = max(0.45, min(1.30, 1.0 + (conv_trend / 150.0)))
        ctr_factor = max(0.5, min(1.4, ctr / 2.2))

        raw_score = max(0.15, blended_roas * volatility_penalty * trend_multiplier * (0.7 + 0.3 * ctr_factor))
        scores.append(raw_score)
        uncertainty_metrics[cid] = {
            "roas_std": round(roas_std, 2),
            "uncertainty_pct": round(min(45.0, max(8.0, safe_divide(roas_std, max(0.5, blended_roas)) * 100.0)), 1),
            "efficiency_score": round(raw_score, 3),
        }

    # Iterative water-filling projection onto simplex with [min_cap, max_cap] bounds
    min_cap = target_budget * eff_min_pct
    max_cap = target_budget * eff_max_pct
    weights = np.array(scores, dtype=float)
    weights = weights / weights.sum()
    alloc = weights * target_budget

    # Enforce box constraints while preserving exact sum == target_budget
    fixed = np.zeros(n, dtype=bool)
    for _ in range(n * 3):
        over = (~fixed) & (alloc > max_cap)
        under = (~fixed) & (alloc < min_cap)
        if not np.any(over) and not np.any(under):
            break
        if np.any(over):
            alloc[over] = max_cap
            fixed[over] = True
        if np.any(under):
            alloc[under] = min_cap
            fixed[under] = True
        remaining_budget = target_budget - alloc[fixed].sum()
        free_mask = ~fixed
        if not np.any(free_mask):
            break
        free_weights = weights[free_mask]
        if free_weights.sum() <= 0:
            alloc[free_mask] = remaining_budget / free_mask.sum()
        else:
            alloc[free_mask] = (free_weights / free_weights.sum()) * remaining_budget

    # Clean rounding to 2 decimals while guaranteeing exact sum == target_budget
    rounded_alloc = [round(max(0.0, float(x)), 2) for x in alloc]
    diff = round(target_budget - sum(rounded_alloc), 2)
    if abs(diff) > 0 and n > 0:
        # Apply penny/rupee rounding adjustment to highest-allocated campaign within cap
        idx_max = int(np.argmax(rounded_alloc))
        rounded_alloc[idx_max] = round(max(0.0, rounded_alloc[idx_max] + diff), 2)

    allocations: list[dict[str, Any]] = []
    projected_revenue_mid = 0.0
    projected_revenue_low = 0.0
    projected_revenue_high = 0.0
    baseline_projected_revenue = 0.0

    for i, c in enumerate(campaigns):
        cid = c["campaign_id"]
        existing_b = round(float(c["budget"]), 2)
        # Scale existing budget proportionally if user entered a different total budget
        baseline_b = (
            existing_b * (target_budget / current_total_budget)
            if current_total_budget > 0
            else target_budget / n
        )
        rec_b = rounded_alloc[i]
        delta = round(rec_b - existing_b, 2)
        increase = round(max(0.0, delta), 2)
        decrease = round(max(0.0, -delta), 2)
        roas = float(c["overall_roas"])
        recent_roas = float(c["recent_roas"])
        unc_pct = uncertainty_metrics[cid]["uncertainty_pct"]

        # Cautious diminishing-returns adjusted ROAS estimate (never linear guarantee)
        scale_ratio = safe_divide(rec_b, max(1.0, existing_b), 1.0)
        diminishing_factor = 1.0 - 0.12 * max(0.0, scale_ratio - 1.0)
        est_roas = max(0.4, (0.6 * roas + 0.4 * recent_roas) * diminishing_factor)
        est_rev_mid = rec_b * est_roas
        est_rev_low = est_rev_mid * (1.0 - unc_pct / 100.0)
        est_rev_high = est_rev_mid * (1.0 + (unc_pct * 0.7) / 100.0)

        projected_revenue_mid += est_rev_mid
        projected_revenue_low += est_rev_low
        projected_revenue_high += est_rev_high
        baseline_projected_revenue += baseline_b * roas

        if increase > 0:
            explanation = (
                f"Increase recommended (+₹{increase:,.0f}): {c['segment']} tier with {roas:.2f}x ROAS "
                f"and {c['conversion_trend_pct']:+.1f}% conversion momentum justifies higher share under {eff_max_pct*100:.0f}% cap."
            )
            impact = (
                f"Estimated directional lift of +{((scale_ratio - 1)*100*0.75):.1f}% in potential conversion capacity "
                f"(±{unc_pct:.0f}% uncertainty; subject to diminishing marginal returns, not guaranteed)."
            )
        elif decrease > 0:
            explanation = (
                f"Reduction recommended (-₹{decrease:,.0f}): {c['segment']} status ({recent_roas:.2f}x recent ROAS, "
                f"{c['conversion_trend_pct']:+.1f}% conversion trend) indicates capital is better deployed in stronger campaigns."
            )
            impact = (
                f"Reduces exposure to low-ROAS spend while preserving ₹{rec_b:,.0f} minimum floor ({eff_min_pct*100:.0f}%) "
                "for retargeting and testing recovery creatives."
            )
        else:
            explanation = "Maintain current allocation based on balanced risk-adjusted efficiency."
            impact = "Steady expected pacing within historical variance."

        allocations.append(
            {
                "campaign_id": cid,
                "campaign_name": c["campaign_name"],
                "platform": c["platform"],
                "audience": c["audience"],
                "segment": c["segment"],
                "existing_budget": existing_b,
                "recommended_budget": rec_b,
                "recommended_share_pct": round(safe_divide(rec_b, target_budget) * 100.0, 2),
                "budget_delta": delta,
                "budget_increase": increase,
                "budget_decrease": decrease,
                "current_roas": roas,
                "recent_roas": recent_roas,
                "uncertainty_pct": unc_pct,
                "efficiency_score": uncertainty_metrics[cid]["efficiency_score"],
                "expected_impact": impact,
                "optimization_explanation": explanation,
            }
        )

    projected_roas_mid = round(safe_divide(projected_revenue_mid, target_budget), 2)
    projected_roas_low = round(safe_divide(projected_revenue_low, target_budget), 2)
    projected_roas_high = round(safe_divide(projected_revenue_high, target_budget), 2)
    baseline_roas = round(safe_divide(baseline_projected_revenue, target_budget), 2)

    return {
        "total_budget": target_budget,
        "current_total_budget": current_total_budget,
        "constraints": {
            "min_allocation_pct": round(eff_min_pct * 100.0, 1),
            "max_allocation_pct": round(eff_max_pct * 100.0, 1),
            "min_budget_amount": round(min_cap, 2),
            "max_budget_amount": round(max_cap, 2),
        },
        "allocations": allocations,
        "portfolio_summary": {
            "baseline_weighted_roas": baseline_roas,
            "projected_roas_range": {
                "low": projected_roas_low,
                "mid": projected_roas_mid,
                "high": projected_roas_high,
            },
            "estimated_roas_delta_pct": round(
                safe_divide(projected_roas_mid - baseline_roas, baseline_roas) * 100.0, 2
            ),
        },
        "disclaimer": (
            "Budget optimization uses uncertainty-penalized historical ROAS and diversity bounds to suggest capital reallocation. "
            "Projected ROAS ranges are probabilistic estimates and do NOT guarantee future revenue or conversions."
        ),
    }
