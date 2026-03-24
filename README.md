# GCC Ad Intelligence

Competitor ad intelligence platform for Bahrain and GCC markets using Meta Ad Library API.

## Features

- **Meta Ad Library Integration** - Fetch competitor ads across all 6 GCC countries (Bahrain, UAE, Saudi Arabia, Kuwait, Qatar, Oman)
- **CLI Tool** - Command-line interface for fetching, exporting, and reporting
- **Web Dashboard** - Interactive React dashboard with charts and filters
- **Analytics** - Spend tracking, top advertisers, ad trends, country breakdowns
- **Data Export** - Export to CSV or JSON for further analysis

## Setup

### 1. Meta Ad Library API Access

To use this tool, you need a Meta Ad Library API access token:

1. Go to [Meta for Developers](https://developers.facebook.com/) and create a Business-type app
2. Add the **Marketing API** product to your app
3. Apply for [Ad Library API access](https://www.facebook.com/ads/library/api/)
4. Generate a long-lived access token with `ads_read` permission
5. Copy `.env.example` to `.env` and paste your token

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env  # Edit .env with your token
```

### 3. Start the API Server

```bash
cd backend
uvicorn app.main:app --reload
```

API will be available at http://localhost:8000 (docs at /docs).

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Dashboard at http://localhost:3000.

## CLI Usage

```bash
cd backend

# Fetch ads for specific search terms
python cli.py fetch --terms "banking" "insurance" --countries BH AE SA

# Fetch across all GCC countries
python cli.py fetch --terms "real estate" --limit 200

# Export stored ads
python cli.py export --format csv --output bahrain_ads.csv --country BH
python cli.py export --format json

# View summary report
python cli.py report
python cli.py report --country BH

# Manage competitors
python cli.py competitors list
python cli.py competitors add --page-id 123456789 --name "CompanyX" --industry "Banking"
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/ads/` | GET | List ads with filters |
| `/api/ads/fetch` | POST | Trigger new fetch from Meta |
| `/api/ads/{ad_id}` | GET | Get specific ad details |
| `/api/analytics/dashboard` | GET | Dashboard summary data |
| `/api/analytics/advertiser/{page_id}` | GET | Advertiser breakdown |
| `/api/competitors/` | GET/POST | List/add competitors |
| `/api/competitors/{page_id}` | DELETE | Remove competitor |

## Project Structure

```
backend/
  app/
    main.py            # FastAPI application
    config.py          # Settings & environment config
    database.py        # SQLAlchemy database setup
    models.py          # Database models (Ad, Competitor, FetchLog)
    schemas.py         # Pydantic validation schemas
    meta_client.py     # Meta Ad Library API client
    routes/            # API route handlers
    services/          # Business logic (fetching, analytics)
  cli.py               # Command-line interface
frontend/
  src/
    pages/
      Dashboard.jsx    # Analytics dashboard with charts
      AdBrowser.jsx    # Searchable ad table
      FetchAds.jsx     # Fetch trigger UI
```

## GCC Countries Covered

| Code | Country |
|---|---|
| BH | Bahrain |
| AE | United Arab Emirates |
| SA | Saudi Arabia |
| KW | Kuwait |
| QA | Qatar |
| OM | Oman |
