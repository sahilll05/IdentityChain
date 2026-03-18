import os
import json
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import ConfigDict, field_validator


class Settings(BaseSettings):
    """Application settings for Identity API"""
    
    model_config = ConfigDict(extra='ignore')  # Ignore extra fields in .env
    
    # App
    APP_NAME: str = "IdentityChain Identity API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # API
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://identity:identity@localhost:5432/identitydb"
    )
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Keycloak/OIDC
    KEYCLOAK_URL: str = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
    KEYCLOAK_REALM: str = os.getenv("KEYCLOAK_REALM", "identitychain")
    KEYCLOAK_CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "identity-api")
    KEYCLOAK_CLIENT_SECRET: Optional[str] = os.getenv("KEYCLOAK_CLIENT_SECRET", None)
    
    # KMS
    KMS_ENDPOINT: Optional[str] = os.getenv("KMS_ENDPOINT", None)
    
    # Blockchain
    CELO_RPC: str = os.getenv(
        "CELO_RPC",
        "https://alfajores-forno.celo-testnet.org"
    )
    CELO_CHAIN_ID: int = int(os.getenv("CELO_CHAIN_ID", "44787"))
    
    # Issuer API
    ISSUER_API_URL: str = os.getenv("ISSUER_API_URL", "http://localhost:7000")
    
    # CORS - Parse from environment or use defaults
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://localhost:3003",
        "http://localhost:5173",
        "http://localhost:8080",
        "http://localhost:8081",
        "http://localhost:8082",
        "http://localhost:8083",
    ]
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from environment variable if it's a string"""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                # If it's not valid JSON, return a list with the default origins
                return [
                    "http://localhost:3000",
                    "http://localhost:3001",
                    "http://localhost:3002",
                    "http://localhost:3003",
                    "http://localhost:5173",
                    "http://localhost:8080",
                    "http://localhost:8081",
                    "http://localhost:8082",
                    "http://localhost:8083",
                ]
        return v


settings = Settings()
