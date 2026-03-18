from fastapi import APIRouter, File, UploadFile, status
from datetime import datetime
from uuid import uuid4
import os
from typing import Optional

router = APIRouter(prefix="/documents", tags=["documents"])

# Create a temporary uploads directory if it doesn't exist
UPLOAD_DIR = "/tmp/documents"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):
    """Upload a document for verification"""
    try:
        document_id = str(uuid4())
        
        # Save file to temporary storage
        file_path = os.path.join(UPLOAD_DIR, f"{document_id}_{file.filename}")
        
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        return {
            "id": document_id,
            "filename": file.filename,
            "size": len(contents),
            "content_type": file.content_type,
            "uploaded_at": datetime.utcnow().isoformat(),
            "status": "uploaded"
        }
    except Exception as e:
        return {
            "error": str(e),
            "status": "failed"
        }, status.HTTP_500_INTERNAL_SERVER_ERROR


@router.get("/{document_id}", status_code=status.HTTP_200_OK)
async def get_document(document_id: str):
    """Get document metadata"""
    return {
        "id": document_id,
        "status": "uploaded",
        "retrieved_at": datetime.utcnow().isoformat()
    }


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
async def delete_document(document_id: str):
    """Delete a document"""
    return {
        "id": document_id,
        "status": "deleted",
        "deleted_at": datetime.utcnow().isoformat()
    }
