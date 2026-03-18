from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def list_users():
    """List all users"""
    return {"users": []}


@router.post("/")
async def create_user(user_data: dict):
    """Create a new user"""
    return {"user_id": "new_user", "data": user_data}


@router.get("/{user_id}")
async def get_user(user_id: str):
    """Get user by ID"""
    return {"user_id": user_id, "status": "active"}


@router.put("/{user_id}")
async def update_user(user_id: str, user_data: dict):
    """Update user"""
    return {"user_id": user_id, "updated": user_data}


@router.delete("/{user_id}")
async def delete_user(user_id: str):
    """Delete user"""
    return {"user_id": user_id, "deleted": True}
