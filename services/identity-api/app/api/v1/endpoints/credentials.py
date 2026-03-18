"""
Enhanced Credentials Endpoints with Database Integration
Path: services/identity-api/app/api/v1/endpoints/credentials.py
"""
from fastapi import APIRouter, HTTPException, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
import logging
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Credential, Issuer, CredentialStatus
from app.schemas.schemas import (
    CredentialResponse,
    CredentialDetail,
    CredentialCreate
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=List[CredentialResponse])
async def list_credentials(
    status_filter: Optional[CredentialStatus] = None,
    credential_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List credentials for the current user
    
    Can filter by status and type
    """
    # Build query
    stmt = select(Credential).where(Credential.user_id == current_user.id)
    
    # Apply filters
    if status_filter:
        stmt = stmt.where(Credential.status == status_filter)
    
    if credential_type:
        stmt = stmt.where(Credential.credential_type == credential_type)
    
    # Order by creation date (newest first)
    stmt = stmt.order_by(Credential.created_at.desc())
    stmt = stmt.offset(skip).limit(limit)
    
    # Execute query with eager loading of issuer
    stmt = stmt.options(selectinload(Credential.issuer))
    result = await db.execute(stmt)
    credentials = result.scalars().all()
    
    return credentials


@router.get("/{credential_id}", response_model=CredentialDetail)
async def get_credential(
    credential_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed credential information"""
    stmt = select(Credential).where(
        and_(
            Credential.id == credential_id,
            Credential.user_id == current_user.id
        )
    ).options(selectinload(Credential.issuer))
    
    result = await db.execute(stmt)
    credential = result.scalar_one_or_none()
    
    if not credential:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )
    
    return credential


@router.post("/", response_model=CredentialResponse, status_code=status.HTTP_201_CREATED)
async def store_credential(
    credential_data: CredentialCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Store a new credential"""
    # Verify issuer exists
    stmt = select(Issuer).where(Issuer.id == credential_data.issuer_id)
    result = await db.execute(stmt)
    issuer = result.scalar_one_or_none()
    
    if not issuer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issuer not found"
        )
    
    # Create credential
    new_credential = Credential(
        user_id=current_user.id,
        issuer_id=credential_data.issuer_id,
        credential_type=credential_data.credential_type,
        credential_data=credential_data.credential_data,
        status=CredentialStatus.ISSUED,
        issued_at=datetime.utcnow()
    )
    
    db.add(new_credential)
    await db.flush()
    await db.refresh(new_credential)
    await db.commit()
    
    logger.info(f"Credential stored for user {current_user.id}")
    return new_credential


@router.get("/{credential_id}/merkle-proof")
async def get_merkle_proof(
    credential_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get Merkle proof for a credential"""
    stmt = select(Credential).where(
        and_(
            Credential.id == credential_id,
            Credential.user_id == current_user.id
        )
    )
    
    result = await db.execute(stmt)
    credential = result.scalar_one_or_none()
    
    if not credential:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )
    
    if not credential.merkle_proof:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Merkle proof not available for this credential"
        )
    
    return {"merkle_proof": credential.merkle_proof}


@router.get("/stats/summary")
async def get_credentials_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get credential statistics for the current user"""
    stmt = select(Credential).where(Credential.user_id == current_user.id)
    result = await db.execute(stmt)
    all_credentials = result.scalars().all()
    
    # Count by status
    total = len(all_credentials)
    issued_count = sum(1 for c in all_credentials if c.status == CredentialStatus.ISSUED)
    pending_count = sum(1 for c in all_credentials if c.status == CredentialStatus.PENDING)
    revoked_count = sum(1 for c in all_credentials if c.status == CredentialStatus.REVOKED)
    
    return {
        "total_credentials": total,
        "issued": issued_count,
        "pending": pending_count,
        "revoked": revoked_count
    }


@router.delete("/{credential_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_credential(
    credential_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke a credential"""
    stmt = select(Credential).where(
        and_(
            Credential.id == credential_id,
            Credential.user_id == current_user.id
        )
    )
    
    result = await db.execute(stmt)
    credential = result.scalar_one_or_none()
    
    if not credential:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )
    
    credential.status = CredentialStatus.REVOKED
    db.add(credential)
    await db.commit()
    
    logger.info(f"Credential {credential_id} revoked")

