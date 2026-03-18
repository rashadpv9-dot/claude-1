import uuid
from datetime import datetime

from pydantic import BaseModel


class BudgetOptimizeRequest(BaseModel):
    workspace_id: uuid.UUID
    total_budget: float
    currency: str = "USD"
    optimization_goal: str = "conversions"  # conversions, revenue, clicks


class BudgetOptimizeResponse(BaseModel):
    id: uuid.UUID
    allocations: list[dict]  # [{platform, campaign_id, recommended_budget, expected_result}]
    total_budget: float
    expected_improvement: float
    confidence: float


class CreativeSuggestRequest(BaseModel):
    campaign_objective: str
    target_audience: str
    brand_guidelines: str | None = None
    existing_copy: str | None = None
    platform: str | None = None
    num_variations: int = 3


class CreativeSuggestion(BaseModel):
    headline: str
    body_text: str
    cta: str
    reasoning: str


class CreativeSuggestResponse(BaseModel):
    suggestions: list[CreativeSuggestion]
    platform: str | None


class PerformanceForecastRequest(BaseModel):
    campaign_id: uuid.UUID | None = None
    workspace_id: uuid.UUID
    forecast_days: int = 14


class ForecastPoint(BaseModel):
    date: str
    predicted_spend: float
    predicted_conversions: float
    predicted_revenue: float
    confidence_low: float
    confidence_high: float


class PerformanceForecastResponse(BaseModel):
    forecast: list[ForecastPoint]
    model_accuracy: float | None


class RecommendationResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    type: str
    status: str
    payload: dict
    confidence: float | None
    created_at: datetime
    expires_at: datetime | None

    model_config = {"from_attributes": True}


class RecommendationUpdate(BaseModel):
    status: str  # accepted, dismissed
