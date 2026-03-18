from fastapi import APIRouter, status
from datetime import datetime
from uuid import uuid4
from pydantic import BaseModel
from typing import Optional, Dict, Any

router = APIRouter(prefix="/verification-requests", tags=["requests"])


class VerificationRequestCreate(BaseModel):
    credential_type: str
    issuer_id: str
    supporting_documents: Optional[Dict[str, Any]] = None


class VerificationRequestResponse(BaseModel):
    id: str
    credential_type: str
    issuer_id: str
    status: str
    supporting_documents: Optional[Dict[str, Any]] = None
    created_at: str


@router.get("/", status_code=status.HTTP_200_OK)
async def list_requests(issuer_id: str | None = None, status_filter: str | None = None, skip: int = 0, limit: int = 10):
    """List verification requests"""
    return {
        "requests": [],
        "total": 0,
        "skip": skip,
        "limit": limit
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_request(request_data: VerificationRequestCreate):
    """Create a new verification request"""
    request_id = str(uuid4())
    return {
        "id": request_id,
        "credential_type": request_data.credential_type,
        "issuer_id": request_data.issuer_id,
        "status": "submitted",
        "supporting_documents": request_data.supporting_documents,
        "created_at": datetime.utcnow().isoformat()
    }


@router.get("/{request_id}", status_code=status.HTTP_200_OK)
async def get_request(request_id: str):
    """Get verification request status"""
    return {
        "id": request_id,
        "status": "submitted",
        "created_at": datetime.utcnow().isoformat()
    }


@router.post("/{request_id}/approve", status_code=status.HTTP_200_OK)
async def approve_request(request_id: str, action: str | None = None, notes: str | None = None):
    """Approve a verification request"""
    return {
        "id": request_id,
        "status": "APPROVED",
        "notes": notes,
        "updated_at": datetime.utcnow().isoformat()
    }


@router.post("/{request_id}/reject", status_code=status.HTTP_200_OK)
async def reject_request(request_id: str, action: str | None = None, notes: str | None = None):
    """Reject a verification request"""
    return {
        "id": request_id,
        "status": "REJECTED",
        "notes": notes,
        "updated_at": datetime.utcnow().isoformat()
    }

