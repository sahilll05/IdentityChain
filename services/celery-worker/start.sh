#!/bin/bash
# Celery worker startup script for IdentityChain
# Starts background task processing for both identity and issuer APIs

echo "[Celery Worker] Starting background task processors..."

# Function to run celery worker for a service
run_celery_worker() {
    local service_name=$1
    local service_dir=$2
    local concurrency=$3
    
    echo "[Celery Worker] Starting ${service_name} worker..."
    cd "${service_dir}" || exit 1
    
    celery -A app.celery_app worker \
        --loglevel=info \
        --concurrency=${concurrency} \
        --pool=prefork \
        --task-events \
        --without-gossip \
        --without-mingle \
        --without-heartbeat
}

# Start identity-api celery worker
run_celery_worker "identity-api" "/app/services/identity-api" 4 &
IDENTITY_WORKER_PID=$!

# Start issuer-api celery worker
run_celery_worker "issuer-api" "/app/services/issuer-api" 2 &
ISSUER_WORKER_PID=$!

# Trap signals and cleanup
trap "kill $IDENTITY_WORKER_PID $ISSUER_WORKER_PID" SIGINT SIGTERM

# Wait for workers
wait $IDENTITY_WORKER_PID $ISSUER_WORKER_PID
