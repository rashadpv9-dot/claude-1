import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.dependencies import WorkspaceContext, get_workspace_context
from app.models.ai_recommendation import AIRecommendation
from app.schemas.ai import (
    BudgetOptimizeRequest,
    BudgetOptimizeResponse,
    CreativeSuggestRequest,
    CreativeSuggestResponse,
    PerformanceForecastRequest,
    PerformanceForecastResponse,
    RecommendationResponse,
    RecommendationUpdate,
)

router = APIRouter()


@router.post("/budget-optimize", response_model=BudgetOptimizeResponse)
async def optimize_budget(
    request: BudgetOptimizeRequest,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Run cross-channel budget optimization."""
    from app.ml.budget_optimizer import optimize_budget as run_optimization

    result = await run_optimization(
        workspace_id=request.workspace_id,
        total_budget=request.total_budget,
        currency=request.currency,
        optimization_goal=request.optimization_goal,
        db=db,
    )

    # Store recommendation
    rec = AIRecommendation(
        id=result["id"],
        workspace_id=request.workspace_id,
        type="budget_optimization",
        payload=result,
        confidence=result.get("confidence"),
    )
    db.add(rec)
    await db.flush()

    return result


@router.post("/creative-suggest", response_model=CreativeSuggestResponse)
async def suggest_creative(
    request: CreativeSuggestRequest,
    ctx: WorkspaceContext = Depends(get_workspace_context),
):
    """Generate AI-powered ad copy suggestions using Claude."""
    from app.ml.creative_assistant import generate_creative_suggestions

    result = await generate_creative_suggestions(
        campaign_objective=request.campaign_objective,
        target_audience=request.target_audience,
        brand_guidelines=request.brand_guidelines,
        existing_copy=request.existing_copy,
        platform=request.platform,
        num_variations=request.num_variations,
    )
    return result


@router.get("/performance-forecast", response_model=PerformanceForecastResponse)
async def get_performance_forecast(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    workspace_id: uuid.UUID = Query(...),
    campaign_id: uuid.UUID | None = Query(None),
    forecast_days: int = Query(14, ge=7, le=90),
):
    """Get performance forecast for a workspace or specific campaign."""
    from app.ml.performance_predictor import predict_performance

    result = await predict_performance(
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        forecast_days=forecast_days,
        db=db,
    )
    return result


@router.get("/recommendations", response_model=list[RecommendationResponse])
async def list_recommendations(
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
    type: str | None = Query(None),
    status: str | None = Query("pending"),
):
    """List AI recommendations for the current workspace."""
    query = select(AIRecommendation).where(
        AIRecommendation.workspace_id == ctx.workspace_id
    )
    if type:
        query = query.where(AIRecommendation.type == type)
    if status:
        query = query.where(AIRecommendation.status == status)

    query = query.order_by(AIRecommendation.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.put("/recommendations/{recommendation_id}", response_model=RecommendationResponse)
async def update_recommendation(
    recommendation_id: uuid.UUID,
    data: RecommendationUpdate,
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: AsyncSession = Depends(get_db),
):
    """Accept or dismiss a recommendation."""
    result = await db.execute(
        select(AIRecommendation).where(
            AIRecommendation.id == recommendation_id,
            AIRecommendation.workspace_id == ctx.workspace_id,
        )
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise NotFoundError("Recommendation not found")

    rec.status = data.status
    await db.flush()
    return rec
