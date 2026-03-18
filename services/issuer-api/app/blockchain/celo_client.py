"""
Celo Blockchain Web3 Client
Handles all blockchain interactions (signing, sending transactions, etc.)

Your keys go in: infra/docker/.env.issuer-api
"""

from web3 import Web3
from eth_account import Account
from eth_account.messages import encode_defunct
import logging
from app.config.celo_config import celo_settings

logger = logging.getLogger(__name__)

class CeloClient:
    """Web3 client for Celo testnet (Alfajores)"""
    
    def __init__(self):
        """Initialize Celo connection and load issuer account"""
        
        # Validate configuration
        if not celo_settings.issuer_private_key:
            logger.warning("⚠️ ISSUER_PRIVATE_KEY not set in .env.issuer-api")
            self.w3 = None
            self.account = None
            return
        
        if not celo_settings.issuer_account_address:
            logger.warning("⚠️ ISSUER_ACCOUNT_ADDRESS not set in .env.issuer-api")
            self.w3 = None
            self.account = None
            return
        
        try:
            # Connect to Celo
            self.w3 = Web3(Web3.HTTPProvider(celo_settings.celo_rpc_url))
            
            if not self.w3.is_connected():
                raise ConnectionError(f"Failed to connect to Celo {celo_settings.celo_network}")
            
            # Load issuer account from private key
            self.account = Account.from_key(celo_settings.issuer_private_key)
            self.issuer_address = self.account.address
            
            logger.info(f"✅ Connected to Celo {celo_settings.celo_network}")
            logger.info(f"📍 Issuer Address: {self.issuer_address}")
            logger.info(f"🔗 RPC URL: {celo_settings.celo_rpc_url}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Celo client: {str(e)}")
            self.w3 = None
            self.account = None
    
    def is_connected(self) -> bool:
        """Check if connected to Celo"""
        if self.w3 is None:
            return False
        return self.w3.is_connected()
    
    def get_balance(self) -> str:
        """Get CELO balance of issuer account"""
        if not self.is_connected():
            return "0"
        
        try:
            balance_wei = self.w3.eth.get_balance(self.issuer_address)
            balance_celo = self.w3.from_wei(balance_wei, 'ether')
            return str(balance_celo)
        except Exception as e:
            logger.error(f"Error getting balance: {str(e)}")
            return "0"
    
    def get_nonce(self) -> int:
        """Get next transaction nonce"""
        if not self.is_connected():
            return 0
        return self.w3.eth.get_transaction_count(self.issuer_address)
    
    def get_gas_price(self) -> int:
        """Get current gas price"""
        if not self.is_connected():
            return 0
        return self.w3.eth.gas_price
    
    def send_transaction(
        self,
        to_address: str,
        contract_abi: list,
        function_name: str,
        *args,
        **kwargs
    ) -> str:
        """
        Send a transaction to the blockchain
        
        Args:
            to_address: Contract address
            contract_abi: Contract ABI
            function_name: Function to call
            *args: Function arguments
            **kwargs: Additional options
        
        Returns:
            Transaction hash
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Celo")
        
        try:
            # Create contract instance
            contract = self.w3.eth.contract(
                address=self.w3.to_checksum_address(to_address),
                abi=contract_abi
            )
            
            # Get function
            function = getattr(contract.functions, function_name)
            
            # Build transaction
            tx = function(*args).build_transaction({
                'from': self.issuer_address,
                'nonce': self.get_nonce(),
                'gas': 500000,
                'gasPrice': self.get_gas_price(),
                'chainId': celo_settings.celo_chain_id,
            })
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(
                tx,
                celo_settings.issuer_private_key
            )
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            tx_hash_str = self.w3.to_hex(tx_hash)
            
            logger.info(f"✅ Transaction sent: {tx_hash_str}")
            return tx_hash_str
            
        except Exception as e:
            logger.error(f"❌ Transaction failed: {str(e)}")
            raise
    
    def sign_message(self, message: str) -> str:
        """Sign a message with issuer private key"""
        if not self.account:
            raise ValueError("Issuer account not configured")
        
        try:
            message_hash = encode_defunct(text=message)
            signed_message = self.w3.eth.account.sign_message(
                message_hash,
                private_key=celo_settings.issuer_private_key
            )
            return signed_message.signature.hex()
        except Exception as e:
            logger.error(f"Message signing failed: {str(e)}")
            raise
    
    def get_transaction_status(self, tx_hash: str) -> dict:
        """Get transaction status"""
        if not self.is_connected():
            return {"status": "disconnected"}
        
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            if receipt is None:
                return {"status": "pending", "tx_hash": tx_hash}
            
            return {
                "status": "success" if receipt['status'] == 1 else "failed",
                "tx_hash": tx_hash,
                "block_number": receipt['blockNumber'],
                "gas_used": receipt['gasUsed'],
            }
        except Exception as e:
            logger.error(f"Error getting transaction status: {str(e)}")
            return {"status": "error", "tx_hash": tx_hash}
    
    def get_network_info(self) -> dict:
        """Get Celo network information"""
        if not self.is_connected():
            return {
                "connected": False,
                "network": celo_settings.celo_network,
            }
        
        try:
            return {
                "connected": True,
                "network": celo_settings.celo_network,
                "chain_id": celo_settings.celo_chain_id,
                "rpc_url": celo_settings.celo_rpc_url,
                "issuer_address": self.issuer_address,
                "balance_celo": self.get_balance(),
                "block_number": self.w3.eth.block_number,
                "gas_price": str(self.w3.from_wei(self.get_gas_price(), 'gwei')),
            }
        except Exception as e:
            logger.error(f"Error getting network info: {str(e)}")
            return {"connected": False, "error": str(e)}

# Singleton instance
celo_client = CeloClient()
