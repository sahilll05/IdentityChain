"""
Celery Worker for Credential Batching and Blockchain Anchoring
Runs periodic tasks to batch credentials, create Merkle trees, and anchor to blockchain
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional
from celery import shared_task
from sqlalchemy import select, and_
from app.core.merkle import batch_credentials, MerkleTree
from app.services.blockchain import BlockchainService
from app.models import Credential, MerkleBatch
from app.database import get_db
import json
import os

logger = logging.getLogger(__name__)


# Configuration
BATCH_SIZE = int(os.getenv("MERKLE_BATCH_SIZE", "100"))
BATCH_INTERVAL = int(os.getenv("MERKLE_BATCH_INTERVAL", "3600"))  # seconds
CREDENTIALS_PER_PAGE = BATCH_SIZE


# Initialize blockchain service
blockchain_service: Optional[BlockchainService] = None


def init_blockchain_service():
    """Initialize blockchain service from environment"""
    global blockchain_service
    
    rpc_url = os.getenv("CELO_RPC", "https://alfajores-forno.celo-testnet.org")
    merkle_anchor = os.getenv("MERKLE_ANCHOR_CONTRACT")
    issuer_registry = os.getenv("ISSUER_REGISTRY_CONTRACT")
    issuer_key = os.getenv("ISSUER_PRIVATE_KEY")
    
    if not all([merkle_anchor, issuer_registry]):
        logger.warning("Blockchain contracts not configured, batching disabled")
        return False
    
    try:
        blockchain_service = BlockchainService(
            rpc_url=rpc_url,
            merkle_anchor_address=merkle_anchor,
            issuer_registry_address=issuer_registry,
            issuer_key=issuer_key,
        )
        logger.info("Blockchain service initialized")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize blockchain service: {e}")
        return False


@shared_task(bind=True, max_retries=3)
def batch_and_anchor_credentials(self, batch_id: Optional[str] = None):
    """
    Batch pending credentials and anchor to blockchain.
    
    This task:
    1. Fetches pending credentials (not yet batched)
    2. Creates a Merkle tree with them
    3. Calculates the root hash
    4. Anchors the root to Celo blockchain
    5. Stores proofs in database
    
    Args:
        batch_id: Optional existing batch ID to process
    """
    try:
        # Initialize blockchain on first run
        if blockchain_service is None:
            init_blockchain_service()
        
        if blockchain_service is None:
            logger.error("Blockchain service not available")
            return {"status": "error", "message": "Blockchain service not configured"}
        
        # Get database session
        db = next(get_db())
        
        try:
            # Get pending credentials
            if batch_id:
                # Process existing batch
                stmt = select(MerkleBatch).where(MerkleBatch.id == batch_id)
                batch = db.execute(stmt).scalar_one_or_none()
                
                if not batch:
                    logger.warning(f"Batch {batch_id} not found")
                    return {"status": "error", "message": "Batch not found"}
                
                credential_ids = json.loads(batch.credential_ids)
            else:
                # Get new pending credentials
                stmt = select(Credential).where(
                    and_(
                        Credential.status == "issued",
                        Credential.merkle_proof == None,  # Not yet in a batch
                    )
                ).limit(BATCH_SIZE)
                
                credentials = db.execute(stmt).scalars().all()
                
                if not credentials:
                    logger.info("No pending credentials to batch")
                    return {"status": "success", "message": "No pending credentials"}
                
                credential_ids = [str(c.id) for c in credentials]
            
            logger.info(f"Batching {len(credential_ids)} credentials")
            
            # Create Merkle tree
            tree = batch_credentials(credential_ids)
            root = tree.root.hex() if tree.root else None
            
            if not root:
                logger.error("Failed to create Merkle tree")
                return {"status": "error", "message": "Merkle tree creation failed"}
            
            # Create batch record if not existing
            if not batch_id:
                batch = MerkleBatch(
                    merkle_root=root,
                    credential_ids=json.dumps(credential_ids),
                    credential_count=len(credential_ids),
                    status="pending",
                    created_at=datetime.utcnow(),
                )
                db.add(batch)
                db.flush()
                batch_id = str(batch.id)
            
            # Anchor to blockchain
            logger.info(f"Anchoring batch {batch_id} to blockchain...")
            tx_hash = blockchain_service.anchor_batch(
                merkle_root=root,
                credential_count=len(credential_ids),
                batch_id=batch_id,
            )
            
            if not tx_hash:
                logger.error("Failed to anchor batch")
                return {
                    "status": "error",
                    "message": "Failed to anchor to blockchain",
                }
            
            logger.info(f"Batch anchored: {tx_hash}")
            
            # Store Merkle proofs for each credential
            for idx, cred_id in enumerate(credential_ids):
                proof = tree.get_proof(idx)
                
                if proof:
                    stmt = select(Credential).where(Credential.id == cred_id)
                    credential = db.execute(stmt).scalar_one()
                    
                    credential.merkle_proof = json.dumps({
                        "merkle_root": root,
                        "leaf_index": idx,
                        "proof_path": [p.hex() for p in proof.proof_path],
                    })
                    credential.batch_id = batch_id
            
            # Update batch status
            if batch:
                batch.status = "anchored"
                batch.transaction_hash = tx_hash
                batch.anchored_at = datetime.utcnow()
            
            db.commit()
            
            logger.info(f"Successfully batched and anchored {len(credential_ids)} credentials")
            
            return {
                "status": "success",
                "batch_id": batch_id,
                "credential_count": len(credential_ids),
                "merkle_root": root,
                "transaction_hash": tx_hash,
            }
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Batching task failed: {e}", exc_info=True)
        
        # Retry with exponential backoff
        retry_delay = (2 ** self.request.retries) * 60  # 1, 2, 4 minutes
        raise self.retry(exc=e, countdown=retry_delay)


@shared_task(bind=True)
def monitor_batch_status(self, batch_id: str):
    """
    Monitor status of a batch transaction.
    Updates confirmation count and status.
    
    Args:
        batch_id: ID of batch to monitor
    """
    try:
        if blockchain_service is None:
            init_blockchain_service()
        
        if blockchain_service is None:
            return {"status": "error", "message": "Blockchain service not available"}
        
        db = next(get_db())
        
        try:
            stmt = select(MerkleBatch).where(MerkleBatch.id == batch_id)
            batch = db.execute(stmt).scalar_one()
            
            if not batch.transaction_hash:
                return {"status": "error", "message": "No transaction hash"}
            
            # Check transaction status
            tx_status = blockchain_service.get_transaction_status(batch.transaction_hash)
            
            if tx_status:
                confirmations = tx_status.get("confirmations", 0)
                
                # Update batch with confirmation count
                batch.confirmations = confirmations
                batch.status = "confirmed" if confirmations >= 12 else "anchored"
                db.commit()
                
                logger.info(f"Batch {batch_id}: {confirmations} confirmations")
                
                return {
                    "status": "success",
                    "batch_id": batch_id,
                    "confirmations": confirmations,
                }
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Failed to monitor batch: {e}")
        return {"status": "error", "message": str(e)}


@shared_task
def check_blockchain_health():
    """
    Periodic task to check blockchain connectivity and health.
    """
    try:
        if blockchain_service is None:
            init_blockchain_service()
        
        if blockchain_service is None:
            return {"status": "error", "message": "Service not initialized"}
        
        network_info = blockchain_service.get_network_info()
        
        if network_info.get("connected"):
            logger.info(f"Blockchain healthy: {network_info}")
            return {"status": "healthy", "network": network_info}
        else:
            logger.warning(f"Blockchain check failed: {network_info}")
            return {"status": "unhealthy", "network": network_info}
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "error", "error": str(e)}


# Celery Beat schedule
# These tasks run periodically:
# - batch_and_anchor_credentials: Every hour
# - check_blockchain_health: Every 5 minutes
# - monitor_batch_status: Every 2 minutes (for recent batches)

CELERY_BEAT_SCHEDULE = {
    "batch-and-anchor": {
        "task": "app.workers.batching_worker.batch_and_anchor_credentials",
        "schedule": timedelta(hours=1),
        "options": {"queue": "blockchain"},
    },
    "check-blockchain-health": {
        "task": "app.workers.batching_worker.check_blockchain_health",
        "schedule": timedelta(minutes=5),
        "options": {"queue": "blockchain"},
    },
}
