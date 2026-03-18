from fastapi import APIRouter, status
from datetime import datetime
from uuid import uuid4

router = APIRouter(prefix="/issuance", tags=["issuance"])


@router.post("/sign-credential", status_code=status.HTTP_201_CREATED)
async def sign_credential(request_id: str, claims: dict):
    """Sign and issue a credential"""
    return {
        "credential_id": str(uuid4()),
        "request_id": request_id,
        "status": "signed",
        "issued_at": datetime.utcnow().isoformat()
    }


@router.get("/credentials", status_code=status.HTTP_200_OK)
async def list_credentials(issuer_id: str | None = None, skip: int = 0, limit: int = 10):
    """List issued credentials"""
    return {
        "credentials": [],
        "total": 0,
        "skip": skip,
        "limit": limit
    }


@router.post("/credentials/{credential_id}/revoke", status_code=status.HTTP_200_OK)
async def revoke_credential(credential_id: str, reason: str | None = None):
    """Revoke an issued credential"""
    return {
        "credential_id": credential_id,
        "revoked": True,
        "reason": reason,
        "revoked_at": datetime.utcnow().isoformat()
    }
