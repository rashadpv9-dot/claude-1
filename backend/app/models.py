"""SQLAlchemy database models for storing ad intelligence data."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from app.database import Base


class Ad(Base):
    __tablename__ = "ads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ad_id = Column(String(64), unique=True, nullable=False, index=True)
    page_id = Column(String(64), index=True)
    page_name = Column(String(512), index=True)

    # Ad content
    ad_creative_body = Column(Text)
    ad_creative_link_caption = Column(String(1024))
    ad_creative_link_title = Column(String(1024))
    ad_creative_link_url = Column(String(2048))

    # Targeting & delivery
    country_code = Column(String(2), index=True)
    publisher_platforms = Column(String(256))  # JSON array as string
    ad_delivery_start_time = Column(DateTime)
    ad_delivery_stop_time = Column(DateTime)

    # Spend & impressions (ranges from API)
    spend_lower = Column(Float)
    spend_upper = Column(Float)
    impressions_lower = Column(Integer)
    impressions_upper = Column(Integer)
    currency = Column(String(8))

    # Metadata
    ad_snapshot_url = Column(String(2048))
    languages = Column(String(256))
    status = Column(String(32))  # ACTIVE, INACTIVE

    # Tracking
    fetched_at = Column(DateTime, server_default=func.now())
    search_term = Column(String(256), index=True)

    def __repr__(self):
        return f"<Ad {self.ad_id} by {self.page_name}>"


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    page_id = Column(String(64), unique=True, nullable=False)
    page_name = Column(String(512), nullable=False)
    industry = Column(String(256))
    notes = Column(Text)
    countries = Column(String(64))  # Comma-separated country codes
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    def __repr__(self):
        return f"<Competitor {self.page_name}>"


class FetchLog(Base):
    __tablename__ = "fetch_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    search_term = Column(String(256))
    country_code = Column(String(2))
    ads_fetched = Column(Integer, default=0)
    status = Column(String(32))  # SUCCESS, ERROR
    error_message = Column(Text)
    started_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
