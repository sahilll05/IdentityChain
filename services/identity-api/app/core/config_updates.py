"""
Configuration Updates for Week 3-4 Blockchain Integration

Add these environment variables and settings to your .env and configuration files
"""

# Environment Variables to Add to .env
"""
# Blockchain Configuration
CELO_RPC=https://alfajores-forno.celo-testnet.org
CELO_CHAIN_ID=44787
MERKLE_ANCHOR_CONTRACT=0x...  # Will be set after deployment
ISSUER_REGISTRY_CONTRACT=0x...  # Will be set after deployment

# Private Keys (for local testing only)
ISSUER_PRIVATE_KEY=0x...  # Your Celo testnet private key

# Merkling Configuration
MERKLE_BATCH_SIZE=100  # Number of credentials per batch
MERKLE_BATCH_INTERVAL=3600  # How often to batch (seconds), 3600 = 1 hour

# Celery Configuration for Workers
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1

# API Configuration
BLOCKCHAIN_API_ENABLED=true
"""

# Database Models to Add
"""
Add these columns and tables to your database:

1. Update credentials table:
   - merkle_proof: String (JSON, stores Merkle proof)
   - batch_id: UUID (foreign key to merkle_batches)

2. Create merkle_batches table:
   CREATE TABLE merkle_batches (
       id UUID PRIMARY KEY,
       merkle_root VARCHAR(255) NOT NULL UNIQUE,
       credential_ids TEXT NOT NULL,  -- JSON array of UUIDs
       credential_count INT NOT NULL,
       status VARCHAR(50),  -- 'pending', 'anchored', 'confirmed'
       transaction_hash VARCHAR(255),
       confirmations INT DEFAULT 0,
       created_at TIMESTAMP,
       anchored_at TIMESTAMP
   )
"""

# Celery Beat Schedule for Periodic Tasks
"""
Add to your celery configuration:

from celery.schedules import crontab
from datetime import timedelta

CELERY_BEAT_SCHEDULE = {
    # Batch credentials every hour
    'batch-and-anchor': {
        'task': 'app.workers.batching_worker.batch_and_anchor_credentials',
        'schedule': timedelta(hours=1),
        'options': {'queue': 'blockchain'},
    },
    # Check blockchain health every 5 minutes
    'check-blockchain-health': {
        'task': 'app.workers.batching_worker.check_blockchain_health',
        'schedule': timedelta(minutes=5),
        'options': {'queue': 'blockchain'},
    },
    # Monitor recent batches every 2 minutes
    'monitor-batches': {
        'task': 'app.workers.batching_worker.monitor_batch_status',
        'schedule': timedelta(minutes=2),
        'options': {'queue': 'blockchain'},
    },
}
"""

# API Router Registration
"""
In your main app.py or routers/__init__.py, add:

from app.api.v1.endpoints import blockchain

app.include_router(blockchain.router)
"""

# Docker Compose Updates
"""
Add these to your docker-compose.yml celery-worker service:

environment:
  - CELO_RPC=https://alfajores-forno.celo-testnet.org
  - MERKLE_ANCHOR_CONTRACT=0x...
  - ISSUER_REGISTRY_CONTRACT=0x...
  - ISSUER_PRIVATE_KEY=0x...
  - MERKLE_BATCH_SIZE=100
  - MERKLE_BATCH_INTERVAL=3600

And add the Celery Beat scheduler:

celery-beat:
  build:
    context: ../../services/identity-api
  container_name: celery-beat
  environment:
    - DATABASE_URL=postgresql+asyncpg://identity:identity@postgres:5432/identitydb
    - REDIS_URL=redis://redis:6379/0
    - CELERY_BROKER_URL=redis://redis:6379/0
    - CELO_RPC=https://alfajores-forno.celo-testnet.org
    - MERKLE_ANCHOR_CONTRACT=0x...
    - ISSUER_REGISTRY_CONTRACT=0x...
  depends_on:
    - postgres
    - redis
    - identity-api
  command: celery -A app.celery_app beat --loglevel=info
  volumes:
    - celery_data:/data
  restart: unless-stopped
"""

# Dependencies to Add
"""
poetry add web3 py-solc-x
npm install --save-dev @openzeppelin/contracts hardhat @nomicfoundation/hardhat-toolbox
"""

# Model Example
"""
At services/identity-api/app/models/merkle_batch.py:

from sqlalchemy import Column, String, Integer, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
from datetime import datetime
import uuid

class MerkleBatch(Base):
    __tablename__ = "merkle_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    merkle_root = Column(String(255), unique=True, nullable=False)
    credential_ids = Column(String, nullable=False)  # JSON string
    credential_count = Column(Integer, nullable=False)
    status = Column(String(50), default="pending")  # pending, anchored, confirmed
    transaction_hash = Column(String(255), nullable=True)
    confirmations = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    anchored_at = Column(DateTime, nullable=True)
"""
