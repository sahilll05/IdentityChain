# Infrastructure

Deployment and infrastructure configuration for DigiValt.

## Contents

### docker-compose.yml
Local development environment with all services:
- PostgreSQL
- Redis
- Keycloak
- Identity API
- Issuer API

### k8s/
Kubernetes manifests for staging and production

#### staging/
- identity-api.yaml - Identity API deployment
- issuer-api.yaml - Issuer API deployment
- database.yaml - PostgreSQL and PVC

#### production/
- identity-api.yaml - HA Identity API with autoscaling
- issuer-api.yaml - HA Issuer API with autoscaling
- Database: Managed externally (Cloud SQL, RDS)
- Redis: Managed externally (ElastiCache, Memorystore)

### keycloak/
Keycloak identity provider configuration
- realm.json - Realm configuration with clients and roles

## Local Development

```bash
docker-compose up --build
```

## Staging Deployment

```bash
kubectl apply -f k8s/staging/
```

## Production Deployment

```bash
# Create namespace
kubectl create namespace digival

# Create secrets
kubectl create secret generic digival-secrets \
  --from-literal=database-url=postgresql+asyncpg://... \
  -n digival

# Deploy
kubectl apply -f k8s/production/
```

## Monitoring

- Prometheus scraping on `/metrics`
- Grafana dashboards included
- Alert rules via AlertManager
