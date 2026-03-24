"""API routes for analytics and dashboard data."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DashboardSummary
from app.services.analytics import get_advertiser_breakdown, get_dashboard_summary

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardSummary)
def dashboard(
    country_code: str | None = Query(None, description="Filter by country"),
    db: Session = Depends(get_db),
):
    """Get dashboard summary with key metrics and charts data."""
    return get_dashboard_summary(db, country_code)


@router.get("/advertiser/{page_id}")
def advertiser_detail(page_id: str, db: Session = Depends(get_db)):
    """Get detailed analytics for a specific advertiser."""
    return get_advertiser_breakdown(db, page_id)
