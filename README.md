# AI Marketer - SaaS Platform

AI-powered marketing platform for managing paid social and Google ad campaigns across multiple channels from a single dashboard.

## Features

- **Multi-Channel Management**: Google Ads, Meta Ads, TikTok, LinkedIn, Twitter/X, Snapchat
- **Passwordless Auth**: Magic link login with JWT tokens
- **Multi-Tenant**: Agency → Workspace (Client) → Ad Accounts hierarchy with PostgreSQL RLS
- **Unified Campaign CRUD**: Create, manage, and sync campaigns across all platforms
- **Cross-Channel Analytics**: Unified metrics dashboard with time-series data
- **AI-Powered Optimization**:
  - Budget optimization across channels (scipy constrained optimization)
  - Ad creative generation (Claude API)
  - Performance forecasting (linear regression + day-of-week seasonality)
  - Bidding strategy recommendations (Thompson sampling)
  - Audience insights and cross-platform analysis

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL + Redis
- **Task Queue**: Celery with Redis broker
- **AI**: Anthropic Claude API + scikit-learn + scipy
- **Auth**: JWT + Magic Link (passwordless)

## Quick Start

```bash
# Start Postgres + Redis
make dev

# Install dependencies
make install

# Run migrations
make migrate

# Start the API server
make run

# Run tests
make test
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── api/v1/          # REST API endpoints
│   ├── channels/        # Ad platform adapters (Google, Meta, etc.)
│   ├── core/            # Auth, permissions, exceptions
│   ├── db/              # Database session, tenant context
│   ├── ml/              # AI/ML modules
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   └── tasks/           # Celery background tasks
```
