"""
Merkle Batching Worker for IdentityChain
Handles periodic batching of credentials and blockchain anchoring
"""

import os
import logging
import json
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from celery import Celery, shared_task
from celery.schedules import crontab
import time
import uuid

from merkle_tree import MerkleTree, hash_credential

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Celery configuration
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_BROKER = REDIS_URL
CELERY_BACKEND = REDIS_URL

celery_app = Celery(
    'batching_service',
    broker=CELERY_BROKER,
    backend=CELERY_BACKEND
)

# Celery beat schedule
celery_app.conf.beat_schedule = {
    'batch-credentials-every-5-minutes': {
        'task': 'batching_service.tasks.batch_pending_credentials',
        'schedule': crontab(minute='*/5'),  # Every 5 minutes
    },
    'check-batch-confirmations-every-30-seconds': {
        'task': 'batching_service.tasks.check_batch_confirmations',
        'schedule': 30.0,  # Every 30 seconds
    },
}

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)


class BatchingConfig:
    """Configuration for batching behavior"""
    
    # Maximum number of credentials per batch
    MAX_BATCH_SIZE = int(os.getenv('MAX_BATCH_SIZE', 1000))
    
    # Maximum time to wait before batching (in seconds)
    MAX_BATCH_TIME = int(os.getenv('MAX_BATCH_TIME', 300))  # 5 minutes
    
    # Blockchain configuration
    BLOCKCHAIN_RPC = os.getenv('CELO_RPC', 'https://alfajores-forno.celo-testnet.org')
    MERKLE_ANCHOR_ADDRESS = os.getenv('MERKLE_ANCHOR_ADDRESS', '')
    ISSUER_PRIVATE_KEY = os.getenv('ISSUER_PRIVATE_KEY', '')
    
    # Database configuration
    DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://localhost/identitychain')


class BatchingService:
    """Service to handle credential batching and blockchain anchoring"""
    
    def __init__(self):
        """Initialize batching service"""
        self.config = BatchingConfig()
        self.pending_credentials = []
        self.last_batch_time = datetime.utcnow()
        
    def add_credential_to_batch(self, credential_id: str, credential_data: dict) -> bool:
        """
        Add a credential to the pending batch
        
        Args:
            credential_id: ID of the credential
            credential_data: Credential object data for hashing
            
        Returns:
            True if credential was added, False if batch is ready
        """
        self.pending_credentials.append({
            'id': credential_id,
            'data': credential_data,
            'hash': hash_credential(credential_data),
            'added_at': datetime.utcnow().isoformat()
        })
        
        logger.info(f"Added credential {credential_id} to batch. Pending: {len(self.pending_credentials)}")
        
        # Check if batch is ready
        return self._should_batch()
    
    def _should_batch(self) -> bool:
        """Determine if current batch should be processed"""
        if len(self.pending_credentials) == 0:
            return False
        
        # Batch if we've hit max size
        if len(self.pending_credentials) >= self.config.MAX_BATCH_SIZE:
            logger.info(f"Batch ready: reached max size ({self.config.MAX_BATCH_SIZE})")
            return True
        
        # Batch if max time has elapsed
        time_elapsed = (datetime.utcnow() - self.last_batch_time).total_seconds()
        if time_elapsed >= self.config.MAX_BATCH_TIME:
            logger.info(f"Batch ready: reached max time ({self.config.MAX_BATCH_TIME}s)")
            return True
        
        return False
    
    def create_batch(self) -> Dict[str, Any]:
        """
        Create a Merkle batch from pending credentials
        
        Returns:
            Batch object with merkle_root and credential_ids
        """
        if not self.pending_credentials:
            return None
        
        # Extract leaf hashes
        leaves = [cred['hash'] for cred in self.pending_credentials]
        credential_ids = [cred['id'] for cred in self.pending_credentials]
        
        # Build Merkle tree
        tree = MerkleTree(leaves)
        merkle_root = tree.get_root()
        
        batch = {
            'id': str(uuid.uuid4()),
            'merkle_root': merkle_root,
            'credential_count': len(self.pending_credentials),
            'credential_ids': credential_ids,
            'created_at': datetime.utcnow().isoformat(),
            'status': 'pending',
            'tree_data': {
                'leaves': leaves,
                'proofs': {str(i): tree.get_proof(i) for i in range(len(leaves))}
            }
        }
        
        # Clear pending credentials
        self.pending_credentials = []
        self.last_batch_time = datetime.utcnow()
        
        logger.info(f"Created batch {batch['id']} with {batch['credential_count']} credentials. Root: {merkle_root}")
        
        return batch
    
    @staticmethod
    def compute_batch_hash_offline(credential_ids: List[str], merkle_root: str) -> str:
        """
        Compute hash for a batch offline (for queuing)
        
        Args:
            credential_ids: List of credential IDs in batch
            merkle_root: Merkle root hash
            
        Returns:
            Hash of the batch for deduplication
        """
        import hashlib
        batch_str = json.dumps({
            'credential_ids': sorted(credential_ids),
            'merkle_root': merkle_root
        }, separators=(',', ':'))
        
        return hashlib.sha256(batch_str.encode()).hexdigest()


