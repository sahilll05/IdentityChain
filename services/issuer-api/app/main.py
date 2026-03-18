from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from app.core.config import settings
from app.api.v1.endpoints import health, requests as requests_routes, issuance, dashboard, documents

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="Document intake & signing orchestration (connects to KMS)",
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

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(requests_routes.router, prefix=settings.API_V1_STR, tags=["requests"])
app.include_router(issuance.router, prefix=settings.API_V1_STR, tags=["issuance"])
app.include_router(dashboard.router, prefix=settings.API_V1_STR, tags=["dashboard"])
app.include_router(documents.router, prefix=settings.API_V1_STR, tags=["documents"])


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

