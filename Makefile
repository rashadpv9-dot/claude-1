.PHONY: help dev up down migrate test lint

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

dev: ## Start development services (Postgres + Redis)
	cd infra && docker compose up postgres redis -d

up: ## Start all services
	cd infra && docker compose up -d

down: ## Stop all services
	cd infra && docker compose down

migrate: ## Run database migrations
	cd backend && alembic upgrade head

migrate-new: ## Create new migration (usage: make migrate-new msg="description")
	cd backend && alembic revision --autogenerate -m "$(msg)"

test: ## Run backend tests
	cd backend && python -m pytest tests/ -v

test-cov: ## Run tests with coverage
	cd backend && python -m pytest tests/ -v --cov=app --cov-report=html

lint: ## Run linting
	cd backend && ruff check app/ tests/

format: ## Format code
	cd backend && ruff format app/ tests/

install: ## Install backend dependencies
	cd backend && pip install -e ".[dev,ml]"

run: ## Run backend server locally
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
