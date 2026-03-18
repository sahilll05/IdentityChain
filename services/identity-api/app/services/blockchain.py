"""
Blockchain Service for Celo Integration
Handles Web3 connectivity, contract interaction, and transaction management
"""

import logging
from typing import Optional, Dict, Any, List
from web3 import Web3
from web3.contract import Contract
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class BlockchainService:
    """Service for interacting with Celo blockchain"""
    
    def __init__(
        self,
        rpc_url: str,
        merkle_anchor_address: str,
        issuer_registry_address: str,
        deployer_key: Optional[str] = None,
        issuer_key: Optional[str] = None,
    ):
        """
        Initialize blockchain service.
        
        Args:
            rpc_url: Celo RPC endpoint URL
            merkle_anchor_address: MerkleAnchor contract address
            issuer_registry_address: IssuerRegistry contract address
            deployer_key: Private key for deployment (optional)
            issuer_key: Private key for signing transactions
        """
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.rpc_url = rpc_url
        
        self.merkle_anchor_address = Web3.to_checksum_address(merkle_anchor_address)
        self.issuer_registry_address = Web3.to_checksum_address(issuer_registry_address)
        
        self.issuer_key = issuer_key
        self.issuer_account = None
        
        if issuer_key:
            self.issuer_account = self.w3.eth.account.from_key(issuer_key)
        
        # Load contracts
        self.merkle_anchor = self._load_contract(
            "MerkleAnchor",
            self.merkle_anchor_address,
        )
        self.issuer_registry = self._load_contract(
            "IssuerRegistry",
            self.issuer_registry_address,
        )
    
    def _load_contract(self, contract_name: str, address: str) -> Optional[Contract]:
        """Load contract ABI and create contract instance"""
        try:
            # Try to load ABI from artifacts
            artifacts_dir = Path(__file__).parent.parent.parent.parent.parent / "contracts" / "artifacts" / "contracts"
            abi_file = artifacts_dir / f"{contract_name}.sol" / f"{contract_name}.json"
            
            if not abi_file.exists():
                logger.warning(f"ABI file not found for {contract_name}: {abi_file}")
                return None
            
            with open(abi_file) as f:
                artifact = json.load(f)
                abi = artifact.get("abi", [])
            
            return self.w3.eth.contract(address=address, abi=abi)
        
        except Exception as e:
            logger.error(f"Failed to load contract {contract_name}: {e}")
            return None
    
    def is_connected(self) -> bool:
        """Check if Web3 is connected to blockchain"""
        try:
            return self.w3.is_connected()
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return False
    
    def get_network_info(self) -> Dict[str, Any]:
        """Get current network information"""
        try:
            chain_id = self.w3.eth.chain_id
            latest_block = self.w3.eth.block_number
            
            network_name = "unknown"
            if chain_id == 44787:
                network_name = "alfajores"
            elif chain_id == 42220:
                network_name = "celo-mainnet"
            
            return {
                "network": network_name,
                "chain_id": chain_id,
                "latest_block": latest_block,
                "connected": True,
            }
        
        except Exception as e:
            logger.error(f"Failed to get network info: {e}")
            return {"connected": False, "error": str(e)}
    
    def get_account_balance(self, address: str) -> Optional[float]:
        """Get account balance in CELO"""
        try:
            checksum_address = Web3.to_checksum_address(address)
            balance_wei = self.w3.eth.get_balance(checksum_address)
            balance_celo = self.w3.from_wei(balance_wei, "ether")
            return float(balance_celo)
        
        except Exception as e:
            logger.error(f"Failed to get balance for {address}: {e}")
            return None
    
    def anchor_batch(
        self,
        merkle_root: str,
        credential_count: int,
        batch_id: str,
    ) -> Optional[str]:
        """
        Anchor a Merkle root to blockchain.
        
        Args:
            merkle_root: Root hash (hex string or bytes32)
            credential_count: Number of credentials in batch
            batch_id: Database batch ID for reference
            
        Returns:
            Transaction hash if successful
        """
        try:
            if not self.merkle_anchor or not self.issuer_account:
                logger.error("Contract or account not initialized")
                return None
            
            # Convert root to bytes32 if needed
            if isinstance(merkle_root, str):
                if merkle_root.startswith("0x"):
                    root_bytes = bytes.fromhex(merkle_root[2:])
                else:
                    root_bytes = bytes.fromhex(merkle_root)
            else:
                root_bytes = merkle_root
            
            # Prepare transaction
            tx_dict = self.merkle_anchor.functions.anchorBatch(
                root_bytes,
                credential_count,
                batch_id,
            ).build_transaction({
                "from": self.issuer_account.address,
                "gas": 300000,
                "gasPrice": self.w3.eth.gas_price,
                "nonce": self.w3.eth.get_transaction_count(self.issuer_account.address),
            })
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx_dict, self.issuer_key)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            logger.info(f"Anchored batch {batch_id}: {tx_hash.hex()}")
            
            return tx_hash.hex()
        
        except Exception as e:
            logger.error(f"Failed to anchor batch: {e}")
            return None
    
    def verify_proof(
        self,
        merkle_root: str,
        leaf: str,
        proof: List[str],
    ) -> bool:
        """
        Verify a Merkle proof on-chain.
        
        Args:
            merkle_root: Root hash
            leaf: Leaf hash
            proof: List of proof hashes
            
        Returns:
            True if proof is valid
        """
        try:
            if not self.merkle_anchor:
                logger.error("Contract not initialized")
                return False
            
            # Convert to bytes32
            root_bytes = bytes.fromhex(merkle_root[2:] if merkle_root.startswith("0x") else merkle_root)
            leaf_bytes = bytes.fromhex(leaf[2:] if leaf.startswith("0x") else leaf)
            proof_bytes = [bytes.fromhex(p[2:] if p.startswith("0x") else p) for p in proof]
            
            result = self.merkle_anchor.functions.verifyProof(
                root_bytes,
                leaf_bytes,
                proof_bytes,
            ).call()
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to verify proof: {e}")
            return False
    
    def get_batch_info(self, merkle_root: str) -> Optional[Dict[str, Any]]:
        """Get batch information from contract"""
        try:
            if not self.merkle_anchor:
                return None
            
            # Convert to bytes32
            root_bytes = bytes.fromhex(merkle_root[2:] if merkle_root.startswith("0x") else merkle_root)
            
            batch = self.merkle_anchor.functions.getBatch(root_bytes).call()
            
            return {
                "merkle_root": batch[0].hex(),
                "issuer": batch[1],
                "credential_count": batch[2],
                "timestamp": batch[3],
                "batch_id": batch[4],
                "revoked": batch[5],
            }
        
        except Exception as e:
            logger.error(f"Failed to get batch info: {e}")
            return None
    
    def get_transaction_status(self, tx_hash: str) -> Optional[Dict[str, Any]]:
        """Get transaction status"""
        try:
            # Remove 0x prefix if present
            if not tx_hash.startswith("0x"):
                tx_hash = "0x" + tx_hash
            
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            if receipt is None:
                return {
                    "status": "pending",
                    "confirmations": 0,
                }
            
            current_block = self.w3.eth.block_number
            confirmations = current_block - receipt["blockNumber"]
            
            return {
                "status": "success" if receipt["status"] == 1 else "failed",
                "block_number": receipt["blockNumber"],
                "confirmations": confirmations,
                "gas_used": receipt["gasUsed"],
                "block_hash": receipt["blockHash"].hex(),
            }
        
        except Exception as e:
            logger.error(f"Failed to get transaction status: {e}")
            return None
    
    def estimate_batch_cost(self, credential_count: int) -> Optional[float]:
        """Estimate cost in CELO for anchoring a batch"""
        try:
            # Get current gas price
            gas_price = self.w3.eth.gas_price
            gas_price_gwei = self.w3.from_wei(gas_price, "gwei")
            
            # Estimate gas usage (approximately 50k + 100 per credential)
            estimated_gas = 50000 + (100 * credential_count)
            
            # Calculate cost in CELO
            cost_wei = gas_price * estimated_gas
            cost_celo = self.w3.from_wei(cost_wei, "ether")
            
            return float(cost_celo)
        
        except Exception as e:
            logger.error(f"Failed to estimate cost: {e}")
            return None
