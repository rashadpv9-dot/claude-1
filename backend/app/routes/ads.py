"""API routes for ad data and fetching."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Ad
from app.schemas import AdResponse, FetchRequest
from app.services.ad_fetcher import fetch_and_store_ads

router = APIRouter(prefix="/api/ads", tags=["ads"])


@router.get("/", response_model=list[AdResponse])
def list_ads(
    country_code: str | None = Query(None, description="Filter by country code"),
    page_name: str | None = Query(None, description="Filter by advertiser name"),
    search_term: str | None = Query(None, description="Filter by search term"),
    status: str | None = Query(None, description="ACTIVE or INACTIVE"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List stored ads with optional filters."""
    query = db.query(Ad)
    if country_code:
        query = query.filter(Ad.country_code == country_code)
    if page_name:
        query = query.filter(Ad.page_name.ilike(f"%{page_name}%"))
    if search_term:
        query = query.filter(Ad.search_term.ilike(f"%{search_term}%"))
    if status:
        query = query.filter(Ad.status == status.upper())

    return query.order_by(Ad.fetched_at.desc()).offset(skip).limit(limit).all()


@router.get("/count")
def count_ads(
    country_code: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    """Get total count of ads with optional filters."""
    query = db.query(Ad)
    if country_code:
        query = query.filter(Ad.country_code == country_code)
    if status:
        query = query.filter(Ad.status == status.upper())
    return {"count": query.count()}


@router.post("/fetch")
async def trigger_fetch(request: FetchRequest, db: Session = Depends(get_db)):
    """Trigger a new fetch from Meta Ad Library."""
    result = await fetch_and_store_ads(
        db=db,
        search_terms=request.search_terms,
        country_codes=request.country_codes,
        limit=request.limit,
    )
    return result


@router.get("/{ad_id}", response_model=AdResponse)
def get_ad(ad_id: str, db: Session = Depends(get_db)):
    """Get a specific ad by its Meta ad ID."""
    ad = db.query(Ad).filter(Ad.ad_id == ad_id).first()
    if not ad:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Ad not found")
    return ad
