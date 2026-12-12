"""Pydantic schemas for MarketMind AI API requests and responses."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class CampaignBase(BaseModel):
    campaign_id: str
    campaign_name: str
    platform: str
    audience: str
    campaign_type: str
    budget: float = Field(ge=0)
    status: str = "Active"


class CampaignSummary(CampaignBase):
    total_impressions: int
    total_clicks: int
    total_conversions: int
    total_ad_spend: float
    total_revenue: float
    avg_ctr: float
    avg_cpc: float
    avg_cpm: float
    avg_cpa: float
    overall_roas: float
    days_tracked: int
    segment: str | None = None
    health_score: float | None = None


class GenerateDatasetRequest(BaseModel):
    days: int = Field(default=90, ge=30, le=365)
    seed: int = Field(default=42)
    reset_existing: bool = Field(default=True)


class MLPredictRequest(BaseModel):
    impressions: int = Field(gt=0)
    clicks: int = Field(ge=0)
    ad_spend: float = Field(gt=0)
    audience: str
    platform: str
    campaign_type: str
    historical_conversions: int = Field(ge=0)
    creative_type: str = "Video"


class BudgetOptimizationRequest(BaseModel):
    total_budget: float = Field(gt=0)
    min_allocation_pct: float = Field(default=0.10, ge=0.0, le=0.45)
    max_allocation_pct: float = Field(default=0.60, ge=0.15, le=0.95)
    days: int | None = Field(default=None, ge=1, le=365)
    start_date: str | None = None
    end_date: str | None = None


class ReportGenerateRequest(BaseModel):
    campaign_ids: list[str] = Field(default_factory=list)
    days: int | None = Field(default=90, ge=1, le=365)
    start_date: str | None = None
    end_date: str | None = None
    title: str = "MarketMind AI Performance Report"


class SettingsUpdateRequest(BaseModel):
    currency_symbol: str | None = None
    default_date_window: str | None = None
    anomaly_contamination: str | None = None
    min_budget_share: str | None = None
    max_budget_share: str | None = None


class CampaignCreateRequest(BaseModel):
    campaign_id: str | None = None
    campaign_name: str = Field(min_length=2, max_length=120)
    platform: Literal["Google Ads", "Meta Ads"]
    audience: str = Field(min_length=2, max_length=120)
    campaign_type: str = Field(default="Conversion / Sales")
    budget: float = Field(gt=0)
    status: str = Field(default="Active")
