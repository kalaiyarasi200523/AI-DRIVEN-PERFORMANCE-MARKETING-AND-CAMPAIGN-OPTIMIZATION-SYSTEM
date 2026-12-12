"""Recommendations, budget optimization, and campaign strategy routes."""

from __future__ import annotations

from fastapi import APIRouter, Query

from ..models.schemas import BudgetOptimizationRequest
from ..services.budget_optimizer import optimize_budget
from ..services.recommendations import generate_recommendations
from ..services.strategy import generate_campaign_strategy

router = APIRouter(prefix="/api", tags=["Optimization & Strategy"])


@router.get("/recommendations")
def get_recommendations(
    days: int | None = Query(default=90, ge=1, le=365),
    start_date: str | None = None,
    end_date: str | None = None,
):
    """Return AI-powered campaign recommendations backed by observed metrics."""
    effective_days = None if (start_date and end_date) else days
    return generate_recommendations(
        days=effective_days,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/budget/optimize")
def get_budget_optimization_preview(
    total_budget: float | None = Query(default=None, gt=0),
    min_allocation_pct: float = Query(default=0.10, ge=0.0, le=0.45),
    max_allocation_pct: float = Query(default=0.60, ge=0.15, le=0.95),
    days: int | None = Query(default=90, ge=1, le=365),
):
    """Return default budget allocation analysis."""
    return optimize_budget(
        total_budget=total_budget,
        min_allocation_pct=min_allocation_pct,
        max_allocation_pct=max_allocation_pct,
        days=days,
    )


@router.post("/budget/optimize")
def run_budget_optimization(payload: BudgetOptimizationRequest):
    """Compute constrained budget redistribution for a user-supplied total budget."""
    effective_days = None if (payload.start_date and payload.end_date) else payload.days
    return optimize_budget(
        total_budget=payload.total_budget,
        min_allocation_pct=payload.min_allocation_pct,
        max_allocation_pct=payload.max_allocation_pct,
        days=effective_days,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )


@router.get("/strategy")
def get_campaign_strategy(
    days: int | None = Query(default=90, ge=1, le=365),
    total_budget: float | None = Query(default=None, gt=0),
):
    """Return current vs revised campaign strategy with observed vs predicted outcomes."""
    return generate_campaign_strategy(days=days, total_budget=total_budget)
