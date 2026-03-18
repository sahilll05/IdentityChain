"""
Enhanced User Management Endpoints with Database Integration
Path: services/identity-api/app/api/v1/endpoints/users.py
"""
from fastapi import APIRouter, HTTPException, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List
import uuid
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, UserRole
from app.schemas.schemas import (
    UserResponse,
    UserCreate,
    UserUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user"""
    
    # Check if email already exists
    stmt = select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if DID already exists
    stmt = select(User).where(User.did == user_data.did)
    result = await db.execute(stmt)
    existing_did = result.scalar_one_or_none()
    
    if existing_did:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="DID already registered"
        )
    
    # Create new user
    new_user = User(
        email=user_data.email,
        did=user_data.did,
        display_name=user_data.display_name,
        role=UserRole.USER,
        is_active=True
    )
    
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user)
    await db.commit()
    
    logger.info(f"New user registered: {new_user.email}")
    return new_user


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current authenticated user information"""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's profile"""
    
    if user_update.display_name is not None:
        current_user.display_name = user_update.display_name
    
    if user_update.is_active is not None:
        current_user.is_active = user_update.is_active
    
    db.add(current_user)
    await db.flush()
    await db.refresh(current_user)
    await db.commit()
    
    return current_user


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user by ID"""
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.get("/", response_model=List[UserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all users (admin only)"""
    if current_user.role not in [UserRole.SYSTEM_ADMIN, UserRole.ISSUER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    stmt = select(User).offset(skip).limit(limit).order_by(User.created_at.desc())
    result = await db.execute(stmt)
    users = result.scalars().all()
    
    return users


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a user (admin only)"""
    if current_user.role != UserRole.SYSTEM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    stmt = select(User).where(User.id == user_id)


@router.put("/{user_id}", status_code=status.HTTP_200_OK)
async def update_user(user_id: str, name: str | None = None, email: str | None = None):
    """Update user information"""
    return {
        "user_id": user_id,
        "name": name,
        "email": email,
        "updated_at": datetime.utcnow().isoformat()
    }


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: str):
    """Delete a user"""
    return None
