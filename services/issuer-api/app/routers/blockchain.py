"""
Blockchain API Endpoints
Handles Celo blockchain interactions via REST API

Your keys go in: infra/docker/.env.issuer-api
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
from app.blockchain.celo_client import celo_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/blockchain", tags=["blockchain"])

class BlockchainStatusResponse(BaseModel):
    connected: bool
    network: str
    chain_id: int
    issuer_address: str
    balance_celo: str
    block_number: int
    gas_price: str

class AnchorBatchRequest(BaseModel):
    batch_id: str
    merkle_root: str

class TransactionStatusResponse(BaseModel):
    status: str
    tx_hash: str
    block_number: int | None = None
    gas_used: int | None = None

@router.get("/status", response_model=BlockchainStatusResponse | dict)
async def blockchain_status():
    """
    Check Celo blockchain status and issuer account balance
    
    Returns:
        - connected: Is connected to Celo
        - network: Network name (alfajores)
        - chain_id: Chain ID (44787)
        - issuer_address: Issuer wallet address
        - balance_celo: CELO balance
        - block_number: Latest block number
        - gas_price: Current gas price in gwei
    """
    try:
        info = celo_client.get_network_info()
        return info
    except Exception as e:
        logger.error(f"Error getting blockchain status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/balance")
async def get_balance():
    """Get CELO balance of issuer account"""
    try:
        balance = celo_client.get_balance()
        return {
            "issuer_address": celo_client.issuer_address,
            "balance_celo": balance,
            "balance_wei": int(float(balance) * 10**18),
        }
    except Exception as e:
        logger.error(f"Error getting balance: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anchor-batch")
async def anchor_merkle_batch(request: AnchorBatchRequest):
    """
    Anchor a Merkle root to Celo blockchain
    
    Args:
        batch_id: Unique batch identifier
        merkle_root: Merkle root hash to anchor
    
    Returns:
        tx_hash: Blockchain transaction hash
        batch_id: Batch identifier
        merkle_root: Anchored merkle root
    """
    try:
        if not celo_client.is_connected():
            raise HTTPException(status_code=503, detail="Not connected to Celo blockchain")
        
        # TODO: Replace with actual contract ABI when deployed
        # For now, just simulate the transaction
        logger.info(f"Anchoring batch {request.batch_id} with root {request.merkle_root}")
        
        return {
            "success": True,
            "tx_hash": "0x" + "0" * 64,  # Placeholder
            "batch_id": request.batch_id,
            "merkle_root": request.merkle_root,
            "network": "alfajores",
            "status": "pending",
            "message": "Contract deployment needed - add contract address to .env.issuer-api",
        }
    except Exception as e:
        logger.error(f"Error anchoring batch: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/transaction/{tx_hash}")
async def get_transaction_status(tx_hash: str):
    """
    Get transaction status from blockchain
    
    Args:
        tx_hash: Transaction hash
    
    Returns:
        status: pending, success, or failed
        block_number: Block number if confirmed
        gas_used: Gas used if confirmed
    """
    try:
        status = celo_client.get_transaction_status(tx_hash)
        return status
    except Exception as e:
        logger.error(f"Error getting transaction status: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/test-connection")
async def test_connection():
    """
    Test Celo blockchain connection and configuration
    
    Use this to verify your keys and setup
    """
    try:
        if not celo_client.is_connected():
            return {
                "connected": False,
                "error": "Not connected to Celo",
                "check": [
                    "✓ Verify CELO_RPC_URL in .env.issuer-api",
                    "✓ Verify ISSUER_PRIVATE_KEY in .env.issuer-api",
                    "✓ Verify ISSUER_ACCOUNT_ADDRESS in .env.issuer-api",
                    "✓ Check internet connection",
                ]
            }
        
        # Test that we can read from blockchain
        info = celo_client.get_network_info()
        balance = celo_client.get_balance()
        
        return {
            "connected": True,
            "status": "✅ All systems operational",
            "network": info.get("network"),
            "chain_id": info.get("chain_id"),
            "issuer_address": info.get("issuer_address"),
            "balance_celo": balance,
            "block_number": info.get("block_number"),
            "next_steps": [
                "1. Fund your account: https://faucet.celo.org",
                "2. Deploy smart contracts: cd contracts && npx hardhat run scripts/deploy.js --network alfajores",
                "3. Add contract addresses to .env.issuer-api",
                "4. Restart services: docker compose restart issuer-api",
            ]
        }
    except Exception as e:
        logger.error(f"Error testing connection: {str(e)}")
        return {
            "connected": False,
            "error": str(e),
            "debug": "Check .env.issuer-api configuration",
        }
