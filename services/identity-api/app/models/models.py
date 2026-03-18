"""
SQLAlchemy Database Models
Complete database models matching the schema from Week 0
"""
from sqlalchemy import (
    Column, String, Boolean, Integer, DateTime, Text, 
    ForeignKey, Enum as SQLEnum, DECIMAL, ARRAY
)
from sqlalchemy.dialects.postgresql import UUID, INET, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import uuid

from .base import Base, TimestampMixin, UUIDMixin


# Enums
class UserRole(str, enum.Enum):
    USER = "user"
    ISSUER_REVIEWER = "issuer_reviewer"
    ISSUER_APPROVER = "issuer_approver"
    ISSUER_ADMIN = "issuer_admin"
    SYSTEM_ADMIN = "system_admin"


class CredentialStatus(str, enum.Enum):
    PENDING = "pending"
    ISSUED = "issued"
    REVOKED = "revoked"
    EXPIRED = "expired"


class RequestStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_INFO = "needs_info"


# Models
class User(Base, UUIDMixin, TimestampMixin):
    """User accounts"""
    __tablename__ = "users"
    
    did = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)  # For local auth
    keycloak_id = Column(String(255), unique=True, nullable=True)
    display_name = Column(String(255), nullable=True)
    role = Column(SQLEnum(UserRole, native_enum=False), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    credentials = relationship("Credential", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, did={self.did})>"


class Issuer(Base, UUIDMixin, TimestampMixin):
    """Trusted credential issuers"""
    __tablename__ = "issuers"
    
    name = Column(String(255), nullable=False)
    did = Column(String(255), unique=True, nullable=False, index=True)
    public_key_fingerprint = Column(Text, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    issuer_metadata = Column(JSONB, nullable=True)
    
    # Relationships
    credentials = relationship("Credential", back_populates="issuer", cascade="all, delete-orphan")
    verification_requests = relationship("VerificationRequest", back_populates="issuer")
    
    def __repr__(self):
        return f"<Issuer(id={self.id}, name={self.name}, did={self.did})>"


class Credential(Base, UUIDMixin, TimestampMixin):
    """Issued verifiable credentials"""
    __tablename__ = "credentials"
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    issuer_id = Column(UUID(as_uuid=True), ForeignKey("issuers.id"), nullable=False)
    credential_type = Column(String(255), nullable=False)
    credential_data = Column(JSONB, nullable=False)
    status = Column(SQLEnum(CredentialStatus, native_enum=False), default=CredentialStatus.PENDING, nullable=False)
    issued_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    merkle_proof = Column(Text, nullable=True)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("merkle_batches.id"), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="credentials")
    issuer = relationship("Issuer", back_populates="credentials")
    
    def __repr__(self):
        return f"<Credential(id={self.id}, type={self.credential_type}, status={self.status})>"


class VerificationRequest(Base, UUIDMixin, TimestampMixin):
    """Credential verification requests"""
    __tablename__ = "verification_requests"
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    issuer_id = Column(UUID(as_uuid=True), ForeignKey("issuers.id"), nullable=False)
    credential_type = Column(String(255), nullable=False)
    status = Column(SQLEnum(RequestStatus, native_enum=False), default=RequestStatus.SUBMITTED, nullable=False)
    supporting_documents = Column(JSONB, nullable=True)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    issuer = relationship("Issuer", back_populates="verification_requests")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    
    def __repr__(self):
        return f"<VerificationRequest(id={self.id}, status={self.status})>"


class MerkleBatch(Base, UUIDMixin, TimestampMixin):
    """Merkle tree batches for blockchain anchoring"""
    __tablename__ = "merkle_batches"
    
    merkle_root = Column(String(255), unique=True, nullable=False, index=True)
    credential_ids = Column(Text, nullable=False)  # JSON string of credential IDs
    credential_count = Column(Integer, nullable=False)
    status = Column(String(50), default="pending", nullable=False)  # pending, anchored, confirmed
    transaction_hash = Column(String(255), nullable=True, index=True)
    confirmations = Column(Integer, default=0)
    anchored_at = Column(DateTime, nullable=True)
    
    # Keep old fields for backwards compatibility
    batch_hash = Column(String(255), unique=True, nullable=True, index=True)
    tree_data = Column(JSONB, nullable=True)
    blockchain_tx_id = Column(String(255), nullable=True, index=True)
    
    def __repr__(self):
        return f"<MerkleBatch(id={self.id}, root={self.merkle_root[:16]}...)>"


class AuditLog(Base, UUIDMixin):
    """System-wide audit trail"""
    __tablename__ = "audit_logs"
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    action = Column(String(255), nullable=False)
    resource_type = Column(String(255), nullable=False)
    resource_id = Column(String(255), nullable=False)
    changes = Column(JSONB, nullable=True)
    ip_address = Column(INET, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, action={self.action})>"


class Revocation(Base, UUIDMixin):
    """Revoked credentials"""
    __tablename__ = "revocations"
    
    credential_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    revocation_reason = Column(Text, nullable=True)
    revoked_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    revoked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Revocation(id={self.id}, credential_id={self.credential_id})>"


class ServiceProvider(Base, UUIDMixin, TimestampMixin):
    """Registered service providers"""
    __tablename__ = "service_providers"
    
    name = Column(String(255), nullable=False)
    did = Column(String(255), unique=True, nullable=False, index=True)
    api_key = Column(String(255), unique=True, nullable=False)
    public_key = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    def __repr__(self):
        return f"<ServiceProvider(id={self.id}, name={self.name})>"
