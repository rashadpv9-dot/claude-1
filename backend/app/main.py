from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        description="AI-powered marketing platform for paid social and Google channels",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.api.v1.router import api_v1_router

    application.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    @application.get("/health")
    async def health_check():
        return {"status": "healthy", "service": settings.app_name}

    return application


app = create_app()
