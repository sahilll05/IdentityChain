"""
Celo Blockchain Configuration
Add your environment variables to infra/docker/.env.issuer-api
"""

import os
from pydantic_settings import BaseSettings

class CeloSettings(BaseSettings):
    # Celo Network Config
    celo_network: str = os.getenv("CELO_NETWORK", "Celo_Sepolia_Testnet")
    celo_rpc_url: str = os.getenv("CELO_RPC_URL", "forno.celo-sepolia.celo-testnet.org")
    celo_chain_id: int = int(os.getenv("CELO_CHAIN_ID", "11142220"))
    
    # Issuer Wallet Credentials
    # ⬇️ PUT YOUR KEYS IN infra/docker/.env.issuer-api ⬇️
    issuer_private_key: str = os.getenv("ISSUER_PRIVATE_KEY", "")
    issuer_account_address: str = os.getenv("ISSUER_ACCOUNT_ADDRESS", "")
    
    # Smart Contract Addresses (after deployment)
    merkle_anchor_contract_address: str = os.getenv("MERKLE_ANCHOR_CONTRACT_ADDRESS", "0x0000000000000000000000000000000000000000")
    issuer_registry_contract_address: str = os.getenv("ISSUER_REGISTRY_CONTRACT_ADDRESS", "0x0000000000000000000000000000000000000000")
    revocation_registry_contract_address: str = os.getenv("REVOCATION_REGISTRY_CONTRACT_ADDRESS", "0x0000000000000000000000000000000000000000")
    
    # Web3.Storage (optional)
    web3_storage_token: str = os.getenv("WEB3_STORAGE_TOKEN", "")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

celo_settings = CeloSettings()
