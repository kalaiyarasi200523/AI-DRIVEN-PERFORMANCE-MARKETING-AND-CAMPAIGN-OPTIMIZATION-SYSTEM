"""Automated PDF campaign performance reporting with ReportLab."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import GENERATED_REPORTS_DIR
from ..database import db_session, init_db, utc_now_iso
from ..ml.anomaly_detector import detect_anomalies
from ..ml.conversion_predictor import get_conversion_evaluation
from .analytics import get_overview_analytics
from .budget_optimizer import optimize_budget
from .recommendations import generate_recommendations
from .segmentation import get_segmented_campaigns
from .strategy import generate_campaign_strategy


def _styled_table(data: list[list[Any]], col_widths: list[float] | None = None) -> Table:
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def generate_pdf_report(
    campaign_ids: list[str] | None = None,
    days: int | None = 90,
    start_date: str | None = None,
    end_date: str | None = None,
    title: str = "MarketMind AI Performance Report",
    db_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Generate a comprehensive multi-section PDF report inside reports/generated/."""
    init_db(db_path)
    target_dir = output_dir or GENERATED_REPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    analytics = get_overview_analytics(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    segmented = get_segmented_campaigns(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    anomalies = detect_anomalies(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    ml_eval = get_conversion_evaluation(db_path=db_path)
    recs = generate_recommendations(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    budget_opt = optimize_budget(
        days=days,
        start_date=start_date,
        end_date=end_date,
        db_path=db_path,
    )
    strategy = generate_campaign_strategy(days=days, db_path=db_path)

    selected_ids = set(campaign_ids or [])
    campaigns = segmented["campaigns"]
    if selected_ids:
        campaigns = [c for c in campaigns if c["campaign_id"] in selected_ids]

    timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"marketmind_report_{timestamp_slug}.pdf"
    file_path = target_dir / filename

    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle(
        "MMTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    h2 = ParagraphStyle(
        "MMSection",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#3730A3"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "MMBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=5,
    )
    note_style = ParagraphStyle(
        "MMNote",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6,
    )

    story: list[Any] = []
    dr = analytics["date_range"]
    date_label = f"{dr.get('start') or 'N/A'} to {dr.get('end') or 'N/A'}"

    story.append(Paragraph(title, h1))
    story.append(
        Paragraph(
            f"<b>Platform:</b> MarketMind AI | <b>Date Range:</b> {date_label} | "
            f"<b>Generated:</b> {utc_now_iso()}",
            note_style,
        )
    )
    story.append(Spacer(1, 6))

    # 1. Campaign Overview KPIs
    kpis = analytics["kpis"]
    story.append(Paragraph("1. Campaign Overview & Portfolio KPIs (Observed)", h2))
    kpi_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Campaigns",
            str(kpis["total_campaigns"]),
            "Total Ad Spend",
            f"INR {kpis['total_ad_spend']:,.2f}",
        ],
        [
            "Total Impressions",
            f"{kpis['total_impressions']:,}",
            "Total Revenue",
            f"INR {kpis['total_revenue']:,.2f}",
        ],
        [
            "Total Clicks",
            f"{kpis['total_clicks']:,}",
            "Total Conversions",
            f"{kpis['total_conversions']:,}",
        ],
        [
            "Average CTR",
            f"{kpis['avg_ctr']:.2f}%",
            "Average CPC / CPM",
            f"INR {kpis['avg_cpc']:.2f} / INR {kpis['avg_cpm']:.2f}",
        ],
        [
            "Average CPA",
            f"INR {kpis['avg_cpa']:,.2f}",
            "Overall ROAS",
            f"{kpis['overall_roas']:.2f}x",
        ],
    ]
    story.append(_styled_table(kpi_rows, [1.5 * inch, 1.8 * inch, 1.5 * inch, 1.8 * inch]))

    # 2. Campaign Performance Comparison & Segmentation
    story.append(Paragraph("2. Campaign Comparisons & Segmentation", h2))
    comp_rows = [["Campaign", "Platform", "Spend (INR)", "Conv.", "CTR", "CPC", "CPA", "ROAS", "Segment"]]
    for c in campaigns:
        comp_rows.append(
            [
                c["campaign_name"][:24],
                c["platform"],
                f"{c['total_ad_spend']:,.0f}",
                str(c["total_conversions"]),
                f"{c['avg_ctr']:.2f}%",
                f"{c['avg_cpc']:.1f}",
                f"{c['avg_cpa']:,.0f}",
                f"{c['overall_roas']:.2f}x",
                c["segment"],
            ]
        )
    story.append(
        _styled_table(
            comp_rows,
            [1.45 * inch, 0.72 * inch, 0.72 * inch, 0.45 * inch, 0.52 * inch, 0.48 * inch, 0.62 * inch, 0.52 * inch, 1.12 * inch],
        )
    )

    # 3. Anomaly Alerts
    story.append(Paragraph("3. Anomaly Detection Summary (Isolation Forest)", h2))
    alerts = anomalies["alerts"]
    if selected_ids:
        alerts = [a for a in alerts if a["campaign_id"] in selected_ids]
    story.append(
        Paragraph(
            f"Evaluated {anomalies['total_evaluated_points']} campaign-day observations; "
            f"detected {len(alerts)} statistical anomalies.",
            body,
        )
    )
    if alerts:
        a_rows = [["Date", "Campaign", "Metric", "Prev", "Curr", "Change", "Severity"]]
        for a in alerts[:10]:
            a_rows.append(
                [
                    a["date"],
                    a["campaign_name"][:22],
                    a["metric_affected"],
                    str(a["previous_performance"]),
                    str(a["current_performance"]),
                    f"{a['percentage_change']:+.1f}%",
                    a["severity"],
                ]
            )
        story.append(_styled_table(a_rows, [0.85 * inch, 1.55 * inch, 0.85 * inch, 0.75 * inch, 0.75 * inch, 0.75 * inch, 0.8 * inch]))

    # 4. ML Model Evaluation & Predictions
    story.append(Paragraph("4. ML Conversion Prediction & Model Evaluation", h2))
    m_metrics = ml_eval["metrics"]
    cm = ml_eval["confusion_matrix"]["matrix"]
    story.append(
        Paragraph(
            f"Model: {ml_eval['model_type']} | Split: {ml_eval['split_strategy']} | "
            f"Accuracy: {m_metrics['accuracy']*100:.1f}% | Precision: {m_metrics['precision']*100:.1f}% | "
            f"Recall: {m_metrics['recall']*100:.1f}% | F1-Score: {m_metrics['f1_score']*100:.1f}%",
            body,
        )
    )
    story.append(
        Paragraph(
            f"Confusion Matrix (Train={ml_eval['train_samples']}, Test={ml_eval['test_samples']}): "
            f"TN={cm[0][0]}, FP={cm[0][1]}, FN={cm[1][0]}, TP={cm[1][1]}.",
            body,
        )
    )
    story.append(
        Paragraph(
            "Limitation: Model evaluated on synthetic/historical campaign data; metrics do not represent proven live ad network accuracy.",
            note_style,
        )
    )

    # 5. Budget Allocation Optimization
    story.append(Paragraph("5. Budget Allocation Optimization", h2))
    b_rows = [["Campaign", "Current Budget", "Recommended", "Delta", "ROAS", "Uncertainty"]]
    for a in budget_opt["allocations"]:
        if selected_ids and a["campaign_id"] not in selected_ids:
            continue
        b_rows.append(
            [
                a["campaign_name"][:24],
                f"INR {a['existing_budget']:,.0f}",
                f"INR {a['recommended_budget']:,.0f}",
                f"{a['budget_delta']:+,.0f}",
                f"{a['current_roas']:.2f}x",
                f"+/-{a['uncertainty_pct']:.0f}%",
            ]
        )
    story.append(_styled_table(b_rows, [1.7 * inch, 1.05 * inch, 1.05 * inch, 0.9 * inch, 0.75 * inch, 0.85 * inch]))

    # 6. AI Recommendations
    story.append(Paragraph("6. AI-Powered Recommendations", h2))
    rec_items = recs["recommendations"]
    if selected_ids:
        rec_items = [r for r in rec_items if r["campaign_id"] in selected_ids]
    for r in rec_items[:8]:
        story.append(
            Paragraph(
                f"<b>[{r['priority']}] {r['campaign_name']} — {r['category']}:</b> {r['recommended_action']} "
                f"<i>({r['confidence_level']})</i>",
                body,
            )
        )

    # 7. Revised Campaign Strategy
    story.append(Paragraph("7. Revised Campaign Strategy & Uncertainty Disclaimer", h2))
    for st in strategy["campaign_strategies"]:
        if selected_ids and st["campaign_id"] not in selected_ids:
            continue
        story.append(
            Paragraph(
                f"<b>{st['campaign_name']} ({st['segment']}):</b> "
                f"Audience: {st['revised_strategy']['audience_adjustment']} | "
                f"Creative: {st['revised_strategy']['creative_adjustment']} | "
                f"Budget: {st['revised_strategy']['recommended_budget']}",
                body,
            )
        )
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Disclaimer:</b> {strategy['disclaimer']}", note_style))

    doc.build(story)

    campaigns_label = (
        ", ".join(sorted(selected_ids)) if selected_ids else "All Campaigns"
    )
    now = utc_now_iso()
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO generated_reports (
                report_name, file_path, campaigns_included, date_range, created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (filename, str(file_path), campaigns_label, date_label, now),
        )
        report_id = cur.lastrowid

    return {
        "id": report_id,
        "report_name": filename,
        "file_path": str(file_path),
        "campaigns_included": campaigns_label,
        "date_range": date_label,
        "created_at": now,
    }


def list_generated_reports(db_path: Path | None = None) -> list[dict[str, Any]]:
    """List generated PDF reports stored in SQLite."""
    init_db(db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM generated_reports ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]
