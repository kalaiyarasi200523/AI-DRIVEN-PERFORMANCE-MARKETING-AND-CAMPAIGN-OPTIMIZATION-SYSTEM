"""Creative text and image performance analysis service."""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from ..config import UPLOADS_DIR
from ..database import db_session, init_db, utc_now_iso
from ..utils.metrics import compute_cpa, compute_ctr, compute_roas
from .analytics import load_metrics_dataframe

STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "your",
    "on",
    "in",
    "to",
    "of",
    "a",
    "an",
    "is",
    "at",
    "by",
    "from",
}

CTA_PHRASES = [
    "shop",
    "buy now",
    "book free",
    "book",
    "sign up",
    "order today",
    "order",
    "explore now",
    "explore",
    "free",
    "demo",
    "today",
    "now",
    "get started",
    "learn more",
    "save",
]


def _extract_ctas(text: str) -> list[str]:
    lower = text.lower()
    found = [cta for cta in CTA_PHRASES if cta in lower]
    return sorted(set(found))


def _split_headline_description(text: str) -> tuple[str, str]:
    for sep in ("|", "—", " - "):
        if sep in text:
            parts = text.split(sep, 1)
            return parts[0].strip(), parts[1].strip()
    return text.strip(), ""


def analyze_creatives_text(
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    campaign_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Analyze creative copy, CTAs, keywords, and performance metrics."""
    df = load_metrics_dataframe(
        days=days,
        start_date=start_date,
        end_date=end_date,
        campaign_id=campaign_id,
        db_path=db_path,
    )
    if df.empty:
        return {
            "creatives": [],
            "best_performing": [],
            "low_performing": [],
            "keyword_frequency": [],
            "creative_type_comparison": [],
            "suggestions": [],
        }

    grouped = df.groupby(
        ["campaign_id", "campaign_name", "platform", "creative_text", "creative_type"],
        as_index=False,
    ).agg(
        impressions=("impressions", "sum"),
        clicks=("clicks", "sum"),
        conversions=("conversions", "sum"),
        ad_spend=("ad_spend", "sum"),
        revenue=("revenue", "sum"),
    )

    creatives: list[dict[str, Any]] = []
    keyword_counter: Counter[str] = Counter()

    for _, row in grouped.iterrows():
        text = str(row["creative_text"])
        headline, description = _split_headline_description(text)
        words = re.findall(r"[a-zA-Z0-9]+", text.lower())
        meaningful_words = [w for w in words if len(w) > 2 and w not in STOPWORDS]
        keyword_counter.update(meaningful_words)
        ctas = _extract_ctas(text)

        imp = int(row["impressions"])
        clk = int(row["clicks"])
        conv = int(row["conversions"])
        spend = round(float(row["ad_spend"]), 2)
        rev = round(float(row["revenue"]), 2)

        ctr = compute_ctr(clk, imp)
        cpa = compute_cpa(spend, conv)
        roas = compute_roas(rev, spend)
        cvr = round((conv / clk) * 100.0, 2) if clk > 0 else 0.0

        creatives.append(
            {
                "campaign_id": row["campaign_id"],
                "campaign_name": row["campaign_name"],
                "platform": row["platform"],
                "creative_text": text,
                "headline": headline,
                "description": description or "(Single-line ad copy)",
                "creative_type": row["creative_type"],
                "char_length": len(text),
                "word_count": len(words),
                "ctas_detected": ctas,
                "has_cta": len(ctas) > 0,
                "keywords": sorted(set(meaningful_words))[:8],
                "impressions": imp,
                "clicks": clk,
                "conversions": conv,
                "ctr": ctr,
                "cvr": cvr,
                "cpa": cpa,
                "roas": roas,
                "ad_spend": spend,
                "revenue": rev,
            }
        )

    creatives.sort(key=lambda x: (x["ctr"], x["roas"]), reverse=True)
    median_ctr = float(np.median([c["ctr"] for c in creatives])) if creatives else 0.0

    for c in creatives:
        c["performance_tier"] = (
            "Best Performing"
            if c["ctr"] >= median_ctr and c["roas"] >= 2.0
            else "Low Performing"
            if c["ctr"] < median_ctr * 0.85 or c["roas"] < 1.6
            else "Moderate"
        )

    best_performing = [c for c in creatives if c["performance_tier"] == "Best Performing"] or creatives[:2]
    low_performing = [c for c in creatives if c["performance_tier"] == "Low Performing"] or creatives[-2:]

    # Creative type aggregation
    type_df = df.groupby("creative_type", as_index=False).agg(
        impressions=("impressions", "sum"),
        clicks=("clicks", "sum"),
        conversions=("conversions", "sum"),
        ad_spend=("ad_spend", "sum"),
        revenue=("revenue", "sum"),
    )
    type_comparison = [
        {
            "creative_type": r["creative_type"],
            "impressions": int(r["impressions"]),
            "clicks": int(r["clicks"]),
            "conversions": int(r["conversions"]),
            "ctr": compute_ctr(r["clicks"], r["impressions"]),
            "roas": compute_roas(r["revenue"], r["ad_spend"]),
        }
        for _, r in type_df.iterrows()
    ]
    type_comparison.sort(key=lambda x: x["ctr"], reverse=True)

    keyword_freq = [
        {"keyword": kw, "count": count}
        for kw, count in keyword_counter.most_common(15)
    ]

    suggestions = []
    if low_performing:
        weakest = low_performing[-1]
        suggestions.append(
            f"Refresh '{weakest['creative_text']}' ({weakest['ctr']:.2f}% CTR): replace generic discount wording "
            "with specific benefit quantification and stronger action CTA."
        )
    if best_performing:
        top = best_performing[0]
        suggestions.append(
            f"Replicate structure from '{top['creative_text']}' ({top['ctr']:.2f}% CTR, {top['creative_type']}): "
            f"combines {top['word_count']} words with clear CTA ({', '.join(top['ctas_detected']) or 'direct action'})."
        )
    suggestions.append(
        "Test concise headlines (45–65 characters) paired with explicit value-proposition descriptions and urgency triggers."
    )

    return {
        "creatives": creatives,
        "best_performing": best_performing,
        "low_performing": low_performing,
        "keyword_frequency": keyword_freq,
        "creative_type_comparison": type_comparison,
        "suggestions": suggestions,
    }


def analyze_and_store_creative_image(
    content: bytes,
    filename: str,
    campaign_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Analyze uploaded advertisement image dimensions, format, size, and basic visual features."""
    init_db(db_path)
    if not content:
        raise ValueError("Uploaded image file is empty.")

    safe_name = Path(filename or "creative_asset.png").name
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = UPLOADS_DIR / f"creative_{safe_name}"
    stored_path.write_bytes(content)

    try:
        with Image.open(stored_path) as img:
            image_format = img.format or stored_path.suffix.replace(".", "").upper() or "UNKNOWN"
            width, height = img.size
            rgb = img.convert("RGB")
            arr = np.asarray(rgb, dtype=np.float32)
    except Exception as exc:
        stored_path.unlink(missing_ok=True)
        raise ValueError(f"Invalid or unsupported image file: {exc}") from exc

    file_size_bytes = len(content)
    gcd_val = math.gcd(width, height) or 1
    aspect_ratio = f"{width // gcd_val}:{height // gcd_val}"

    # Basic descriptive visual features
    luminance = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_brightness = round(float(np.mean(luminance)), 2)
    color_contrast = round(float(np.std(luminance)), 2)

    avg_r, avg_g, avg_b = float(arr[:, :, 0].mean()), float(arr[:, :, 1].mean()), float(arr[:, :, 2].mean())
    if avg_r > avg_b + 15:
        dominant_tone = "Warm (Red/Amber leaning)"
    elif avg_b > avg_r + 15:
        dominant_tone = "Cool (Blue/Cyan leaning)"
    else:
        dominant_tone = "Balanced / Neutral"

    observations: list[str] = []
    if width == height:
        observations.append("Square (1:1) format suitable for Meta Feed & Carousel placements.")
    elif width > height:
        observations.append("Landscape orientation suitable for Google Display banners and YouTube thumbnails.")
    else:
        observations.append("Vertical/Portrait orientation suited for mobile Stories & Reels placements.")

    if file_size_bytes > 2 * 1024 * 1024:
        observations.append("File exceeds 2 MB; compressing asset may improve mobile ad load speed.")
    else:
        observations.append(f"Lightweight file size ({file_size_bytes / 1024:.1f} KB) ensures fast mobile rendering.")

    if color_contrast < 35:
        observations.append("Low luminance contrast detected; higher foreground-background contrast may improve legibility.")
    else:
        observations.append("Distinct luminance contrast supports visual focal clarity.")

    observations.append(
        "Note: Basic image features are descriptive technical metrics and do not represent a scientifically validated effectiveness score."
    )

    # Compare against associated campaign performance if campaign_id provided
    campaign_context = None
    if campaign_id:
        df = load_metrics_dataframe(days=90, campaign_id=campaign_id, db_path=db_path)
        if not df.empty:
            imp = int(df["impressions"].sum())
            clk = int(df["clicks"].sum())
            conv = int(df["conversions"].sum())
            spend = float(df["ad_spend"].sum())
            rev = float(df["revenue"].sum())
            campaign_context = {
                "campaign_id": campaign_id,
                "campaign_name": str(df.iloc[0]["campaign_name"]),
                "ctr": compute_ctr(clk, imp),
                "roas": compute_roas(rev, spend),
                "conversions": conv,
            }

    obs_text = " | ".join(observations)
    now = utc_now_iso()
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO creative_assets (
                campaign_id, filename, stored_path, image_format, width, height,
                aspect_ratio, file_size_bytes, mean_brightness, color_contrast,
                dominant_tone, observations, uploaded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                campaign_id,
                safe_name,
                str(stored_path),
                image_format,
                width,
                height,
                aspect_ratio,
                file_size_bytes,
                mean_brightness,
                color_contrast,
                dominant_tone,
                obs_text,
                now,
            ),
        )
        asset_id = cur.lastrowid

    return {
        "id": asset_id,
        "campaign_id": campaign_id,
        "filename": safe_name,
        "image_format": image_format,
        "width": width,
        "height": height,
        "aspect_ratio": aspect_ratio,
        "file_size_bytes": file_size_bytes,
        "file_size_kb": round(file_size_bytes / 1024.0, 2),
        "mean_brightness": mean_brightness,
        "color_contrast": color_contrast,
        "dominant_tone": dominant_tone,
        "observations": observations,
        "campaign_context": campaign_context,
        "uploaded_at": now,
    }


def list_creative_images(db_path: Path | None = None) -> list[dict[str, Any]]:
    """List uploaded creative image analyses from SQLite."""
    init_db(db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM creative_assets ORDER BY id DESC"
        ).fetchall()
    items: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        d["file_size_kb"] = round(d["file_size_bytes"] / 1024.0, 2)
        d["observations_list"] = [x.strip() for x in (d["observations"] or "").split("|") if x.strip()]
        items.append(d)
    return items
