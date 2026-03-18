"""Google Ads OAuth flow handler."""

import json
import uuid

import httpx

from app.channels.base import ChannelAuthHandler, TokenPair
from app.channels.token_manager import token_manager
from app.config import settings
from app.models.ad_account import AdAccount, AdAccountCredentials, Platform

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_ADS_SCOPES = "https://www.googleapis.com/auth/adwords"


class GoogleAdsAuthHandler(ChannelAuthHandler):
    async def get_auth_url(
        self, workspace_id: uuid.UUID, organization_id: uuid.UUID
    ) -> tuple[str, str]:
        state = json.dumps({
            "workspace_id": str(workspace_id),
            "organization_id": str(organization_id),
            "platform": Platform.GOOGLE_ADS.value,
        })

        params = {
            "client_id": settings.google_ads_client_id,
            "redirect_uri": settings.google_ads_redirect_uri,
            "response_type": "code",
            "scope": GOOGLE_ADS_SCOPES,
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }

        auth_url = f"{GOOGLE_AUTH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        return auth_url, state

    async def handle_callback(self, code: str, state: str, db=None) -> list[dict]:
        state_data = json.loads(state)
        workspace_id = uuid.UUID(state_data["workspace_id"])

        # Exchange code for tokens
        async with httpx.AsyncClient() as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": settings.google_ads_client_id,
                    "client_secret": settings.google_ads_client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.google_ads_redirect_uri,
                },
            )
            token_data = response.json()

        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token")

        # List accessible ad accounts using Google Ads API
        accounts = await self._list_accounts(access_token)

        created_accounts = []
        if db:
            for acc in accounts:
                ad_account = AdAccount(
                    id=uuid.uuid4(),
                    workspace_id=workspace_id,
                    platform=Platform.GOOGLE_ADS.value,
                    platform_account_id=acc["id"],
                    account_name=acc.get("name", ""),
                    is_active=True,
                )
                db.add(ad_account)
                await db.flush()

                creds = AdAccountCredentials(
                    ad_account_id=ad_account.id,
                    access_token_enc=token_manager.encrypt(access_token),
                    refresh_token_enc=token_manager.encrypt(refresh_token) if refresh_token else None,
                    extra_data={"developer_token": settings.google_ads_developer_token},
                )
                db.add(creds)
                created_accounts.append({
                    "id": str(ad_account.id),
                    "platform_account_id": acc["id"],
                    "account_name": acc.get("name", ""),
                })

        return created_accounts

    async def _list_accounts(self, access_token: str) -> list[dict]:
        """List accessible Google Ads customer accounts."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://googleads.googleapis.com/v17/customers:listAccessibleCustomers",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "developer-token": settings.google_ads_developer_token,
                },
            )
            if response.status_code == 200:
                data = response.json()
                return [
                    {"id": cid.split("/")[-1], "name": f"Account {cid.split('/')[-1]}"}
                    for cid in data.get("resourceNames", [])
                ]
            return []
