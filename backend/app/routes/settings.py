"""Application settings API routes."""

from __future__ import annotations

from fastapi import APIRouter

from ..database import db_session, init_db, utc_now_iso
from ..models.schemas import SettingsUpdateRequest

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
def get_settings():
    """Return persisted MarketMind AI configuration settings."""
    init_db()
    with db_session() as conn:
        rows = conn.execute("SELECT key, value, updated_at FROM app_settings").fetchall()
    return {
        "settings": {r["key"]: r["value"] for r in rows},
        "details": [dict(r) for r in rows],
    }


@router.put("")
def update_settings(payload: SettingsUpdateRequest):
    """Update persisted application settings."""
    init_db()
    updates = {
        k: v
        for k, v in payload.model_dump().items()
        if v is not None
    }
    now = utc_now_iso()
    with db_session() as conn:
        for key, value in updates.items():
            conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value=excluded.value,
                    updated_at=excluded.updated_at
                """,
                (key, str(value), now),
            )
        rows = conn.execute("SELECT key, value, updated_at FROM app_settings").fetchall()
    return {
        "status": "updated",
        "settings": {r["key"]: r["value"] for r in rows},
    }
