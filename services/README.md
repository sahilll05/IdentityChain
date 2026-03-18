# Services

This directory contains all backend microservices for DigiValt.

## Services

### identity-api
User wallet and credential management API
- Port: 8000
- Framework: FastAPI
- Dependencies: PostgreSQL, Redis, Keycloak

### issuer-api
Institution dashboard and credential signing API
- Port: 7000
- Framework: FastAPI
- Dependencies: PostgreSQL, Redis, KMS/Vault

### batching-service
Merkle tree computation and blockchain anchoring
- Framework: Python (Celery worker)
- Dependencies: PostgreSQL, Redis, Web3.py

### zkp-worker
Zero-knowledge proof generation and verification
- Framework: Node.js
- Dependencies: Circom, Snarkjs

## Development

### Setup

```bash
# identity-api
cd identity-api
poetry install
poetry run uvicorn app.main:app --reload

# issuer-api
cd issuer-api
poetry install
poetry run uvicorn app.main:app --reload --port 7000
```

### Testing

```bash
cd identity-api
poetry run pytest
```

### Local with Docker Compose

From the infra/ directory:
```bash
docker-compose up --build
```

## Environment Variables

See `.env.dev` files in each service directory.
