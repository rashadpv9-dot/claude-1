"""Meta Ad Library API client for fetching competitor ads."""

import json
import logging
from datetime import datetime

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class MetaAdLibraryClient:
    """Client to interact with Meta's Ad Library API.

    API Docs: https://www.facebook.com/ads/library/api/
    """

    FIELDS = [
        "id",
        "ad_creation_time",
        "ad_creative_bodies",
        "ad_creative_link_captions",
        "ad_creative_link_titles",
        "ad_delivery_start_time",
        "ad_delivery_stop_time",
        "ad_snapshot_url",
        "currency",
        "languages",
        "page_id",
        "page_name",
        "publisher_platforms",
        "spend",
        "impressions",
        "bylines",
    ]

    def __init__(self, access_token: str | None = None):
        self.access_token = access_token or settings.meta_access_token
        self.base_url = f"{settings.meta_api_base_url}/{settings.meta_api_version}"
        self._client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self._client.aclose()

    async def search_ads(
        self,
        search_term: str,
        country_code: str,
        ad_type: str = "ALL",
        ad_active_status: str = "ALL",
        limit: int = 100,
    ) -> list[dict]:
        """Search the Meta Ad Library for ads matching criteria.

        Args:
            search_term: Keyword to search for in ad content.
            country_code: ISO 3166-1 alpha-2 country code (e.g., "BH", "AE").
            ad_type: Type of ad - ALL, POLITICAL_AND_ISSUE_ADS, etc.
            ad_active_status: ALL, ACTIVE, or INACTIVE.
            limit: Max number of ads to return per request (max 500).

        Returns:
            List of ad data dictionaries.
        """
        if not self.access_token:
            raise ValueError(
                "Meta access token not configured. "
                "Set META_ACCESS_TOKEN in your .env file."
            )

        all_ads = []
        url = f"{self.base_url}/ads_archive"
        params = {
            "access_token": self.access_token,
            "search_terms": search_term,
            "ad_reached_countries": json.dumps([country_code]),
            "ad_type": ad_type,
            "ad_active_status": ad_active_status,
            "fields": ",".join(self.FIELDS),
            "limit": min(limit, 500),
        }

        while len(all_ads) < limit:
            try:
                response = await self._client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPStatusError as e:
                logger.error("Meta API error: %s - %s", e.response.status_code, e.response.text)
                raise
            except httpx.RequestError as e:
                logger.error("Network error calling Meta API: %s", e)
                raise

            ads = data.get("data", [])
            if not ads:
                break

            all_ads.extend(ads)

            # Handle pagination
            paging = data.get("paging", {})
            next_url = paging.get("next")
            if not next_url or len(all_ads) >= limit:
                break

            url = next_url
            params = {}  # Next URL includes all params

        return all_ads[:limit]

    def parse_ad(self, raw_ad: dict, country_code: str, search_term: str) -> dict:
        """Parse raw API response into our schema format."""
        spend = raw_ad.get("spend", {})
        impressions = raw_ad.get("impressions", {})
        bodies = raw_ad.get("ad_creative_bodies", [])
        captions = raw_ad.get("ad_creative_link_captions", [])
        titles = raw_ad.get("ad_creative_link_titles", [])
        platforms = raw_ad.get("publisher_platforms", [])
        languages = raw_ad.get("languages", [])

        def parse_datetime(val):
            if not val:
                return None
            try:
                return datetime.fromisoformat(val.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                return None

        return {
            "ad_id": raw_ad.get("id", ""),
            "page_id": raw_ad.get("page_id", ""),
            "page_name": raw_ad.get("page_name", ""),
            "ad_creative_body": bodies[0] if bodies else None,
            "ad_creative_link_caption": captions[0] if captions else None,
            "ad_creative_link_title": titles[0] if titles else None,
            "country_code": country_code,
            "publisher_platforms": json.dumps(platforms) if platforms else None,
            "ad_delivery_start_time": parse_datetime(raw_ad.get("ad_delivery_start_time")),
            "ad_delivery_stop_time": parse_datetime(raw_ad.get("ad_delivery_stop_time")),
            "spend_lower": float(spend.get("lower_bound", 0)) if spend else None,
            "spend_upper": float(spend.get("upper_bound", 0)) if spend else None,
            "impressions_lower": int(impressions.get("lower_bound", 0)) if impressions else None,
            "impressions_upper": int(impressions.get("upper_bound", 0)) if impressions else None,
            "currency": raw_ad.get("currency", ""),
            "ad_snapshot_url": raw_ad.get("ad_snapshot_url", ""),
            "languages": json.dumps(languages) if languages else None,
            "status": "ACTIVE" if not raw_ad.get("ad_delivery_stop_time") else "INACTIVE",
            "search_term": search_term,
        }

    async def search_page_ads(
        self,
        page_id: str,
        country_code: str,
        limit: int = 100,
    ) -> list[dict]:
        """Fetch all ads from a specific page/advertiser."""
        if not self.access_token:
            raise ValueError("Meta access token not configured.")

        url = f"{self.base_url}/ads_archive"
        params = {
            "access_token": self.access_token,
            "search_page_ids": page_id,
            "ad_reached_countries": json.dumps([country_code]),
            "ad_type": "ALL",
            "fields": ",".join(self.FIELDS),
            "limit": min(limit, 500),
        }

        try:
            response = await self._client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("data", [])
        except httpx.HTTPError as e:
            logger.error("Error fetching page ads: %s", e)
            raise
