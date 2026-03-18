"""
Database initialization script - Create test users
Run this after docker-compose is up
"""
import asyncio
import sys
import os
sys.path.insert(0, '/app')

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models.models import User, UserRole, Issuer
from app.core.config import settings
from datetime import datetime
import uuid


async def init_test_data():
    """Initialize test users and issuers"""
    # Import password hashing here to avoid module-level issues
    from app.core.security import get_password_hash
    
    engine = create_async_engine(settings.DATABASE_URL)
    
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        try:
            # Hash password here, not at module level
            password_hash = get_password_hash("password123")
            
            # Create test users with hashed passwords
            users = [
                User(
                    id=uuid.uuid4(),
                    did="did:key:z6Mkha7XgBZDvotzL1xv3qFSDuWspvpd6mFWP4CG78bkWkEsqR",
                    email="user@example.com",
                    display_name="Test User",
                    password_hash=password_hash,
                    role=UserRole.USER,
                    is_active=True,
                    keycloak_id=None
                ),
                User(
                    id=uuid.uuid4(),
                    did="did:key:z6Mkt7PJLrNx7yLa2R2P4yjV4sT8qW9zR2P4yjV4sT8qW9zR",
                    email="issuer@demo-university.edu",
                    display_name="Issuer Admin",
                    password_hash=password_hash,
                    role=UserRole.ISSUER_ADMIN,
                    is_active=True,
                    keycloak_id=None
                ),
                User(
                    id=uuid.uuid4(),
                    did="did:key:z6Mks8Nt9PqRsWxYzAbCdEfGhIjKlMnOpQrStUvWxYzAbCd",
                    email="admin@identitychain.local",
                    display_name="System Admin",
                    password_hash=password_hash,
                    role=UserRole.SYSTEM_ADMIN,
                    is_active=True,
                    keycloak_id=None
                )
            ]
            
            for user in users:
                session.add(user)
            
            # Create test issuer
            issuer = Issuer(
                id=uuid.uuid4(),
                name="Demo University",
                did="did:key:z6MkjKnJqPrStUvWxYzAbCdEfGhIjKlMnOpQrStUvWxYzAbCd",
                public_key_fingerprint="$sha256:8a9d8c4b2f6e1a3c5d7f9b1e3a5c7d9f1b3e5a7c9d1e3a5c7d9f1b3e5a7c9d",
                is_verified=True
            )
            session.add(issuer)
            
            await session.commit()
            print("✅ Test data created successfully!")
            print("Users created:")
            print("  - user@example.com / password123 (role: user)")
            print("  - issuer@demo-university.edu / password123 (role: issuer_admin)")
            print("  - admin@identitychain.local / password123 (role: system_admin)")
            print("\n✅ Ready for login testing!")
            
        except Exception as e:
            await session.rollback()
            if "duplicate key" in str(e).lower():
                print("✅ Test data already exists in database!")
                print("   You can proceed with login testing")
            else:
                print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()

if __name__ == "__main__":
    asyncio.run(init_test_data())


