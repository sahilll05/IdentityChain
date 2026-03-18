"""
Authentication Endpoints
Path: services/identity-api/app/api/v1/endpoints/auth.py
"""
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta
import logging

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_password_hash,
)
from app.core.config import settings
from app.models.models import User, UserRole
from app.schemas.schemas import Token, UserLogin, UserCreate, UserResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    login_data: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with email and password
    Returns JWT access token
    """
    # Get user from database
    stmt = select(User).where(User.email == login_data.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Verify password
    if not user.password_hash:
        # If no password hash exists, for development we allow login
        # In production, this should require password reset
        if login_data.password:  # Still need to send something
            pass  # Allow login for users without password set
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
    else:
        # Verify password against hash
        from app.core.security import verify_password
        if not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
    
    # Create access token
    access_token_expires = timedelta(
        minutes=getattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES', 30)
    )
    access_token = create_access_token(
        data={
            "sub": user.email,
            "role": user.role.value,
            "did": user.did
        },
        expires_delta=access_token_expires
    )
    
    logger.info(f"User logged in: {user.email}")
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=getattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES', 30) * 60
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user
    """
    # Check if email already exists
    stmt = select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if DID already exists
    stmt = select(User).where(User.did == user_data.did)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="DID already registered"
        )
    
    # Hash the password
    password_hash = get_password_hash(user_data.password)
    
    # Create new user
    new_user = User(
        email=user_data.email,
        did=user_data.did,
        display_name=user_data.display_name,
        password_hash=password_hash,
        role=UserRole.USER,
        is_active=True
    )
    
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user)
    await db.commit()
    
    logger.info(f"New user registered: {new_user.email}")
    return new_user


@router.post("/keycloak-callback")
async def keycloak_callback(
    token: dict,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Keycloak OIDC callback
    Create or update user based on Keycloak token
    """
    # Extract user info from Keycloak token
    email = token.get("email")
    keycloak_id = token.get("sub")
    display_name = token.get("name")
    
    if not email or not keycloak_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required token fields"
        )
    
    # Check if user exists
    stmt = select(User).where(User.keycloak_id == keycloak_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        # Create new user from Keycloak
        user = User(
            email=email,
            keycloak_id=keycloak_id,
            display_name=display_name,
            did=f"did:key:{keycloak_id[:20]}",  # Generate temp DID
            is_active=True
        )
        db.add(user)
        await db.flush()
    else:
        # Update existing user
        user.display_name = display_name
    
    await db.commit()
    await db.refresh(user)
    
    return user
