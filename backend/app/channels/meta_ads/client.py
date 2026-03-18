"""Thin wrapper around Meta Marketing API."""

import httpx

GRAPH_URL = "https://graph.facebook.com/v21.0"


class MetaAdsClient:
    def __init__(self, access_token: str, account_id: str):
        self.access_token = access_token
        self.account_id = account_id

    def _params(self, extra: dict | None = None) -> dict:
        params = {"access_token": self.access_token}
        if extra:
            params.update(extra)
        return params

    async def get_campaigns(self, fields: str = "id,name,status,objective") -> list[dict]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/act_{self.account_id}/campaigns",
                params=self._params({"fields": fields}),
            )
            if response.status_code == 200:
                return response.json().get("data", [])
            return []

    async def get_insights(self, params: dict) -> list[dict]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/act_{self.account_id}/insights",
                params=self._params(params),
            )
            if response.status_code == 200:
                return response.json().get("data", [])
            return []
