"""API routes for managing tracked competitors."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Competitor
from app.schemas import CompetitorCreate, CompetitorResponse

router = APIRouter(prefix="/api/competitors", tags=["competitors"])


@router.get("/", response_model=list[CompetitorResponse])
def list_competitors(db: Session = Depends(get_db)):
    """List all tracked competitors."""
    return db.query(Competitor).all()


@router.post("/", response_model=CompetitorResponse)
def add_competitor(competitor: CompetitorCreate, db: Session = Depends(get_db)):
    """Add a new competitor to track."""
    existing = db.query(Competitor).filter(Competitor.page_id == competitor.page_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Competitor already exists")

    db_competitor = Competitor(**competitor.model_dump())
    db.add(db_competitor)
    db.commit()
    db.refresh(db_competitor)
    return db_competitor


@router.delete("/{page_id}")
def remove_competitor(page_id: str, db: Session = Depends(get_db)):
    """Remove a tracked competitor."""
    competitor = db.query(Competitor).filter(Competitor.page_id == page_id).first()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    db.delete(competitor)
    db.commit()
    return {"message": f"Removed competitor {competitor.page_name}"}
