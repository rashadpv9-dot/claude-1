from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.workspaces import router as workspaces_router
from app.api.v1.channels import router as channels_router
from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.ai import router as ai_router

api_v1_router = APIRouter()

api_v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(workspaces_router, prefix="/workspaces", tags=["Workspaces"])
api_v1_router.include_router(channels_router, prefix="/channels", tags=["Channels"])
api_v1_router.include_router(campaigns_router, prefix="/campaigns", tags=["Campaigns"])
api_v1_router.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
api_v1_router.include_router(ai_router, prefix="/ai", tags=["AI"])