# Global batching service instance
batching_service = BatchingService()


# Celery tasks
@shared_task(queue='batching', bind=True, max_retries=3)
def add_credential_to_batch_queue(self, credential_id: str, credential_data: dict):
    """
    Celery task to add a credential to the batching queue
    
    Args:
        credential_id: ID of the credential
        credential_data: Credential data for hashing
    """
    try:
        should_batch = batching_service.add_credential_to_batch(credential_id, credential_data)
        
        if should_batch:
            # Trigger batching immediately
            batch_pending_credentials.apply_async(countdown=0)
        
        return {
            'status': 'queued',
            'credential_id': credential_id,
            'pending_count': len(batching_service.pending_credentials)
        }
    
    except Exception as exc:
        logger.error(f"Error adding credential to batch: {exc}")
        self.retry(exc=exc, countdown=5)


@shared_task(queue='batching', bind=True, max_retries=3)
def batch_pending_credentials(self):
    """
    Celery task to batch pending credentials and anchor to blockchain
    
    Runs periodically (every 5 minutes) and creates a Merkle batch
    """
    try:
        if not batching_service.pending_credentials:
            logger.info("No pending credentials to batch")
            return {'status': 'no_credentials'}
        
        # Create batch
        batch = batching_service.create_batch()
        
        if not batch:
            return {'status': 'no_credentials'}
        
        # Save batch to database (would be done here in production)
        logger.info(f"Batch created: {batch['id']}")
        
        # Queue blockchain anchoring
        anchor_batch_to_blockchain.apply_async(
            args=[
                batch['id'],
                batch['merkle_root'],
                batch['credential_ids'],
                batch['credential_count']
            ],
            countdown=2,  # Wait 2 seconds before anchoring
            queue='blockchain'
        )
        
        return {
            'status': 'batched',
            'batch_id': batch['id'],
            'merkle_root': batch['merkle_root'],
            'credential_count': batch['credential_count']
        }
    
    except Exception as exc:
        logger.error(f"Error batching credentials: {exc}")
        self.retry(exc=exc, countdown=10)


