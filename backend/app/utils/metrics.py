"""Safe financial and marketing metric calculation helpers."""

from __future__ import annotations

from typing import Any


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default when denominator is zero or negative."""
    if denominator is None or denominator <= 0:
        return default
    return float(numerator) / float(denominator)


def compute_ctr(clicks: float, impressions: float) -> float:
    """CTR = (Clicks / Impressions) * 100."""
    return round(safe_divide(clicks, impressions) * 100.0, 4)


def compute_cpc(ad_spend: float, clicks: float) -> float:
    """CPC = Ad Spend / Clicks."""
    return round(safe_divide(ad_spend, clicks), 2)


def compute_cpm(ad_spend: float, impressions: float) -> float:
    """CPM = (Ad Spend / Impressions) * 1000."""
    return round(safe_divide(ad_spend, impressions) * 1000.0, 2)


def compute_cpa(ad_spend: float, conversions: float) -> float:
    """CPA = Ad Spend / Conversions."""
    return round(safe_divide(ad_spend, conversions), 2)


def compute_roas(revenue: float, ad_spend: float) -> float:
    """ROAS = Revenue / Ad Spend."""
    return round(safe_divide(revenue, ad_spend), 4)


def calculate_all_metrics(
    impressions: int | float,
    clicks: int | float,
    conversions: int | float,
    ad_spend: float,
    revenue: float,
) -> dict[str, float]:
    """Compute consistent derived metrics from base volume and spend figures."""
    imp = max(0, int(round(impressions)))
    clk = max(0, min(int(round(clicks)), imp)) if imp > 0 else 0
    conv = max(0, min(int(round(conversions)), clk)) if clk > 0 else 0
    spend = round(max(0.0, float(ad_spend)), 2)
    rev = round(max(0.0, float(revenue)), 2)

    return {
        "impressions": imp,
        "clicks": clk,
        "conversions": conv,
        "ad_spend": spend,
        "revenue": rev,
        "ctr": compute_ctr(clk, imp),
        "cpc": compute_cpc(spend, clk),
        "cpm": compute_cpm(spend, imp),
        "cpa": compute_cpa(spend, conv),
        "roas": compute_roas(rev, spend),
    }


def format_inr(value: float) -> str:
    """Format monetary values in INR with commas."""
    return f"₹{value:,.2f}"


def sanitize_float(val: Any, default: float = 0.0) -> float:
    """Convert arbitrary input to finite float safely."""
    try:
        f = float(val)
        if f != f or f in (float("inf"), float("-inf")):
            return default
        return f
    except (TypeError, ValueError):
        return default
