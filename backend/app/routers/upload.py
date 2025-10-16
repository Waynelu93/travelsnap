from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import Dict
import os
import uuid
from pathlib import Path

from ..database import get_db
from ..models import User, Upload
from ..utils.auth import get_current_user
from ..config import get_settings
from ..logging_config import get_logger

router = APIRouter(prefix="/api/upload", tags=["Upload"])
settings = get_settings()
logger = get_logger()

# Ensure upload directory exists
os.makedirs(settings.upload_dir, exist_ok=True)


@router.post("")
async def upload_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Upload user photo"""
    logger.info(f"User {current_user.id} uploading file: {file.filename}")
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in settings.allowed_extensions:
        logger.warning(f"Invalid file type: {file_ext}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {', '.join(settings.allowed_extensions)}"
        )
    
    # Read file content
    content = await file.read()
    file_size = len(content)
    logger.debug(f"File size: {file_size / 1024:.2f} KB")
    
    # Validate file size
    if file_size > settings.max_upload_size:
        logger.warning(f"File too large: {file_size / 1024 / 1024:.2f} MB")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.max_upload_size / 1024 / 1024}MB"
        )
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(settings.upload_dir, unique_filename)
    
    # Save file
    with open(file_path, "wb") as f:
        f.write(content)
    logger.info(f"File saved: {unique_filename}")
    
    # Create database record
    upload = Upload(
        user_id=current_user.id,
        filename=unique_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        mime_type=file.content_type or "image/jpeg"
    )
    
    db.add(upload)
    db.commit()
    db.refresh(upload)
    
    logger.info(f"Upload created successfully (ID: {upload.id})")
    return {
        "id": upload.id,
        "filename": upload.filename,
        "original_filename": upload.original_filename,
        "url": f"{settings.backend_url}/uploads/{unique_filename}",
        "size": file_size
    }


@router.get("")
async def get_uploads(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> list:
    """Get user's uploaded photos"""
    uploads = db.query(Upload).filter(Upload.user_id == current_user.id).all()
    
    return [
        {
            "id": upload.id,
            "filename": upload.filename,
            "original_filename": upload.original_filename,
            "url": f"{settings.backend_url}/uploads/{upload.filename}",
            "size": upload.file_size,
            "created_at": upload.created_at.isoformat()
        }
        for upload in uploads
    ]


@router.delete("/{upload_id}")
async def delete_upload(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an uploaded photo"""
    logger.info(f"User {current_user.id} deleting upload: {upload_id}")
    upload = db.query(Upload).filter(
        Upload.id == upload_id,
        Upload.user_id == current_user.id
    ).first()
    
    if not upload:
        logger.warning(f"Upload not found: {upload_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload not found"
        )
    
    # Delete file from disk
    if os.path.exists(upload.file_path):
        os.remove(upload.file_path)
        logger.info(f"File deleted from disk: {upload.filename}")
    
    # Delete database record
    db.delete(upload)
    db.commit()
    
    logger.info(f"Upload deleted successfully: {upload_id}")
    return {"message": "Upload deleted successfully"}

