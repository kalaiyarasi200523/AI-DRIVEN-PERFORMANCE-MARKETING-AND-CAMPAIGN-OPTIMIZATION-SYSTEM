"""Creative analysis and automated PDF reporting API routes."""

from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from ..config import GENERATED_REPORTS_DIR, UPLOADS_DIR
from ..models.schemas import ReportGenerateRequest
from ..services.creative_analysis import (
    analyze_and_store_creative_image,
    analyze_creatives_text,
    list_creative_images,
)
from ..services.reporting import generate_pdf_report, list_generated_reports

router = APIRouter(prefix="/api", tags=["Creatives & Reports"])


@router.get("/creatives/text-analysis")
def creative_text_analysis(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
    campaign_id: str | None = None,
):
    """Analyze ad headlines, descriptions, CTAs, keywords, and creative performance."""
    effective_days = None if (start_date and end_date) else days
    return analyze_creatives_text(
        days=effective_days,
        start_date=start_date,
        end_date=end_date,
        campaign_id=campaign_id,
    )


@router.post("/creatives/upload-image")
async def upload_creative_image(
    file: UploadFile = File(...),
    campaign_id: str | None = Form(default=None),
):
    """Upload an ad image and extract dimensions, format, file size, and visual features."""
    content = await file.read()
    try:
        return analyze_and_store_creative_image(
            content=content,
            filename=file.filename or "creative.png",
            campaign_id=campaign_id or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/creatives/images")
def get_creative_images():
    """List analyzed advertisement images."""
    return {"images": list_creative_images()}


@router.get("/creatives/images/file/{filename}")
def serve_creative_image(filename: str):
    """Serve an uploaded creative image preview safely."""
    safe_name = Path(filename).name
    target = UPLOADS_DIR / f"creative_{safe_name}"
    if not target.exists():
        target = UPLOADS_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Creative image not found.")
    return FileResponse(str(target))


@router.post("/reports/generate")
def create_report(payload: ReportGenerateRequest):
    """Generate a PDF performance report saved inside reports/generated/."""
    effective_days = None if (payload.start_date and payload.end_date) else payload.days
    return generate_pdf_report(
        campaign_ids=payload.campaign_ids,
        days=effective_days,
        start_date=payload.start_date,
        end_date=payload.end_date,
        title=payload.title,
    )


@router.get("/reports")
def get_reports():
    """List previously generated PDF reports."""
    return {"reports": list_generated_reports()}


@router.get("/reports/download/{report_name}")
def download_report(report_name: str):
    """Download a generated PDF report by filename."""
    safe_name = Path(report_name).name
    target = GENERATED_REPORTS_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Report file not found.")
    return FileResponse(
        path=str(target),
        filename=safe_name,
        media_type="application/pdf",
    )
