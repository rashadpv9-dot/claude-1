"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routes import ads, analytics, competitors

app = FastAPI(
    title="GCC Ad Intelligence",
    description="Competitor ad intelligence for Bahrain and GCC markets using Meta Ad Library",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ads.router)
app.include_router(analytics.router)
app.include_router(competitors.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def root():
    return {
        "name": "GCC Ad Intelligence API",
        "version": "1.0.0",
        "gcc_countries": settings.gcc_countries,
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}
