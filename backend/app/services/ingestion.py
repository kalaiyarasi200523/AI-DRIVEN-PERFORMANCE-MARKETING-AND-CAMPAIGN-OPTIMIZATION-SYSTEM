"""Unified campaign data ingestion and synthetic dataset generation."""

from __future__ import annotations

import hashlib
import io
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..config import PROCESSED_DATA_DIR, RAW_DATA_DIR, SYNTHETIC_CSV_PATH, UPLOADS_DIR
from ..database import db_session, init_db, utc_now_iso
from ..utils.metrics import calculate_all_metrics, sanitize_float

REQUIRED_CSV_COLUMNS = [
    "Date",
    "Campaign ID",
    "Campaign Name",
    "Platform",
    "Audience",
    "Campaign Type",
    "Budget",
    "Impressions",
    "Clicks",
    "CPC",
    "CPM",
    "CTR",
    "Conversions",
    "CPA",
    "ROAS",
    "Ad Spend",
    "Revenue",
    "Creative Text",
    "Creative Type",
]

COLUMN_ALIASES: dict[str, list[str]] = {
    "date": ["date", "day", "reporting starts", "reporting start", "report date"],
    "campaign_id": ["campaign id", "campaign_id", "id", "ad campaign id"],
    "campaign_name": ["campaign name", "campaign_name", "campaign", "campaign title"],
    "platform": ["platform", "channel", "source platform", "ad network"],
    "audience": ["audience", "ad set name", "ad group", "target audience", "segment"],
    "campaign_type": ["campaign type", "campaign_type", "objective", "goal"],
    "budget": ["budget", "campaign budget", "daily budget", "monthly budget"],
    "impressions": ["impressions", "impr.", "impr", "views"],
    "clicks": ["clicks", "link clicks", "all clicks", "outbound clicks"],
    "conversions": [
        "conversions",
        "conv.",
        "results",
        "website purchases",
        "purchases",
        "leads",
    ],
    "ad_spend": [
        "ad spend",
        "ad_spend",
        "spend",
        "cost",
        "amount spent",
        "amount spent (inr)",
    ],
    "revenue": [
        "revenue",
        "conv. value",
        "conversion value",
        "purchase conversion value",
        "sales",
        "total revenue",
    ],
    "creative_text": [
        "creative text",
        "creative_text",
        "ad copy",
        "headline",
        "ad text",
        "body",
    ],
    "creative_type": [
        "creative type",
        "creative_type",
        "ad format",
        "format",
        "media type",
    ],
}


def _infer_campaign_type(campaign_name: str, explicit_type: str | None = None) -> str:
    if explicit_type and str(explicit_type).strip():
        return str(explicit_type).strip()
    lower = campaign_name.lower()
    if "awareness" in lower or "brand" in lower or "reach" in lower:
        return "Brand Awareness"
    if "lead" in lower or "signup" in lower or "demo" in lower:
        return "Lead Generation"
    return "Conversion / Sales"


def _make_campaign_id(campaign_name: str, platform: str) -> str:
    digest = hashlib.md5(f"{platform}:{campaign_name}".encode("utf-8")).hexdigest()[:6]
    return f"CMP-{digest.upper()}"


