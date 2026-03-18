.PHONY: help up down restart status logs logs-identity logs-issuer logs-keycloak logs-postgres logs-redis \
         health install-all test-all lint-all format-all clean clean-all clean-v down-v \
         db-shell db-reset db-migrate

help:
	@echo "IdentityChain Development Commands"
	@echo ""
	@echo "Service Management:"
	@echo "  make up              - Start all services"
	@echo "  make down            - Stop all services"
	@echo "  make down-v          - Stop all services and remove volumes"
	@echo "  make restart         - Restart all services"
	@echo "  make status          - Show service status"
	@echo "  make logs            - View all logs"
	@echo "  make logs-identity   - View Identity API logs"
	@echo "  make logs-issuer     - View Issuer API logs"
	@echo "  make logs-keycloak   - View Keycloak logs"
	@echo "  make logs-postgres   - View PostgreSQL logs"
	@echo "  make logs-redis      - View Redis logs"
	@echo "  make health          - Check service health"
	@echo ""
	@echo "Development:"
	@echo "  make install-all     - Install all dependencies"
	@echo "  make test-all        - Run all tests"
	@echo "  make lint-all        - Lint all code"
	@echo "  make format-all      - Format all code"
	@echo ""
	@echo "Database:"
	@echo "  make db-shell        - Open PostgreSQL shell"
	@echo "  make db-reset        - Reset database (WARNING: destroys data)"
	@echo "  make db-migrate      - Run database migrations"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean           - Clean build artifacts"
	@echo "  make clean-all       - Clean everything"
	@echo ""

up:
	@echo "Starting all services..."
	docker-compose -f infra/docker/docker-compose.yml up -d
	@echo "Services starting. Wait 30 seconds for full startup."
	@echo "Check status with: make status"

down:
	@echo "Stopping all services..."
	docker-compose -f infra/docker/docker-compose.yml down

down-v: down
	@echo "Removing volumes..."
	docker-compose -f infra/docker/docker-compose.yml down -v

restart: down up
	@echo "Services restarted"

status:
	@echo "Service Status:"
	docker-compose -f infra/docker/docker-compose.yml ps

logs:
	docker-compose -f infra/docker/docker-compose.yml logs -f

logs-identity:
	docker-compose -f infra/docker/docker-compose.yml logs -f identity-api

logs-issuer:
	docker-compose -f infra/docker/docker-compose.yml logs -f issuer-api

logs-keycloak:
	docker-compose -f infra/docker/docker-compose.yml logs -f keycloak

logs-postgres:
	docker-compose -f infra/docker/docker-compose.yml logs -f postgres

logs-redis:
	docker-compose -f infra/docker/docker-compose.yml logs -f redis

health:
	@echo "Checking service health..."
	@echo ""
	@echo "Identity API:"
	@curl -s http://localhost:8000/health | python3 -m json.tool || echo "FAILED"
	@echo ""
	@echo "Issuer API:"
	@curl -s http://localhost:7000/health | python3 -m json.tool || echo "FAILED"
	@echo ""
	@echo "Keycloak:"
	@curl -s http://localhost:8080/health/ready | python3 -m json.tool || echo "FAILED"
	@echo ""
	@echo "PostgreSQL:"
	@curl -s -u identity:identity postgresql://localhost:5432/identitydb || echo "Check with: make db-shell"
	@echo ""

install-all:
	@echo "Installing dependencies..."
	cd services/identity-api && poetry install
	cd services/issuer-api && poetry install
	cd services/zkp-worker && npm install
	@echo "Dependencies installed"

test-all:
	@echo "Running tests..."
	cd services/identity-api && poetry run pytest
	cd services/issuer-api && poetry run pytest
	@echo "Tests completed"

lint-all:
	@echo "Linting code..."
	cd services/identity-api && poetry run flake8 app/
	cd services/issuer-api && poetry run flake8 app/
	@echo "Linting completed"

format-all:
	@echo "Formatting code..."
	cd services/identity-api && poetry run black app/ && poetry run isort app/
	cd services/issuer-api && poetry run black app/ && poetry run isort app/
	@echo "Formatting completed"

db-shell:
	@echo "Connecting to PostgreSQL..."
	docker-compose -f infra/docker/docker-compose.yml exec postgres psql -U identity -d identitydb

db-reset:
	@echo "WARNING: This will destroy all database data!"
	@echo "Press Ctrl+C to cancel, or wait 5 seconds..."
	@sleep 5
	docker-compose -f infra/docker/docker-compose.yml exec postgres psql -U identity -d identitydb -f /docker-entrypoint-initdb.d/init-db.sql

db-migrate:
	@echo "Running database migrations..."
	cd services/identity-api && poetry run alembic upgrade head
	cd services/issuer-api && poetry run alembic upgrade head

clean:
	@echo "Cleaning build artifacts..."
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	@echo "Cleanup completed"

clean-all: down-v clean
	@echo "Full cleanup completed"
