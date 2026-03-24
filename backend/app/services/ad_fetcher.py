"""Service for fetching and storing ads from Meta Ad Library."""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.meta_client import MetaAdLibraryClient
from app.models import Ad, FetchLog

logger = logging.getLogger(__name__)


async def fetch_and_store_ads(
    db: Session,
    search_terms: list[str],
    country_codes: list[str] | None = None,
    limit: int = 100,
) -> dict:
    """Fetch ads from Meta Ad Library and store them in the database.

    Args:
        db: Database session.
        search_terms: Keywords to search for.
        country_codes: ISO country codes to search. Defaults to all GCC.
        limit: Max ads per search term per country.

    Returns:
        Summary dict with counts of fetched/stored ads.
    """
    if not country_codes:
        country_codes = list(settings.gcc_countries.keys())

    client = MetaAdLibraryClient()
    total_fetched = 0
    total_stored = 0
    errors = []

    try:
        for term in search_terms:
            for country in country_codes:
                log = FetchLog(
                    search_term=term,
                    country_code=country,
                    started_at=datetime.utcnow(),
                )

                try:
                    raw_ads = await client.search_ads(
                        search_term=term,
                        country_code=country,
                        limit=limit,
                    )
                    total_fetched += len(raw_ads)

                    stored = 0
                    for raw_ad in raw_ads:
                        parsed = client.parse_ad(raw_ad, country, term)

                        # Upsert - update if ad_id exists, insert if new
                        existing = db.query(Ad).filter(Ad.ad_id == parsed["ad_id"]).first()
                        if existing:
                            for key, value in parsed.items():
                                setattr(existing, key, value)
                        else:
                            db.add(Ad(**parsed))
                            stored += 1

                    db.commit()
                    total_stored += stored

                    log.ads_fetched = len(raw_ads)
                    log.status = "SUCCESS"
                    log.completed_at = datetime.utcnow()

                    logger.info(
                        "Fetched %d ads for '%s' in %s (%d new)",
                        len(raw_ads), term, country, stored,
                    )

                except Exception as e:
                    db.rollback()
                    log.status = "ERROR"
                    log.error_message = str(e)
                    log.completed_at = datetime.utcnow()
                    errors.append(f"{term}/{country}: {e}")
                    logger.error("Error fetching ads for '%s' in %s: %s", term, country, e)

                db.add(log)
                db.commit()

    finally:
        await client.close()

    return {
        "total_fetched": total_fetched,
        "total_stored": total_stored,
        "search_terms": search_terms,
        "country_codes": country_codes,
        "errors": errors,
    }
