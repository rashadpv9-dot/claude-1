"""Google Ads channel adapter implementation."""

from datetime import date

import httpx

from app.channels.base import (
    AdAccountInfo,
    ChannelAdapter,
    DateRange,
    TokenPair,
    UnifiedCampaign,
    UnifiedMetric,
)
from app.channels.token_manager import token_manager
from app.config import settings
from app.core.exceptions import ChannelError
from app.models.ad_account import AdAccount
from app.schemas.campaign import CampaignCreate

API_VERSION = "v17"
BASE_URL = f"https://googleads.googleapis.com/{API_VERSION}"


class GoogleAdsAdapter(ChannelAdapter):
    def __init__(self, ad_account: AdAccount):
        self.ad_account = ad_account
        self._access_token: str | None = None

    def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        if self.ad_account.credentials:
            self._access_token = token_manager.decrypt(
                self.ad_account.credentials.access_token_enc
            )
            return self._access_token
        raise ChannelError("google_ads", "No credentials available")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._get_access_token()}",
            "developer-token": settings.google_ads_developer_token,
        }

    async def authenticate(self, auth_code: str) -> TokenPair:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.google_ads_client_id,
                    "client_secret": settings.google_ads_client_secret,
                    "code": auth_code,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.google_ads_redirect_uri,
                },
            )
            data = response.json()
            return TokenPair(
                access_token=data["access_token"],
                refresh_token=data.get("refresh_token"),
                expires_in=data.get("expires_in"),
            )

    async def refresh_token(self, refresh_token: str) -> TokenPair:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.google_ads_client_id,
                    "client_secret": settings.google_ads_client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            data = response.json()
            return TokenPair(
                access_token=data["access_token"],
                refresh_token=refresh_token,
                expires_in=data.get("expires_in"),
            )

    async def list_ad_accounts(self) -> list[AdAccountInfo]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BASE_URL}/customers:listAccessibleCustomers",
                headers=self._headers(),
            )
            if response.status_code != 200:
                raise ChannelError("google_ads", f"Failed to list accounts: {response.text}")
            data = response.json()
            return [
                AdAccountInfo(
                    platform_account_id=name.split("/")[-1],
                    account_name=f"Account {name.split('/')[-1]}",
                )
                for name in data.get("resourceNames", [])
            ]

    async def get_campaigns(self, account_id: str) -> list[UnifiedCampaign]:
        query = """
            SELECT
                campaign.id, campaign.name, campaign.status,
                campaign.advertising_channel_type,
                campaign_budget.amount_micros
            FROM campaign
            WHERE campaign.status != 'REMOVED'
            ORDER BY campaign.id
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{account_id}/googleAds:searchStream",
                headers=self._headers(),
                json={"query": query},
            )
            if response.status_code != 200:
                raise ChannelError("google_ads", f"Failed to get campaigns: {response.text}")

            campaigns = []
            for batch in response.json():
                for row in batch.get("results", []):
                    camp = row.get("campaign", {})
                    budget = row.get("campaignBudget", {})
                    campaigns.append(
                        UnifiedCampaign(
                            id=str(camp.get("id")),
                            name=camp.get("name", ""),
                            status=camp.get("status", "").lower(),
                            budget_amount=(budget.get("amountMicros", 0) / 1_000_000),
                            budget_type="daily",
                            currency="USD",
                        )
                    )
            return campaigns

    async def create_campaign(self, account_id: str, campaign: CampaignCreate) -> dict:
        # Google Ads campaign creation requires multiple API calls (budget + campaign)
        # This is a simplified version
        budget_micros = int((campaign.budget_amount or 0) * 1_000_000)

        operations = [
            {
                "create": {
                    "name": campaign.name,
                    "advertisingChannelType": "SEARCH",
                    "status": "PAUSED",  # Create paused, enable after review
                    "campaignBudget": {
                        "amountMicros": str(budget_micros),
                        "deliveryMethod": "STANDARD",
                    },
                    **(campaign.platform_specific_data or {}),
                }
            }
        ]

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{account_id}/campaigns:mutate",
                headers=self._headers(),
                json={"operations": operations},
            )
            if response.status_code != 200:
                raise ChannelError("google_ads", f"Failed to create campaign: {response.text}")
            data = response.json()
            results = data.get("results", [{}])
            resource_name = results[0].get("resourceName", "") if results else ""
            return {"id": resource_name.split("/")[-1] if "/" in resource_name else resource_name}

    async def update_campaign(self, account_id: str, campaign_id: str, updates: dict) -> UnifiedCampaign:
        operations = [{"update": {"resourceName": f"customers/{account_id}/campaigns/{campaign_id}", **updates}, "updateMask": ",".join(updates.keys())}]

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{account_id}/campaigns:mutate",
                headers=self._headers(),
                json={"operations": operations},
            )
            if response.status_code != 200:
                raise ChannelError("google_ads", f"Failed to update campaign: {response.text}")

        # Return updated campaign
        campaigns = await self.get_campaigns(account_id)
        for c in campaigns:
            if c.id == campaign_id:
                return c
        raise ChannelError("google_ads", "Campaign not found after update")

    async def pause_campaign(self, account_id: str, campaign_id: str) -> None:
        await self.update_campaign(account_id, campaign_id, {"status": "PAUSED"})

    async def get_metrics(
        self, account_id: str, date_range: DateRange, campaign_ids: list[str] | None = None
    ) -> list[UnifiedMetric]:
        query = f"""
            SELECT
                segments.date,
                campaign.id,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions,
                metrics.conversions_value
            FROM campaign
            WHERE segments.date BETWEEN '{date_range.start_date}' AND '{date_range.end_date}'
        """
        if campaign_ids:
            ids = ",".join(f"'{cid}'" for cid in campaign_ids)
            query += f" AND campaign.id IN ({ids})"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{account_id}/googleAds:searchStream",
                headers=self._headers(),
                json={"query": query},
            )
            if response.status_code != 200:
                return []

            metrics = []
            for batch in response.json():
                for row in batch.get("results", []):
                    seg = row.get("segments", {})
                    camp = row.get("campaign", {})
                    met = row.get("metrics", {})
                    metrics.append(
                        UnifiedMetric(
                            date=date.fromisoformat(seg.get("date", "2024-01-01")),
                            campaign_id=str(camp.get("id")),
                            impressions=int(met.get("impressions", 0)),
                            clicks=int(met.get("clicks", 0)),
                            spend=int(met.get("costMicros", 0)) / 1_000_000,
                            conversions=int(float(met.get("conversions", 0))),
                            revenue=float(met.get("conversionsValue", 0)),
                        )
                    )
            return metrics

    async def get_audiences(self, account_id: str) -> list[dict]:
        query = """
            SELECT
                user_list.id, user_list.name, user_list.size_for_search,
                user_list.type
            FROM user_list
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/customers/{account_id}/googleAds:searchStream",
                headers=self._headers(),
                json={"query": query},
            )
            if response.status_code != 200:
                return []
            audiences = []
            for batch in response.json():
                for row in batch.get("results", []):
                    ul = row.get("userList", {})
                    audiences.append({
                        "id": str(ul.get("id")),
                        "name": ul.get("name", ""),
                        "size": ul.get("sizeForSearch", 0),
                        "type": ul.get("type", ""),
                    })
            return audiences
