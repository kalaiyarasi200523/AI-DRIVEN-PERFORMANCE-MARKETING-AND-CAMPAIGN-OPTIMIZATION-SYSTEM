"""SQLite database connection and schema management."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .config import DATABASE_PATH, ensure_directories


def utc_now_iso() -> str:
    """Return current UTC ISO-8601 timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection."""
    ensure_directories()
    target_path = db_path or DATABASE_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Initialize all SQLite tables and indexes."""
    with db_session(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS campaigns (
                campaign_id TEXT PRIMARY KEY,
                campaign_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                audience TEXT NOT NULL,
                campaign_type TEXT NOT NULL,
                budget REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS campaign_daily_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                campaign_id TEXT NOT NULL,
                campaign_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                audience TEXT NOT NULL,
                campaign_type TEXT NOT NULL,
                budget REAL NOT NULL,
                impressions INTEGER NOT NULL,
                clicks INTEGER NOT NULL,
                cpc REAL NOT NULL,
                cpm REAL NOT NULL,
                ctr REAL NOT NULL,
                conversions INTEGER NOT NULL,
                cpa REAL NOT NULL,
                roas REAL NOT NULL,
                ad_spend REAL NOT NULL,
                revenue REAL NOT NULL,
                creative_text TEXT NOT NULL,
                creative_type TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'synthetic',
                UNIQUE(date, campaign_id, creative_text),
                FOREIGN KEY(campaign_id) REFERENCES campaigns(campaign_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_metrics_date
                ON campaign_daily_metrics(date);
            CREATE INDEX IF NOT EXISTS idx_metrics_campaign
                ON campaign_daily_metrics(campaign_id);
            CREATE INDEX IF NOT EXISTS idx_metrics_platform
                ON campaign_daily_metrics(platform);

            CREATE TABLE IF NOT EXISTS creative_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT,
                filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                image_format TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                aspect_ratio TEXT NOT NULL,
                file_size_bytes INTEGER NOT NULL,
                mean_brightness REAL,
                color_contrast REAL,
                dominant_tone TEXT,
                observations TEXT,
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ingestion_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                platform TEXT NOT NULL,
                rows_processed INTEGER NOT NULL,
                rows_inserted INTEGER NOT NULL,
                duplicates_skipped INTEGER NOT NULL,
                missing_values_filled INTEGER NOT NULL,
                status TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS generated_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                campaigns_included TEXT NOT NULL,
                date_range TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        defaults = {
            "currency_symbol": "₹",
            "default_date_window": "90",
            "anomaly_contamination": "0.06",
            "min_budget_share": "0.10",
            "max_budget_share": "0.60",
        }
        now = utc_now_iso()
        for key, value in defaults.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO app_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                """,
                (key, value, now),
            )
