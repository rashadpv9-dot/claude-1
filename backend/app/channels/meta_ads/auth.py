"""Meta/Facebook Ads OAuth flow handler."""

import json
import uuid

import httpx

from app.channels.base import ChannelAuthHandler, TokenPair
from app.channels.token_manager import token_manager
from app.config import settings
from app.models.ad_account import AdAccount, AdAccountCredentials, Platform

META_AUTH_URL = "https://www.facebook.com/v21.0/dialog/oauth"
META_TOKEN_URL = "https://graph.facebook.com/v21.0/oauth/access_token"
META_GRAPH_URL = "https://graph.facebook.com/v21.0"
META_SCOPES = "ads_management,ads_read,business_management"


class MetaAdsAuthHandler(ChannelAuthHandler):
    async def get_auth_url(
        self, workspace_id: uuid.UUID, organization_id: uuid.UUID
    ) -> tuple[str, str]:
        state = json.dumps({
            "workspace_id": str(workspace_id),
            "organization_id": str(organization_id),
            "platform": Platform.META_ADS.value,
        })

        params = {
            "client_id": settings.meta_ads_app_id,
            "redirect_uri": settings.meta_ads_redirect_uri,
            "response_type": "code",
            "scope": META_SCOPES,
            "state": state,
        }

        auth_url = f"{META_AUTH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        return auth_url, state

    async def handle_callback(self, code: str, state: str, db=None) -> list[dict]:
        state_data = json.loads(state)
        workspace_id = uuid.UUID(state_data["workspace_id"])

        # Exchange code for short-lived token
        async with httpx.AsyncClient() as client:
            response = await client.get(
                META_TOKEN_URL,
                params={
                    "client_id": settings.meta_ads_app_id,
                    "client_secret": settings.meta_ads_app_secret,
                    "redirect_uri": settings.meta_ads_redirect_uri,
                    "code": code,
                },
            )
            token_data = response.json()

        short_token = token_data["access_token"]

        # Exchange for long-lived token
        async with httpx.AsyncClient() as client:
            response = await client.get(
                META_TOKEN_URL,
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": settings.meta_ads_app_id,
                    "client_secret": settings.meta_ads_app_secret,
                    "fb_exchange_token": short_token,
                },
            )
            long_token_data = response.json()

        access_token = long_token_data.get("access_token", short_token)

        # List ad accounts
        accounts = await self._list_ad_accounts(access_token)

        created_accounts = []
        if db:
            for acc in accounts:
                ad_account = AdAccount(
                    id=uuid.uuid4(),
                    workspace_id=workspace_id,
                    platform=Platform.META_ADS.value,
                    platform_account_id=acc["id"],
                    account_name=acc.get("name", ""),
                    is_active=True,
                )
                db.add(ad_account)
                await db.flush()

                creds = AdAccountCredentials(
                    ad_account_id=ad_account.id,
                    access_token_enc=token_manager.encrypt(access_token),
                )
                db.add(creds)
                created_accounts.append({
                    "id": str(ad_account.id),
                    "platform_account_id": acc["id"],
                    "account_name": acc.get("name", ""),
                })

        return created_accounts

    async def _list_ad_accounts(self, access_token: str) -> list[dict]:
        """List accessible Meta ad accounts."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{META_GRAPH_URL}/me/adaccounts",
                params={
                    "access_token": access_token,
                    "fields": "id,name,account_status,currency",
                },
            )
            if response.status_code == 200:
                data = response.json()
                return [
                    {
                        "id": acc["id"].replace("act_", ""),
                        "name": acc.get("name", ""),
                        "currency": acc.get("currency", "USD"),
                    }
                    for acc in data.get("data", [])
                    if acc.get("account_status") == 1  # ACTIVE
                ]
            return []
