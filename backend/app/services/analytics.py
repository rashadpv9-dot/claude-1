"""Analytics service for generating insights from stored ad data."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Ad
from app.schemas import (
    AdTrend,
    DashboardSummary,
    SpendByCountry,
    TopAdvertiser,
)


def get_dashboard_summary(db: Session, country_code: str | None = None) -> DashboardSummary:
    """Generate a summary of all ad data for the dashboard."""
    query = db.query(Ad)
    if country_code:
        query = query.filter(Ad.country_code == country_code)

    # Basic counts
    total_ads = query.count()
    total_advertisers = query.with_entities(Ad.page_id).distinct().count()
    total_countries = query.with_entities(Ad.country_code).distinct().count()
    active_ads = query.filter(Ad.status == "ACTIVE").count()

    # Total spend
    spend_agg = query.with_entities(
        func.coalesce(func.sum(Ad.spend_lower), 0),
        func.coalesce(func.sum(Ad.spend_upper), 0),
    ).first()

    # Spend by country
    country_stats = (
        query.with_entities(
            Ad.country_code,
            func.coalesce(func.sum(Ad.spend_lower), 0),
            func.coalesce(func.sum(Ad.spend_upper), 0),
            func.count(Ad.id),
        )
        .group_by(Ad.country_code)
        .all()
    )
    ads_by_country = [
        SpendByCountry(
            country_code=row[0],
            country_name=settings.gcc_countries.get(row[0], row[0]),
            total_spend_lower=float(row[1]),
            total_spend_upper=float(row[2]),
            ad_count=row[3],
        )
        for row in country_stats
    ]

    # Top advertisers
    top_adv = (
        query.with_entities(
            Ad.page_id,
            Ad.page_name,
            func.count(Ad.id),
            func.coalesce(func.sum(Ad.spend_lower), 0),
            func.coalesce(func.sum(Ad.spend_upper), 0),
        )
        .group_by(Ad.page_id, Ad.page_name)
        .order_by(func.count(Ad.id).desc())
        .limit(10)
        .all()
    )
    top_advertisers = [
        TopAdvertiser(
            page_id=row[0] or "",
            page_name=row[1] or "Unknown",
            ad_count=row[2],
            total_spend_lower=float(row[3]),
            total_spend_upper=float(row[4]),
        )
        for row in top_adv
    ]

    # Ad trends (by day)
    trends = (
        query.with_entities(
            func.date(Ad.ad_delivery_start_time),
            func.count(Ad.id),
            func.coalesce(func.sum(Ad.spend_lower), 0),
            func.coalesce(func.sum(Ad.spend_upper), 0),
        )
        .filter(Ad.ad_delivery_start_time.isnot(None))
        .group_by(func.date(Ad.ad_delivery_start_time))
        .order_by(func.date(Ad.ad_delivery_start_time))
        .limit(90)
        .all()
    )
    ad_trends = [
        AdTrend(
            date=str(row[0]),
            ad_count=row[1],
            spend_lower=float(row[2]),
            spend_upper=float(row[3]),
        )
        for row in trends
    ]

    return DashboardSummary(
        total_ads=total_ads,
        total_advertisers=total_advertisers,
        total_countries=total_countries,
        active_ads=active_ads,
        total_spend_lower=float(spend_agg[0]),
        total_spend_upper=float(spend_agg[1]),
        ads_by_country=ads_by_country,
        top_advertisers=top_advertisers,
        ad_trends=ad_trends,
    )


def get_advertiser_breakdown(db: Session, page_id: str) -> dict:
    """Get detailed breakdown for a specific advertiser."""
    ads = db.query(Ad).filter(Ad.page_id == page_id).all()
    if not ads:
        return {"error": "No ads found for this advertiser."}

    page_name = ads[0].page_name

    countries = {}
    for ad in ads:
        cc = ad.country_code or "Unknown"
        if cc not in countries:
            countries[cc] = {"ad_count": 0, "spend_lower": 0, "spend_upper": 0}
        countries[cc]["ad_count"] += 1
        countries[cc]["spend_lower"] += ad.spend_lower or 0
        countries[cc]["spend_upper"] += ad.spend_upper or 0

    return {
        "page_id": page_id,
        "page_name": page_name,
        "total_ads": len(ads),
        "active_ads": sum(1 for a in ads if a.status == "ACTIVE"),
        "countries": countries,
        "total_spend_lower": sum(a.spend_lower or 0 for a in ads),
        "total_spend_upper": sum(a.spend_upper or 0 for a in ads),
    }
