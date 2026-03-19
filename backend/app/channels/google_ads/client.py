"""Thin wrapper around Google Ads API client for common operations."""

# This module provides a simplified interface to the Google Ads API.
# In production, consider using the official google-ads Python SDK
# for more robust GAQL query handling and resource management.

import httpx

from app.config import settings

API_VERSION = "v17"
BASE_URL = f"https://googleads.googleapis.com/{API_VERSION}"


class GoogleAdsClient:
    def __init__(self, access_token: str, customer_id: str):
        self.access_token = access_token
        self.customer_id = customer_id

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "developer-token": settings.google_ads_developer_token,
            "login-customer-id": self.customer_id,
        }

    async def search(self, query: str) -> list[dict]:
        """Execute a GAQL search query."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{self.customer_id}/googleAds:searchStream",
                headers=self._headers(),
                json={"query": query},
            )
            if response.status_code != 200:
                return []
            results = []
            for batch in response.json():
                results.extend(batch.get("results", []))
            return results

    async def mutate_campaigns(self, operations: list[dict]) -> dict:
        """Mutate campaigns (create/update/remove)."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{self.customer_id}/campaigns:mutate",
                headers=self._headers(),
                json={"operations": operations},
            )
            return response.json()
