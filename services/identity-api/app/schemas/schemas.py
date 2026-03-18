"""
Pydantic Schemas for API Request/Response Validation
Path: services/identity-api/app/schemas/schemas.py
"""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid


# Enums
class UserRole(str, Enum):
    USER = "user"
    ISSUER_REVIEWER = "issuer_reviewer"
    ISSUER_APPROVER = "issuer_approver"
    ISSUER_ADMIN = "issuer_admin"
    SYSTEM_ADMIN = "system_admin"


class CredentialStatus(str, Enum):
    PENDING = "pending"
    ISSUED = "issued"
    REVOKED = "revoked"
    EXPIRED = "expired"


class RequestStatus(str, Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_INFO = "needs_info"


# Base Schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True


# User Schemas
class UserBase(BaseSchema):
    email: EmailStr
    display_name: Optional[str] = None


class UserCreate(UserBase):
    did: str
    password: Optional[str] = None


class UserUpdate(BaseSchema):
    display_name: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    id: uuid.UUID
    did: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseSchema):
    email: EmailStr
    password: str


# Credential Schemas
class CredentialBase(BaseSchema):
    credential_type: str
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class CredentialCreate(CredentialBase):
    user_id: uuid.UUID
    issuer_id: uuid.UUID
    credential_data: Dict[str, Any]


class CredentialResponse(CredentialBase):
    id: uuid.UUID
    status: CredentialStatus
    issued_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class CredentialDetail(CredentialResponse):
    credential_data: Dict[str, Any]
    merkle_proof: Optional[str]
    user_id: uuid.UUID
    issuer_id: uuid.UUID


# Verification Request Schemas
class VerificationRequestCreate(BaseSchema):
    issuer_id: uuid.UUID
    credential_type: str
    supporting_documents: Optional[Dict[str, Any]] = None


class VerificationRequestResponse(BaseSchema):
    id: uuid.UUID
    status: RequestStatus
    credential_type: str
    created_at: datetime
    updated_at: datetime


class VerificationRequestReview(BaseSchema):
    action: RequestStatus
    notes: Optional[str] = None


# Proof Schemas
class ProofRequest(BaseSchema):
    credential_id: uuid.UUID
    claims_to_prove: List[str]


class ProofResponse(BaseSchema):
    proof_id: str
    verified: bool
    timestamp: datetime


# Token Schemas
class Token(BaseSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: Optional[int] = None


# Pagination
class PaginatedResponse(BaseSchema):
    items: List[Any]
    total: int
    skip: int
    limit: int