def generate_synthetic_dataset(
    days: int = 90,
    seed: int = 42,
    reset_existing: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Generate >= 90 days of mathematically consistent synthetic Google & Meta Ads data."""
    init_db(db_path)
    rng = np.random.default_rng(seed)
    end_dt = date.today()
    start_dt = end_dt - timedelta(days=days - 1)

    scenarios = [
        {
            "campaign_id": "CMP-101",
            "campaign_name": "Brand Awareness Campaign",
            "platform": "Google Ads",
            "audience": "Young Adults",
            "campaign_type": "Brand Awareness",
            "budget": 50000.0,
            "profile": "moderate",
            "creatives": [
                (
                    "Discover Bold Everyday Style | Shop New Arrivals Today",
                    "Display Banner",
                    1.05,
                ),
                (
                    "Upgrade Your Look with Youth Essentials — Explore Now",
                    "Video",
                    1.12,
                ),
            ],
        },
        {
            "campaign_id": "CMP-102",
            "campaign_name": "Lead Generation Campaign",
            "platform": "Meta Ads",
            "audience": "Working Professionals",
            "campaign_type": "Lead Generation",
            "budget": 80000.0,
            "profile": "high",
            "creatives": [
                (
                    "Accelerate Your Career Growth — Book Free Strategy Demo",
                    "Carousel",
                    1.08,
                ),
                (
                    "Save 10 Hours Weekly With Smart Automation | Sign Up Free",
                    "Video",
                    1.15,
                ),
            ],
        },
        {
            "campaign_id": "CMP-103",
            "campaign_name": "Product Sales Campaign",
            "platform": "Google Ads",
            "audience": "Online Shoppers",
            "campaign_type": "Conversion / Sales",
            "budget": 30000.0,
            "profile": "declining",
            "creatives": [
                (
                    "Big Discounts on Electronics — Buy Now",
                    "Search Ad",
                    0.88,
                ),
                (
                    "Limited Time Offer on Best-Selling Gadgets | Order Today",
                    "Image Ad",
                    0.96,
                ),
            ],
        },
    ]

    rows: list[dict[str, Any]] = []
    for day_idx in range(days):
        current_dt = start_dt + timedelta(days=day_idx)
        day_str = current_dt.isoformat()
        is_weekend = current_dt.weekday() >= 5
        progress = day_idx / max(1, days - 1)

        for sc in scenarios:
            daily_campaign_budget = sc["budget"] / 30.0
            n_creatives = len(sc["creatives"])
            for c_idx, (creative_text, creative_type, c_mult) in enumerate(
                sc["creatives"]
            ):
                base_share = 0.54 if c_idx == 0 else 0.46
                weekday_factor = 1.08 if is_weekend and sc["profile"] != "high" else 0.96 if is_weekend else 1.03

                if sc["profile"] == "moderate":
                    # Campaign A: stable moderate performance (~2.2x ROAS)
                    ad_spend = daily_campaign_budget * base_share * weekday_factor * rng.uniform(0.90, 1.12)
                    cpm_target = rng.uniform(165.0, 205.0)
                    impressions = max(600, int((ad_spend / cpm_target) * 1000))
                    ctr_rate = rng.uniform(0.0175, 0.0225) * c_mult
                    clicks = max(12, int(round(impressions * ctr_rate)))
                    cvr = rng.uniform(0.027, 0.036)
                    conversions = max(1, int(round(clicks * cvr)))
                    aov = rng.uniform(620.0, 740.0)
                    revenue = conversions * aov

                    # Mild anomaly around day -18
                    if day_idx == days - 18 and c_idx == 0:
                        ad_spend *= 1.55
                        clicks = max(10, int(clicks * 0.85))
                        conversions = max(1, int(conversions * 0.7))
                        revenue = conversions * aov

                elif sc["profile"] == "high":
                    # Campaign B: strong high performance (~4.5x ROAS), improving over time
                    growth_boost = 1.0 + 0.14 * progress
                    ad_spend = daily_campaign_budget * base_share * weekday_factor * rng.uniform(0.92, 1.10)
                    cpm_target = rng.uniform(195.0, 235.0)
                    impressions = max(900, int((ad_spend / cpm_target) * 1000))
                    ctr_rate = rng.uniform(0.030, 0.037) * c_mult * (1.0 + 0.08 * progress)
                    clicks = max(25, int(round(impressions * ctr_rate)))
                    cvr = rng.uniform(0.060, 0.076) * growth_boost
                    conversions = max(3, int(round(clicks * cvr)))
                    lead_value = rng.uniform(360.0, 440.0)
                    revenue = conversions * lead_value

                    # Brief conversion drop anomaly around day -24
                    if day_idx == days - 24 and c_idx == 1:
                        conversions = max(1, int(conversions * 0.35))
                        revenue = conversions * lead_value

                else:
                    # Campaign C: Low / Declining performance due to creative fatigue & rising CPC
                    decline_factor = 1.0 - 0.56 * max(0.0, (progress - 0.35) / 0.65)
                    cpc_inflation = 1.0 + 0.72 * max(0.0, (progress - 0.35) / 0.65)
                    ad_spend = daily_campaign_budget * base_share * weekday_factor * rng.uniform(0.94, 1.16)
                    cpm_target = rng.uniform(185.0, 245.0) * (1.0 + 0.25 * progress)
                    impressions = max(450, int((ad_spend / cpm_target) * 1000))
                    ctr_rate = rng.uniform(0.017, 0.022) * c_mult * decline_factor
                    clicks = max(5, int(round(impressions * ctr_rate)))
                    # Ensure CPC inflation reflects lower efficiency
                    if cpc_inflation > 1.2:
                        clicks = max(4, int(round(clicks / (0.85 + 0.15 * cpc_inflation))))
                    cvr = rng.uniform(0.025, 0.035) * max(0.45, decline_factor)
                    conversions = max(0, int(round(clicks * cvr)))
                    aov = rng.uniform(520.0, 640.0)
                    revenue = conversions * aov

                    # Inject distinct recent anomalies for Campaign C
                    if day_idx == days - 12 and c_idx == 0:
                        # Sudden CTR drop
                        clicks = max(2, int(clicks * 0.32))
                        conversions = 0
                        revenue = 0.0
                    elif day_idx == days - 7 and c_idx == 0:
                        # Abnormal spend + CPC spike
                        ad_spend *= 2.15
                        clicks = max(3, int(clicks * 0.55))
                        conversions = max(0, int(conversions * 0.4))
                        revenue = conversions * aov
                    elif day_idx == days - 3 and c_idx == 1:
                        # Sudden conversion & ROAS collapse
                        conversions = 0
                        revenue = 0.0

                computed = calculate_all_metrics(
                    impressions=impressions,
                    clicks=clicks,
                    conversions=conversions,
                    ad_spend=ad_spend,
                    revenue=revenue,
                )

                rows.append(
                    {
                        "Date": day_str,
                        "Campaign ID": sc["campaign_id"],
                        "Campaign Name": sc["campaign_name"],
                        "Platform": sc["platform"],
                        "Audience": sc["audience"],
                        "Campaign Type": sc["campaign_type"],
                        "Budget": round(sc["budget"], 2),
                        "Impressions": computed["impressions"],
                        "Clicks": computed["clicks"],
                        "CPC": computed["cpc"],
                        "CPM": computed["cpm"],
                        "CTR": computed["ctr"],
                        "Conversions": computed["conversions"],
                        "CPA": computed["cpa"],
                        "ROAS": computed["roas"],
                        "Ad Spend": computed["ad_spend"],
                        "Revenue": computed["revenue"],
                        "Creative Text": creative_text,
                        "Creative Type": creative_type,
                    }
                )

    df = pd.DataFrame(rows, columns=REQUIRED_CSV_COLUMNS)
    SYNTHETIC_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SYNTHETIC_CSV_PATH, index=False)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_DATA_DIR / "campaigns_processed.csv", index=False)

    now = utc_now_iso()
    with db_session(db_path) as conn:
        if reset_existing:
            conn.execute("DELETE FROM campaign_daily_metrics")
            conn.execute("DELETE FROM campaigns")

        for sc in scenarios:
            conn.execute(
                """
                INSERT INTO campaigns (
                    campaign_id, campaign_name, platform, audience,
                    campaign_type, budget, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                ON CONFLICT(campaign_id) DO UPDATE SET
                    campaign_name=excluded.campaign_name,
                    platform=excluded.platform,
                    audience=excluded.audience,
                    campaign_type=excluded.campaign_type,
                    budget=excluded.budget,
                    updated_at=excluded.updated_at
                """,
                (
                    sc["campaign_id"],
                    sc["campaign_name"],
                    sc["platform"],
                    sc["audience"],
                    sc["campaign_type"],
                    sc["budget"],
                    now,
                    now,
                ),
            )

        insert_rows = [
            (
                r["Date"],
                r["Campaign ID"],
                r["Campaign Name"],
                r["Platform"],
                r["Audience"],
                r["Campaign Type"],
                r["Budget"],
                r["Impressions"],
                r["Clicks"],
                r["CPC"],
                r["CPM"],
                r["CTR"],
                r["Conversions"],
                r["CPA"],
                r["ROAS"],
                r["Ad Spend"],
                r["Revenue"],
                r["Creative Text"],
                r["Creative Type"],
                "synthetic",
            )
            for r in rows
        ]
        conn.executemany(
            """
            INSERT OR REPLACE INTO campaign_daily_metrics (
                date, campaign_id, campaign_name, platform, audience,
                campaign_type, budget, impressions, clicks, cpc, cpm, ctr,
                conversions, cpa, roas, ad_spend, revenue,
                creative_text, creative_type, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            insert_rows,
        )

        conn.execute(
            """
            INSERT INTO ingestion_logs (
                filename, platform, rows_processed, rows_inserted,
                duplicates_skipped, missing_values_filled, status, details, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                SYNTHETIC_CSV_PATH.name,
                "Google Ads & Meta Ads",
                len(rows),
                len(rows),
                0,
                0,
                "success",
                f"Generated {days}-day synthetic dataset for 3 demonstration campaigns.",
                now,
            ),
        )

    return {
        "status": "success",
        "days": days,
        "campaigns_count": len(scenarios),
        "rows_generated": len(rows),
        "date_range": {"start": start_dt.isoformat(), "end": end_dt.isoformat()},
        "csv_path": str(SYNTHETIC_CSV_PATH),
    }


def _map_columns(df: pd.DataFrame) -> dict[str, str]:
    """Map raw CSV headers (Google Ads, Meta Ads, or Unified) to canonical names."""
    normalized = {col.strip().lower(): col for col in df.columns}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break
    return mapping


def _detect_platform(
    raw_df: pd.DataFrame,
    col_map: dict[str, str],
    platform_hint: str | None = None,
    filename: str = "",
) -> str:
    if platform_hint and platform_hint.strip().lower() in ("google ads", "meta ads"):
        return "Google Ads" if "google" in platform_hint.lower() else "Meta Ads"
    lower_cols = {c.strip().lower() for c in raw_df.columns}
    if "amount spent" in lower_cols or "reporting starts" in lower_cols or "link clicks" in lower_cols:
        return "Meta Ads"
    if "impr." in lower_cols or "conv. value" in lower_cols or "avg. cpc" in lower_cols:
        return "Google Ads"
    if "meta" in filename.lower() or "facebook" in filename.lower():
        return "Meta Ads"
    if "google" in filename.lower():
        return "Google Ads"
    return "Google Ads"


def ingest_csv_bytes(
    content: bytes,
    filename: str,
    platform_hint: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Validate, clean, deduplicate, and ingest a Google Ads or Meta Ads CSV."""
    init_db(db_path)
    if not content or not content.strip():
        raise ValueError("Uploaded CSV file is empty.")

    try:
        raw_df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise ValueError(f"Unable to parse CSV file: {exc}") from exc

    if raw_df.empty:
        raise ValueError("CSV contains headers but no data rows.")

    col_map = _map_columns(raw_df)
    missing_core = [c for c in ("date", "campaign_name") if c not in col_map]
    if missing_core:
        raise ValueError(
            f"CSV validation failed. Missing required column(s): {', '.join(missing_core)}. "
            "Supported formats: Unified CSV, Google Ads export, or Meta Ads export."
        )

    if not any(k in col_map for k in ("impressions", "clicks", "ad_spend")):
        raise ValueError(
            "CSV validation failed. Must contain at least one performance column "
            "(Impressions, Clicks, or Ad Spend)."
        )

    # Save raw file inside uploads/ and data/raw/
    safe_name = Path(filename or "uploaded_campaigns.csv").name
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / safe_name).write_bytes(content)
    (RAW_DATA_DIR / safe_name).write_bytes(content)

    default_platform = _detect_platform(raw_df, col_map, platform_hint, safe_name)
    missing_values_filled = 0
    invalid_dates_dropped = 0
    cleaned_rows: list[dict[str, Any]] = []

    for _, raw_row in raw_df.iterrows():
        raw_date = raw_row[col_map["date"]]
        parsed_dt = pd.to_datetime(raw_date, errors="coerce")
        if pd.isna(parsed_dt):
            invalid_dates_dropped += 1
            continue
        date_str = parsed_dt.date().isoformat()

        raw_name = raw_row[col_map["campaign_name"]]
        if pd.isna(raw_name) or not str(raw_name).strip():
            campaign_name = "Unnamed Campaign"
            missing_values_filled += 1
        else:
            campaign_name = str(raw_name).strip()

        if "platform" in col_map and not pd.isna(raw_row[col_map["platform"]]):
            plat_val = str(raw_row[col_map["platform"]]).strip()
            if "meta" in plat_val.lower() or "facebook" in plat_val.lower():
                platform = "Meta Ads"
            elif "google" in plat_val.lower():
                platform = "Google Ads"
            else:
                platform = plat_val
        else:
            platform = default_platform
            if "platform" in col_map:
                missing_values_filled += 1

        if "campaign_id" in col_map and not pd.isna(raw_row[col_map["campaign_id"]]):
            campaign_id = str(raw_row[col_map["campaign_id"]]).strip()
        else:
            campaign_id = _make_campaign_id(campaign_name, platform)

        if "audience" in col_map and not pd.isna(raw_row[col_map["audience"]]):
            audience = str(raw_row[col_map["audience"]]).strip()
        else:
            audience = "General Audience"
            missing_values_filled += 1

        explicit_type = (
            str(raw_row[col_map["campaign_type"]]).strip()
            if "campaign_type" in col_map and not pd.isna(raw_row[col_map["campaign_type"]])
            else None
        )
        campaign_type = _infer_campaign_type(campaign_name, explicit_type)

        def get_num(key: str, default: float = 0.0) -> float:
            nonlocal missing_values_filled
            if key not in col_map:
                return default
            val = raw_row[col_map[key]]
            if pd.isna(val) or str(val).strip() == "":
                missing_values_filled += 1
                return default
            if isinstance(val, str):
                cleaned = val.replace("₹", "").replace("$", "").replace(",", "").strip()
                return sanitize_float(cleaned, default)
            return sanitize_float(val, default)

        impressions = int(round(get_num("impressions", 0.0)))
        clicks = int(round(get_num("clicks", 0.0)))
        conversions = int(round(get_num("conversions", 0.0)))
        ad_spend = get_num("ad_spend", 0.0)
        revenue = get_num("revenue", 0.0)
        budget = get_num("budget", max(ad_spend * 30.0, 25000.0))

        if "creative_text" in col_map and not pd.isna(raw_row[col_map["creative_text"]]):
            creative_text = str(raw_row[col_map["creative_text"]]).strip()
        else:
            creative_text = f"{campaign_name} Standard Ad Copy"
            missing_values_filled += 1

        if "creative_type" in col_map and not pd.isna(raw_row[col_map["creative_type"]]):
            creative_type = str(raw_row[col_map["creative_type"]]).strip()
        else:
            creative_type = "Search Ad" if platform == "Google Ads" else "Image Ad"
            missing_values_filled += 1

        metrics = calculate_all_metrics(
            impressions=impressions,
            clicks=clicks,
            conversions=conversions,
            ad_spend=ad_spend,
            revenue=revenue,
        )

        cleaned_rows.append(
            {
                "date": date_str,
                "campaign_id": campaign_id,
                "campaign_name": campaign_name,
                "platform": platform,
                "audience": audience,
                "campaign_type": campaign_type,
                "budget": round(budget, 2),
                **metrics,
                "creative_text": creative_text,
                "creative_type": creative_type,
            }
        )

    if not cleaned_rows:
        raise ValueError("No valid rows remained after date parsing and validation.")

    # Deduplicate inside uploaded file
    seen_keys: set[tuple[str, str, str]] = set()
    unique_rows: list[dict[str, Any]] = []
    duplicates_skipped = 0
    for row in cleaned_rows:
        key = (row["date"], row["campaign_id"], row["creative_text"])
        if key in seen_keys:
            duplicates_skipped += 1
            continue
        seen_keys.add(key)
        unique_rows.append(row)

    now = utc_now_iso()
    rows_inserted = 0
    with db_session(db_path) as conn:
        # Upsert campaign master records
        seen_campaigns: dict[str, dict[str, Any]] = {}
        for r in unique_rows:
            seen_campaigns[r["campaign_id"]] = r
        for cid, r in seen_campaigns.items():
            conn.execute(
                """
                INSERT INTO campaigns (
                    campaign_id, campaign_name, platform, audience,
                    campaign_type, budget, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                ON CONFLICT(campaign_id) DO UPDATE SET
                    campaign_name=excluded.campaign_name,
                    platform=excluded.platform,
                    audience=excluded.audience,
                    campaign_type=excluded.campaign_type,
                    budget=excluded.budget,
                    updated_at=excluded.updated_at
                """,
                (
                    cid,
                    r["campaign_name"],
                    r["platform"],
                    r["audience"],
                    r["campaign_type"],
                    r["budget"],
                    now,
                    now,
                ),
            )

        for r in unique_rows:
            exists = conn.execute(
                """
                SELECT 1 FROM campaign_daily_metrics
                WHERE date = ? AND campaign_id = ? AND creative_text = ?
                """,
                (r["date"], r["campaign_id"], r["creative_text"]),
            ).fetchone()
            if exists:
                duplicates_skipped += 1
                continue

            conn.execute(
                """
                INSERT INTO campaign_daily_metrics (
                    date, campaign_id, campaign_name, platform, audience,
                    campaign_type, budget, impressions, clicks, cpc, cpm, ctr,
                    conversions, cpa, roas, ad_spend, revenue,
                    creative_text, creative_type, source
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["date"],
                    r["campaign_id"],
                    r["campaign_name"],
                    r["platform"],
                    r["audience"],
                    r["campaign_type"],
                    r["budget"],
                    r["impressions"],
                    r["clicks"],
                    r["cpc"],
                    r["cpm"],
                    r["ctr"],
                    r["conversions"],
                    r["cpa"],
                    r["roas"],
                    r["ad_spend"],
                    r["revenue"],
                    r["creative_text"],
                    r["creative_type"],
                    f"csv:{safe_name}",
                ),
            )
            rows_inserted += 1

        conn.execute(
            """
            INSERT INTO ingestion_logs (
                filename, platform, rows_processed, rows_inserted,
                duplicates_skipped, missing_values_filled, status, details, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                safe_name,
                default_platform,
                len(raw_df),
                rows_inserted,
                duplicates_skipped,
                missing_values_filled,
                "success",
                f"Dropped {invalid_dates_dropped} rows with invalid dates.",
                now,
            ),
        )

    return {
        "status": "success",
        "filename": safe_name,
        "platform_detected": default_platform,
        "rows_processed": len(raw_df),
        "rows_inserted": rows_inserted,
        "duplicates_skipped": duplicates_skipped,
        "missing_values_filled": missing_values_filled,
        "invalid_dates_dropped": invalid_dates_dropped,
    }


def ensure_seed_data(db_path: Path | None = None) -> None:
    """Ensure SQLite is initialized and seeded with 90-day synthetic data if empty."""
    init_db(db_path)
    with db_session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM campaign_daily_metrics").fetchone()[0]
    if count == 0:
        generate_synthetic_dataset(days=90, seed=42, reset_existing=True, db_path=db_path)
