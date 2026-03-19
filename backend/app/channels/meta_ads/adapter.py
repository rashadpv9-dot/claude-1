"""Meta/Facebook Ads channel adapter implementation."""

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
from app.core.exceptions import ChannelError
from app.config import settings
from app.models.ad_account import AdAccount
from app.schemas.campaign import CampaignCreate

GRAPH_URL = "https://graph.facebook.com/v21.0"


class MetaAdsAdapter(ChannelAdapter):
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
        raise ChannelError("meta_ads", "No credentials available")

    def _params(self, extra: dict | None = None) -> dict:
        params = {"access_token": self._get_access_token()}
        if extra:
            params.update(extra)
        return params

    async def authenticate(self, auth_code: str) -> TokenPair:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/oauth/access_token",
                params={
                    "client_id": settings.meta_ads_app_id,
                    "client_secret": settings.meta_ads_app_secret,
                    "redirect_uri": settings.meta_ads_redirect_uri,
                    "code": auth_code,
                },
            )
            data = response.json()
            return TokenPair(
                access_token=data["access_token"],
                expires_in=data.get("expires_in"),
            )

    async def refresh_token(self, refresh_token: str) -> TokenPair:
        # Meta uses long-lived tokens; refresh by exchanging current token
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": settings.meta_ads_app_id,
                    "client_secret": settings.meta_ads_app_secret,
                    "fb_exchange_token": refresh_token,
                },
            )
            data = response.json()
            return TokenPair(
                access_token=data["access_token"],
                expires_in=data.get("expires_in"),
            )

    async def list_ad_accounts(self) -> list[AdAccountInfo]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/me/adaccounts",
                params=self._params({"fields": "id,name,currency,account_status"}),
            )
            if response.status_code != 200:
                raise ChannelError("meta_ads", f"Failed to list accounts: {response.text}")
            return [
                AdAccountInfo(
                    platform_account_id=acc["id"].replace("act_", ""),
                    account_name=acc.get("name", ""),
                    currency=acc.get("currency", "USD"),
                )
                for acc in response.json().get("data", [])
            ]

    async def get_campaigns(self, account_id: str) -> list[UnifiedCampaign]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/act_{account_id}/campaigns",
                params=self._params({
                    "fields": "id,name,status,objective,daily_budget,lifetime_budget,start_time,stop_time",
                }),
            )
            if response.status_code != 200:
                raise ChannelError("meta_ads", f"Failed to get campaigns: {response.text}")

            campaigns = []
            for camp in response.json().get("data", []):
                daily = camp.get("daily_budget")
                lifetime = camp.get("lifetime_budget")
                campaigns.append(
                    UnifiedCampaign(
                        id=camp["id"],
                        name=camp.get("name", ""),
                        status=camp.get("status", "").lower(),
                        objective=camp.get("objective", "").lower(),
                        budget_type="daily" if daily else "lifetime",
                        budget_amount=float(daily or lifetime or 0) / 100,  # Meta uses cents
                        currency="USD",
                    )
                )
            return campaigns

    async def create_campaign(self, account_id: str, campaign: CampaignCreate) -> dict:
        budget_cents = int((campaign.budget_amount or 0) * 100)
        data = {
            "name": campaign.name,
            "objective": (campaign.objective or "OUTCOME_TRAFFIC").upper(),
            "status": "PAUSED",
            "special_ad_categories": "[]",
        }
        if campaign.budget_type == "lifetime":
            data["lifetime_budget"] = str(budget_cents)
        else:
            data["daily_budget"] = str(budget_cents)

        if campaign.platform_specific_data:
            data.update(campaign.platform_specific_data)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{GRAPH_URL}/act_{account_id}/campaigns",
                params=self._params(),
                data=data,
            )
            if response.status_code != 200:
                raise ChannelError("meta_ads", f"Failed to create campaign: {response.text}")
            return response.json()

    async def update_campaign(self, account_id: str, campaign_id: str, updates: dict) -> UnifiedCampaign:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{GRAPH_URL}/{campaign_id}",
                params=self._params(),
                data=updates,
            )
            if response.status_code != 200:
                raise ChannelError("meta_ads", f"Failed to update campaign: {response.text}")

        campaigns = await self.get_campaigns(account_id)
        for c in campaigns:
            if c.id == campaign_id:
                return c
        raise ChannelError("meta_ads", "Campaign not found after update")

    async def pause_campaign(self, account_id: str, campaign_id: str) -> None:
        await self.update_campaign(account_id, campaign_id, {"status": "PAUSED"})

    async def get_metrics(
        self, account_id: str, date_range: DateRange, campaign_ids: list[str] | None = None
    ) -> list[UnifiedMetric]:
        params = self._params({
            "fields": "campaign_id,impressions,clicks,spend,actions,action_values",
            "time_range": f'{{"since":"{date_range.start_date}","until":"{date_range.end_date}"}}',
            "time_increment": 1,  # Daily
            "level": "campaign",
        })
        if campaign_ids:
            params["filtering"] = f'[{{"field":"campaign.id","operator":"IN","value":{campaign_ids}}}]'

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/act_{account_id}/insights",
                params=params,
            )
            if response.status_code != 200:
                return []

            metrics = []
            for row in response.json().get("data", []):
                conversions = 0
                revenue = 0.0
                for action in row.get("actions", []):
                    if action.get("action_type") in ("purchase", "offsite_conversion.fb_pixel_purchase"):
                        conversions += int(action.get("value", 0))
                for av in row.get("action_values", []):
                    if av.get("action_type") in ("purchase", "offsite_conversion.fb_pixel_purchase"):
                        revenue += float(av.get("value", 0))

                metrics.append(
                    UnifiedMetric(
                        date=date.fromisoformat(row.get("date_start", "2024-01-01")),
                        campaign_id=row.get("campaign_id"),
                        impressions=int(row.get("impressions", 0)),
                        clicks=int(row.get("clicks", 0)),
                        spend=float(row.get("spend", 0)),
                        conversions=conversions,
                        revenue=revenue,
                    )
                )
            return metrics

    async def get_audiences(self, account_id: str) -> list[dict]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GRAPH_URL}/act_{account_id}/customaudiences",
                params=self._params({"fields": "id,name,approximate_count,data_source"}),
            )
            if response.status_code != 200:
                return []
            return [
                {
                    "id": aud["id"],
                    "name": aud.get("name", ""),
                    "size": aud.get("approximate_count", 0),
                    "source": aud.get("data_source", {}).get("type", ""),
                }
                for aud in response.json().get("data", [])
            ]
