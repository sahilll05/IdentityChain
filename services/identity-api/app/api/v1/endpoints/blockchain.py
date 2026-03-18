"""
Blockchain API Endpoints
REST API for Merkle tree batching and blockchain anchoring
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime
import json
import logging
from typing import Optional, List

from app.core.database import get_db
from app.models import Credential, MerkleBatch
from app.services.blockchain import BlockchainService
from app.workers.batching_worker import batch_and_anchor_credentials
from app.core.security import get_current_user
from sqlalchemy import select, and_
import os

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/blockchain", tags=["blockchain"])

# Initialize blockchain service
blockchain_service: Optional[BlockchainService] = None


def get_blockchain_service() -> Optional[BlockchainService]:
    """Get or initialize blockchain service"""
    global blockchain_service
    
    if blockchain_service:
        return blockchain_service
    
    rpc_url = os.getenv("CELO_RPC", "https://alfajores-forno.celo-testnet.org")
    merkle_anchor = os.getenv("MERKLE_ANCHOR_CONTRACT")
    issuer_registry = os.getenv("ISSUER_REGISTRY_CONTRACT")
    issuer_key = os.getenv("ISSUER_PRIVATE_KEY")
    
    if not all([merkle_anchor, issuer_registry]):
        logger.warning("Blockchain contracts not configured")
        return None
    
    try:
        blockchain_service = BlockchainService(
            rpc_url=rpc_url,
            merkle_anchor_address=merkle_anchor,
            issuer_registry_address=issuer_registry,
            issuer_key=issuer_key,
        )
        return blockchain_service
    except Exception as e:
        logger.error(f"Failed to initialize blockchain service: {e}")
        return None


@router.get("/status")
async def get_blockchain_status():
    """
    Get blockchain connection status and network information
    
    Returns:
        {
            "connected": true,
            "network": "alfajores",
            "chain_id": 44787,
            "latest_block": 12345,
            "merkle_anchor_address": "0x...",
            "issuer_registry_address": "0x...",
        }
    """
    service = get_blockchain_service()
    
    if not service:
        return {
            "connected": False,
            "error": "Blockchain service not configured",
        }
    
    network_info = service.get_network_info()
    
    return {
        **network_info,
        "merkle_anchor_address": service.merkle_anchor_address,
        "issuer_registry_address": service.issuer_registry_address,
    }


@router.get("/batches")
async def list_batches(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    List all Merkle batches
    
    Returns:
        {
            "total": 5,
            "batches": [
                {
                    "id": "uuid",
                    "merkle_root": "0x...",
                    "credential_count": 100,
                    "status": "anchored",
                    "transaction_hash": "0x...",
                    "confirmations": 12,
                    "created_at": "2026-02-18T10:30:00Z",
                    "anchored_at": "2026-02-18T10:35:00Z",
                }
            ]
        }
    """
    try:
        # Get total count
        stmt = select(MerkleBatch)
        total = len(db.execute(stmt).scalars().all())
        
        # Get paginated batches
        stmt = (
            select(MerkleBatch)
            .order_by(MerkleBatch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        batches = db.execute(stmt).scalars().all()
        
        return {
            "total": total,
            "batches": [
                {
                    "id": str(b.id),
                    "merkle_root": b.merkle_root,
                    "credential_count": b.credential_count,
                    "status": b.status,
                    "transaction_hash": b.transaction_hash,
                    "confirmations": b.confirmations,
                    "created_at": b.created_at.isoformat() if b.created_at else None,
                    "anchored_at": b.anchored_at.isoformat() if b.anchored_at else None,
                    "explorer_url": f"https://alfajores.celoscan.io/tx/{b.transaction_hash}" if b.transaction_hash else None,
                }
                for b in batches
            ],
        }
    
    except Exception as e:
        logger.error(f"Failed to list batches: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/batches/{batch_id}")
async def get_batch_details(
    batch_id: str,
    db: Session = Depends(get_db),
):
    """
    Get detailed information about a batch
    
    Returns:
        {
            "id": "uuid",
            "merkle_root": "0x...",
            "credential_count": 100,
            "status": "anchored",
            "transaction_hash": "0x...",
            "confirmations": 12,
            "credential_ids": ["uuid1", "uuid2", ...],
            "created_at": "2026-02-18T10:30:00Z",
            "anchored_at": "2026-02-18T10:35:00Z",
        }
    """
    try:
        stmt = select(MerkleBatch).where(MerkleBatch.id == batch_id)
        batch = db.execute(stmt).scalar_one_or_none()
        
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        credential_ids = json.loads(batch.credential_ids) if batch.credential_ids else []
        
        return {
            "id": str(batch.id),
            "merkle_root": batch.merkle_root,
            "credential_count": batch.credential_count,
            "status": batch.status,
            "transaction_hash": batch.transaction_hash,
            "confirmations": batch.confirmations,
            "credential_ids": credential_ids,
            "created_at": batch.created_at.isoformat() if batch.created_at else None,
            "anchored_at": batch.anchored_at.isoformat() if batch.anchored_at else None,
            "explorer_url": f"https://alfajores.celoscan.io/tx/{batch.transaction_hash}" if batch.transaction_hash else None,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/credentials/{credential_id}/proof")
async def get_credential_proof(
    credential_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """
    Get Merkle proof for a credential
    
    Returns:
        {
            "credential_id": "uuid",
            "merkle_root": "0x...",
            "leaf_index": 42,
            "proof_path": ["0x...", "0x..."],
            "batch_id": "uuid",
            "can_verify_onchain": true,
            "verification_url": "https://alfajores.celoscan.io/tx/...",
        }
    """
    try:
        stmt = select(Credential).where(Credential.id == credential_id)
        credential = db.execute(stmt).scalar_one_or_none()
        
        if not credential:
            raise HTTPException(status_code=404, detail="Credential not found")
        
        # Check ownership
        if credential.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Not authorized")
        
        if not credential.merkle_proof:
            raise HTTPException(status_code=404, detail="Credential not yet batched")
        
        proof_data = json.loads(credential.merkle_proof)
        
        # Get batch info
        batch_id = credential.batch_id
        stmt = select(MerkleBatch).where(MerkleBatch.id == batch_id)
        batch = db.execute(stmt).scalar_one_or_none()
        
        return {
            "credential_id": str(credential_id),
            "merkle_root": proof_data["merkle_root"],
            "leaf_index": proof_data["leaf_index"],
            "proof_path": proof_data["proof_path"],
            "batch_id": str(batch_id),
            "batch_status": batch.status if batch else "unknown",
            "can_verify_onchain": batch.status == "anchored" if batch else False,
            "verification_url": f"https://alfajores.celoscan.io/tx/{batch.transaction_hash}" if batch and batch.transaction_hash else None,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get proof: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin/trigger-batch")
async def trigger_batch(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Trigger immediate batching of pending credentials (admin only)
    
    Returns:
        {
            "status": "success",
            "message": "Batching started",
            "task_id": "uuid",
        }
    """
    try:
        # Check admin role
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Trigger batching task
        task = batch_and_anchor_credentials.delay()
        
        return {
            "status": "success",
            "message": "Batching started",
            "task_id": task.id,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to trigger batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/batches/{batch_id}/monitor")
async def monitor_batch(
    batch_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get real-time monitoring status of a batch
    
    Returns:
        {
            "batch_id": "uuid",
            "status": "confirmed",
            "confirmations": 15,
            "transaction_hash": "0x...",
            "block_number": 12345,
            "gas_used": 123456,
            "timestamp": "2026-02-18T10:35:00Z",
        }
    """
    try:
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        stmt = select(MerkleBatch).where(MerkleBatch.id == batch_id)
        batch = db.execute(stmt).scalar_one_or_none()
        
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        if not batch.transaction_hash:
            return {
                "batch_id": str(batch_id),
                "status": "pending",
                "confirmations": 0,
            }
        
        # Get transaction status from blockchain
        service = get_blockchain_service()
        if service:
            tx_status = service.get_transaction_status(batch.transaction_hash)
            if tx_status:
                return {
                    "batch_id": str(batch_id),
                    **tx_status,
                    "timestamp": batch.anchored_at.isoformat() if batch.anchored_at else None,
                }
        
        return {
            "batch_id": str(batch_id),
            "status": batch.status,
            "confirmations": batch.confirmations,
            "transaction_hash": batch.transaction_hash,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to monitor batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/cost-estimate")
async def estimate_batch_cost(
    credential_count: int = Query(100, ge=1, le=1000),
    current_user = Depends(get_current_user),
):
    """
    Estimate cost of batching credentials
    
    Returns:
        {
            "credential_count": 100,
            "estimated_cost_celo": 0.0005,
            "estimated_cost_usd": 0.0015,
            "gas_price_gwei": 1.5,
            "network": "alfajores",
        }
    """
    try:
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        service = get_blockchain_service()
        if not service:
            raise HTTPException(status_code=503, detail="Blockchain service unavailable")
        
        cost_celo = service.estimate_batch_cost(credential_count)
        
        if cost_celo is None:
            raise HTTPException(status_code=503, detail="Unable to estimate cost")
        
        # Simple USD estimate (1 CELO ≈ $3 as of Feb 2026)
        cost_usd = cost_celo * 3.0
        
        network_info = service.get_network_info()
        
        return {
            "credential_count": credential_count,
            "estimated_cost_celo": round(cost_celo, 10),
            "estimated_cost_usd": round(cost_usd, 4),
            "network": network_info.get("network", "unknown"),
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to estimate cost: {e}")
        raise HTTPException(status_code=500, detail=str(e))
