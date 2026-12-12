"""Campaign performance analytics service."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from ..database import db_session
from ..utils.metrics import (
    compute_cpa,
    compute_cpc,
    compute_cpm,
    compute_ctr,
    compute_roas,
    safe_divide,
)


def load_metrics_dataframe(
    days: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
    campaign_id: str | None = None,
    db_path: Path | None = None,
) -> pd.DataFrame:
    """Load filtered daily metrics from SQLite into a Pandas DataFrame."""
    with db_session(db_path) as conn:
        query = "SELECT * FROM campaign_daily_metrics WHERE 1=1"
        params: list[Any] = []
        if platform and platform.lower() != "all":
            query += " AND platform = ?"
            params.append(platform)
        if campaign_id and campaign_id.lower() != "all":
            query += " AND campaign_id = ?"
            params.append(campaign_id)
        query += " ORDER BY date ASC, campaign_id ASC"
        rows = conn.execute(query, params).fetchall()

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame([dict(r) for r in rows])
    df["date_dt"] = pd.to_datetime(df["date"]).dt.date

    if start_date and end_date:
        s_dt = date.fromisoformat(start_date)
        e_dt = date.fromisoformat(end_date)
        df = df[(df["date_dt"] >= s_dt) & (df["date_dt"] <= e_dt)]
    elif days is not None and days > 0:
        max_dt = df["date_dt"].max()
        min_dt = max_dt - timedelta(days=days - 1)
        df = df[df["date_dt"] >= min_dt]

    return df.reset_index(drop=True)


def load_campaigns_table(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return all campaign master records."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM campaigns ORDER BY campaign_id ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def _aggregate_frame(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {
            "total_campaigns": 0,
            "total_budget": 0.0,
            "total_ad_spend": 0.0,
            "total_revenue": 0.0,
            "total_impressions": 0,
            "total_clicks": 0,
            "total_conversions": 0,
            "avg_ctr": 0.0,
            "avg_cpc": 0.0,
            "avg_cpm": 0.0,
            "avg_cpa": 0.0,
            "overall_roas": 0.0,
        }

    imp = int(df["impressions"].sum())
    clk = int(df["clicks"].sum())
    conv = int(df["conversions"].sum())
    spend = round(float(df["ad_spend"].sum()), 2)
    rev = round(float(df["revenue"].sum()), 2)
    unique_budgets = df.groupby("campaign_id")["budget"].first().sum()

    return {
        "total_campaigns": int(df["campaign_id"].nunique()),
        "total_budget": round(float(unique_budgets), 2),
        "total_ad_spend": spend,
        "total_revenue": rev,
        "total_impressions": imp,
        "total_clicks": clk,
        "total_conversions": conv,
        "avg_ctr": compute_ctr(clk, imp),
        "avg_cpc": compute_cpc(spend, clk),
        "avg_cpm": compute_cpm(spend, imp),
        "avg_cpa": compute_cpa(spend, conv),
        "overall_roas": compute_roas(rev, spend),
    }


def get_overview_analytics(
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    platform: str | None = None,
    campaign_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Compute dashboard KPIs, trends, campaign comparison, and platform comparison."""
    df = load_metrics_dataframe(
        days=days,
        start_date=start_date,
        end_date=end_date,
        platform=platform,
        campaign_id=campaign_id,
        db_path=db_path,
    )
    kpis = _aggregate_frame(df)

    # Also compute master budgets from campaigns table to keep current budget accurate
    campaigns_master = {c["campaign_id"]: c for c in load_campaigns_table(db_path)}
    if not df.empty and campaigns_master:
        active_ids = df["campaign_id"].unique().tolist()
        kpis["total_budget"] = round(
            sum(
                float(campaigns_master[cid]["budget"])
                for cid in active_ids
                if cid in campaigns_master
            ),
            2,
        )

    date_bounds = {
        "start": df["date"].min() if not df.empty else None,
        "end": df["date"].max() if not df.empty else None,
        "days_count": int(df["date"].nunique()) if not df.empty else 0,
    }

    # Daily aggregate trend
    daily_trends: list[dict[str, Any]] = []
    if not df.empty:
        grouped = df.groupby("date", as_index=False).agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            ad_spend=("ad_spend", "sum"),
            revenue=("revenue", "sum"),
        )
        for _, row in grouped.sort_values("date").iterrows():
            imp = int(row["impressions"])
            clk = int(row["clicks"])
            conv = int(row["conversions"])
            spend = round(float(row["ad_spend"]), 2)
            rev = round(float(row["revenue"]), 2)
            daily_trends.append(
                {
                    "date": row["date"],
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
            )

    # Per-campaign daily series for multi-line comparison charts
    campaign_daily_series: list[dict[str, Any]] = []
    if not df.empty:
        c_daily = df.groupby(["date", "campaign_id", "campaign_name"], as_index=False).agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            ad_spend=("ad_spend", "sum"),
            revenue=("revenue", "sum"),
        )
        by_date: dict[str, dict[str, Any]] = {}
        for _, row in c_daily.sort_values("date").iterrows():
            dt = row["date"]
            if dt not in by_date:
                by_date[dt] = {"date": dt}
            cname = row["campaign_name"]
            spend = float(row["ad_spend"])
            rev = float(row["revenue"])
            imp = int(row["impressions"])
            clk = int(row["clicks"])
            conv = int(row["conversions"])
            by_date[dt][f"{cname}_roas"] = compute_roas(rev, spend)
            by_date[dt][f"{cname}_ctr"] = compute_ctr(clk, imp)
            by_date[dt][f"{cname}_spend"] = round(spend, 2)
            by_date[dt][f"{cname}_conversions"] = conv
        campaign_daily_series = list(by_date.values())

    # Campaign comparison table
    campaign_comparison: list[dict[str, Any]] = []
    if not df.empty:
        for cid, cdf in df.groupby("campaign_id"):
            agg = _aggregate_frame(cdf)
            master = campaigns_master.get(cid, {})
            first_row = cdf.iloc[0]
            budget = float(master.get("budget", first_row["budget"]))

            # Trend: compare recent 30% of dates vs earlier 70%
            cdf_sorted = cdf.sort_values("date")
            unique_dates = cdf_sorted["date"].unique()
            split_idx = max(1, int(len(unique_dates) * 0.65))
            early_dates = set(unique_dates[:split_idx])
            recent_dates = set(unique_dates[split_idx:])
            early_df = cdf_sorted[cdf_sorted["date"].isin(early_dates)]
            recent_df = cdf_sorted[cdf_sorted["date"].isin(recent_dates)]

            early_agg = _aggregate_frame(early_df)
            recent_agg = _aggregate_frame(recent_df) if not recent_df.empty else early_agg

            roas_change_pct = round(
                safe_divide(
                    recent_agg["overall_roas"] - early_agg["overall_roas"],
                    early_agg["overall_roas"],
                )
                * 100.0,
                2,
            )
            ctr_change_pct = round(
                safe_divide(
                    recent_agg["avg_ctr"] - early_agg["avg_ctr"],
                    early_agg["avg_ctr"],
                )
                * 100.0,
                2,
            )
            early_conv_rate = safe_divide(early_agg["total_conversions"], max(1, len(early_dates)))
            recent_conv_rate = safe_divide(recent_agg["total_conversions"], max(1, len(recent_dates)))
            conversion_trend_pct = round(
                safe_divide(recent_conv_rate - early_conv_rate, early_conv_rate) * 100.0,
                2,
            )
            cpa_change_pct = round(
                safe_divide(
                    recent_agg["avg_cpa"] - early_agg["avg_cpa"],
                    early_agg["avg_cpa"],
                )
                * 100.0,
                2,
            )

            campaign_comparison.append(
                {
                    "campaign_id": cid,
                    "campaign_name": master.get("campaign_name", first_row["campaign_name"]),
                    "platform": master.get("platform", first_row["platform"]),
                    "audience": master.get("audience", first_row["audience"]),
                    "campaign_type": master.get("campaign_type", first_row["campaign_type"]),
                    "status": master.get("status", "Active"),
                    "budget": round(budget, 2),
                    "days_tracked": int(cdf["date"].nunique()),
                    **{k: v for k, v in agg.items() if k not in ("total_campaigns", "total_budget")},
                    "early_roas": early_agg["overall_roas"],
                    "recent_roas": recent_agg["overall_roas"],
                    "early_ctr": early_agg["avg_ctr"],
                    "recent_ctr": recent_agg["avg_ctr"],
                    "early_cpa": early_agg["avg_cpa"],
                    "recent_cpa": recent_agg["avg_cpa"],
                    "roas_change_pct": roas_change_pct,
                    "ctr_change_pct": ctr_change_pct,
                    "conversion_trend_pct": conversion_trend_pct,
                    "cpa_change_pct": cpa_change_pct,
                }
            )

    # Platform comparison
    platform_comparison: list[dict[str, Any]] = []
    if not df.empty:
        for plat, pdf in df.groupby("platform"):
            p_agg = _aggregate_frame(pdf)
            plat_budget = sum(
                float(campaigns_master.get(cid, {}).get("budget", 0.0))
                for cid in pdf["campaign_id"].unique()
            )
            platform_comparison.append(
                {
                    "platform": plat,
                    "campaigns_count": int(pdf["campaign_id"].nunique()),
                    "budget": round(plat_budget, 2),
                    **{k: v for k, v in p_agg.items() if k not in ("total_campaigns", "total_budget")},
                }
            )

    return {
        "kpis": kpis,
        "date_range": date_bounds,
        "daily_trends": daily_trends,
        "campaign_daily_series": campaign_daily_series,
        "campaign_comparison": campaign_comparison,
        "platform_comparison": platform_comparison,
    }
