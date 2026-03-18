from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.v1.endpoints import health, users, credentials, proofs, auth

# Try to import blockchain router (optional)
try:
    from app.api.v1.endpoints import blockchain
    blockchain_router_available = True
except Exception as e:
    logger = logging.getLogger(__name__)
    logger.warning(f"Blockchain router not available: {e}")
    blockchain_router_available = False

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="User wallet, credential store, proof generation endpoint",
    version=settings.APP_VERSION,
    docs_url="/docs",
    openapi_url="/openapi.json" if settings.DEBUG else None
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    await init_db()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info(f"Shutting down {settings.APP_NAME}")
    await close_db()

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["authentication"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["users"])
app.include_router(credentials.router, prefix=f"{settings.API_V1_STR}/credentials", tags=["credentials"])
app.include_router(proofs.router, prefix=f"{settings.API_V1_STR}/proofs", tags=["proofs"])

# Include blockchain router if available
if blockchain_router_available:
    app.include_router(blockchain.router, tags=["blockchain"])


@app.get("/")
async def root():
    """Root endpoint"""
    return JSONResponse(
        status_code=200,
        content={
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "docs": "/docs" if settings.DEBUG else None
        }
    )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "service": settings.APP_NAME,
            "environment": settings.ENVIRONMENT
        }
    )

