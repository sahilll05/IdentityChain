from fastapi import APIRouter, status
from datetime import datetime

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_dashboard_stats(issuer_id: str):
    """Get issuer dashboard statistics"""
    return {
        "issuer_id": issuer_id,
        "pending_requests": 5,
        "issued_count": 42,
        "revoked_count": 2,
        "total_credentials": 40,
        "last_issuance": datetime.utcnow().isoformat()
    }


@router.get("/activity", status_code=status.HTTP_200_OK)
async def get_recent_activity(issuer_id: str, limit: int = 10):
    """Get recent activity log"""
    return {
        "issuer_id": issuer_id,
        "activities": [],
        "total": 0,
        "retrieved_at": datetime.utcnow().isoformat()
    }