@shared_task(queue='blockchain', bind=True, max_retries=5)
def anchor_batch_to_blockchain(self, batch_id: str, merkle_root: str, credential_ids: List[str], credential_count: int):
    """
    Celery task to anchor a batch to the Celo blockchain
    
    Args:
        batch_id: ID of the batch
        merkle_root: Merkle root hash
        credential_ids: List of credential IDs
        credential_count: Number of credentials in batch
    """
    try:
        # In production, this would interact with Web3
        # For now, we'll simulate the blockchain call
        
        logger.info(f"Anchoring batch {batch_id} with root {merkle_root}")
        
        # Simulate blockchain call
        # In production:
        # from app.services.blockchain import BlockchainService
        # blockchain = BlockchainService(
        #     rpc_url=BatchingConfig.BLOCKCHAIN_RPC,
        #     merkle_anchor_address=BatchingConfig.MERKLE_ANCHOR_ADDRESS,
        #     issuer_key=BatchingConfig.ISSUER_PRIVATE_KEY
        # )
        # tx_hash = blockchain.anchor_batch(merkle_root, credential_count, batch_id)
        
        # For testing, generate a mock tx hash
        tx_hash = "0x" + os.urandom(32).hex()
        
        logger.info(f"Anchored batch {batch_id}. TX: {tx_hash}")
        
        # Queue confirmation checking
        check_anchor_confirmations.apply_async(
            args=[batch_id, tx_hash],
            countdown=10,  # Check after 10 seconds
            queue='blockchain'
        )
        
        return {
            'status': 'anchored',
            'batch_id': batch_id,
            'tx_hash': tx_hash,
            'merkle_root': merkle_root
        }
    
    except Exception as exc:
        logger.error(f"Error anchoring batch: {exc}")
        self.retry(exc=exc, countdown=30)


@shared_task(queue='blockchain', bind=True, max_retries=10)
def check_anchor_confirmations(self, batch_id: str, tx_hash: str):
    """
    Celery task to check blockchain confirmations for an anchored batch
    
    Args:
        batch_id: ID of the batch
        tx_hash: Transaction hash on blockchain
    """
    try:
        logger.info(f"Checking confirmations for batch {batch_id}, TX: {tx_hash}")
        
        # In production, would check with Web3
        # from app.services.blockchain import BlockchainService
        # blockchain = BlockchainService(...)
        # tx_status = blockchain.get_transaction_status(tx_hash)
        
        # For testing, simulate confirmed after a few retries
        current_time = datetime.utcnow().timestamp()
        retry_count = self.request.retries
        
        if retry_count >= 3:
            logger.info(f"Batch {batch_id} confirmed after {retry_count} checks")
            # Update batch status to 'confirmed' in database
            return {
                'status': 'confirmed',
                'batch_id': batch_id,
                'tx_hash': tx_hash,
                'confirmations': retry_count
            }
        
        # Keep checking
        self.retry(countdown=10)
    
    except Exception as exc:
        logger.error(f"Error checking confirmations: {exc}")
        self.retry(exc=exc, countdown=10)


@shared_task(queue='blockchain', bind=True, max_retries=3)
def check_batch_confirmations(self):
    """
    Periodic task to check confirmations for all pending batches
    Runs every 30 seconds
    """
    try:
        logger.info("Checking confirmations for pending batches")
        
        # In production, would query database for pending batches
        # and check their confirmation status
        # For now, just log
        
        return {'status': 'checked'}
    
    except Exception as exc:
        logger.error(f"Error in confirmation check: {exc}")
        self.retry(exc=exc, countdown=30)


@shared_task(queue='blockchain', bind=True, max_retries=3)
def generate_merkle_proof(self, credential_id: str, leaves: List[str], target_hash: str):
    """
    Generate Merkle proof for a credential
    
    Args:
        credential_id: ID of the credential
        leaves: All leaf hashes in the batch
        target_hash: Hash of the target credential
        
    Returns:
        Merkle proof
    """
    try:
        tree = MerkleTree(leaves)
        
        # Find index of target hash
        leaf_index = None
        for i, leaf in enumerate(leaves):
            if leaf == target_hash or leaf == target_hash.lstrip('0x'):
                leaf_index = i
                break
        
        if leaf_index is None:
            logger.error(f"Credential {credential_id} not found in batch")
            return {'status': 'error', 'error': 'Credential not in batch'}
        
        proof = tree.get_proof(leaf_index)
        
        logger.info(f"Generated proof for credential {credential_id}")
        
        return {
            'status': 'success',
            'credential_id': credential_id,
            'proof': proof,
            'root': tree.get_root()
        }
    
    except Exception as exc:
        logger.error(f"Error generating proof: {exc}")
        self.retry(exc=exc, countdown=5)


if __name__ == '__main__':
    # Start the Celery worker
    celery_app.start(['worker', '--loglevel=info', '-E'])
