.PHONY: help backend frontend eval test clean deploy-staging deploy-production

# Default target
help:
	@echo "Voive Agent / Callbird AI - Available Commands"
	@echo ""
	@echo "Development:"
	@echo "  make backend          Start backend API (Python)"
	@echo "  make frontend         Start frontend dev server (Next.js)"
	@echo "  make eval             Run full evaluation benchmark"
	@echo "  make test             Run all tests"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up        Start all services with docker-compose"
	@echo "  make docker-down      Stop all docker services"
	@echo ""
	@echo "Deployment:"
	@echo "  make deploy-staging   Deploy to staging"
	@echo "  make deploy-production Deploy to production"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean            Remove build artifacts"
	@echo "  make install          Install all dependencies"

# Development Commands
backend:
	@echo "🚀 Starting backend API..."
	python -m uvicorn api.app:app --reload --host 0.0.0.0 --port 8000

frontend:
	@echo "🎨 Starting frontend dev server..."
	cd frontend && npm run dev

eval:
	@echo "🧪 Running evaluation benchmark..."
	cd evaluation && PYTHONPATH=../backend python runner.py --all --runs 3

test:
	@echo "🧪 Running all tests..."
	@echo "\n=== Backend Tests ==="
	python -m pytest tests/ -v
	@echo "\n=== Frontend Tests ==="
	cd frontend && npm test
	@echo "\n=== Evaluation Tests ==="
	cd evaluation && PYTHONPATH=../backend pytest tests/ -v

# Docker Commands
docker-up:
	@echo "🐳 Starting all services with Docker..."
	docker-compose up -d
	@echo "✅ Services running:"
	@echo "   Backend:  http://localhost:8000"
	@echo "   Frontend: http://localhost:3000"
	@echo "   Database: localhost:5432"

docker-down:
	@echo "🛑 Stopping all Docker services..."
	docker-compose down

docker-logs:
	docker-compose logs -f

# Installation
install:
	@echo "📦 Installing all dependencies..."
	@echo "\n=== Backend Dependencies ==="
	cd backend && pip install -r requirements.txt
	@echo "\n=== Frontend Dependencies ==="
	cd frontend && npm install
	@echo "✅ All dependencies installed"

# Deployment
deploy-staging:
	@echo "🚀 Deploying to staging..."
	./scripts/deploy.sh staging

deploy-production:
	@echo "🚀 Deploying to production..."
	./scripts/deploy.sh production

# Utilities
clean:
	@echo "🧹 Cleaning build artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Clean complete"

# Knowledge Base
ingest-kb:
	@echo "📚 Ingesting knowledge base..."
	python scripts/ingest_knowledge.py --company ${COMPANY} --source knowledge/kb_articles/${COMPANY}/*.md

# Linting & Formatting
lint:
	@echo "🔍 Linting code..."
	cd backend && pylint **/*.py
	cd frontend && npm run lint

format:
	@echo "✨ Formatting code..."
	cd backend && black .
	cd frontend && npm run format

# Database
db-setup:
	@echo "🗄️ Setting up database..."
	docker run -d --name voive-db -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector

db-migrate:
	@echo "🗄️ Running database migrations..."
	cd backend && alembic upgrade head

# Monitoring
logs-backend:
	tail -f backend/logs/app.log

logs-frontend:
	cd frontend && npm run logs

# Performance
benchmark:
	@echo "⚡ Running performance benchmark..."
	cd evaluation && python benchmark_performance.py

# Security
security-scan:
	@echo "🔒 Running security scan..."
	cd backend && bandit -r .
	cd frontend && npm audit
