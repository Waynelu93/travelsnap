from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from pydantic import BaseModel, Field

from ..database import get_db
from ..models import User, PhotoSet, PhotoSetImage, Upload
from ..utils.auth import get_current_user
from ..logging_config import get_logger

router = APIRouter(prefix="/api/photo-sets", tags=["Photo Sets"])
logger = get_logger()


class CreatePhotoSetRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    upload_ids: List[int] = Field(..., min_items=2, max_items=5)


class UpdatePhotoSetRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    upload_ids: Optional[List[int]] = Field(None, min_items=2, max_items=5)


@router.post("")
async def create_photo_set(
    request: CreatePhotoSetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Create a new photo set"""
    logger.info(f"User {current_user.id} creating photo set: {request.name}")
    
    # Validate that all uploads exist and belong to the user
    uploads = db.query(Upload).filter(
        Upload.id.in_(request.upload_ids),
        Upload.user_id == current_user.id
    ).all()
    
    if len(uploads) != len(request.upload_ids):
        logger.warning(f"Invalid upload IDs for user {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more uploads not found or do not belong to you"
        )
    
    # Create photo set
    photo_set = PhotoSet(
        user_id=current_user.id,
        name=request.name,
        description=request.description
    )
    
    db.add(photo_set)
    db.flush()  # Get the photo_set.id
    
    # Create photo set images with order
    for order, upload_id in enumerate(request.upload_ids):
        photo_set_image = PhotoSetImage(
            photo_set_id=photo_set.id,
            upload_id=upload_id,
            order=order
        )
        db.add(photo_set_image)
    
    db.commit()
    db.refresh(photo_set)
    
    logger.info(f"Photo set created successfully (ID: {photo_set.id})")
    
    # Return photo set with images
    return _format_photo_set(photo_set, db)


@router.get("")
async def get_photo_sets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """Get user's photo sets"""
    photo_sets = db.query(PhotoSet).filter(
        PhotoSet.user_id == current_user.id
    ).order_by(PhotoSet.created_at.desc()).all()
    
    return [_format_photo_set(ps, db) for ps in photo_sets]


@router.get("/{photo_set_id}")
async def get_photo_set(
    photo_set_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Get a specific photo set"""
    photo_set = db.query(PhotoSet).filter(
        PhotoSet.id == photo_set_id,
        PhotoSet.user_id == current_user.id
    ).first()
    
    if not photo_set:
        logger.warning(f"Photo set not found: {photo_set_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo set not found"
        )
    
    return _format_photo_set(photo_set, db)


@router.put("/{photo_set_id}")
async def update_photo_set(
    photo_set_id: int,
    request: UpdatePhotoSetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Update a photo set"""
    logger.info(f"User {current_user.id} updating photo set: {photo_set_id}")
    
    photo_set = db.query(PhotoSet).filter(
        PhotoSet.id == photo_set_id,
        PhotoSet.user_id == current_user.id
    ).first()
    
    if not photo_set:
        logger.warning(f"Photo set not found: {photo_set_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo set not found"
        )
    
    # Update name and description if provided
    if request.name is not None:
        photo_set.name = request.name
    if request.description is not None:
        photo_set.description = request.description
    
    # Update photos if provided
    if request.upload_ids is not None:
        # Validate uploads
        uploads = db.query(Upload).filter(
            Upload.id.in_(request.upload_ids),
            Upload.user_id == current_user.id
        ).all()
        
        if len(uploads) != len(request.upload_ids):
            logger.warning(f"Invalid upload IDs for user {current_user.id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more uploads not found or do not belong to you"
            )
        
        # Delete existing photo set images
        db.query(PhotoSetImage).filter(
            PhotoSetImage.photo_set_id == photo_set_id
        ).delete()
        
        # Create new photo set images
        for order, upload_id in enumerate(request.upload_ids):
            photo_set_image = PhotoSetImage(
                photo_set_id=photo_set.id,
                upload_id=upload_id,
                order=order
            )
            db.add(photo_set_image)
    
    db.commit()
    db.refresh(photo_set)
    
    logger.info(f"Photo set updated successfully: {photo_set_id}")
    return _format_photo_set(photo_set, db)


@router.delete("/{photo_set_id}")
async def delete_photo_set(
    photo_set_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a photo set"""
    logger.info(f"User {current_user.id} deleting photo set: {photo_set_id}")
    
    photo_set = db.query(PhotoSet).filter(
        PhotoSet.id == photo_set_id,
        PhotoSet.user_id == current_user.id
    ).first()
    
    if not photo_set:
        logger.warning(f"Photo set not found: {photo_set_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo set not found"
        )
    
    # Delete photo set (cascade will delete photo_set_images)
    db.delete(photo_set)
    db.commit()
    
    logger.info(f"Photo set deleted successfully: {photo_set_id}")
    return {"message": "Photo set deleted successfully"}


def _format_photo_set(photo_set: PhotoSet, db: Session) -> Dict:
    """Helper function to format photo set for response"""
    from ..config import get_settings
    settings = get_settings()
    
    # Get images ordered by order field
    photo_set_images = db.query(PhotoSetImage).filter(
        PhotoSetImage.photo_set_id == photo_set.id
    ).order_by(PhotoSetImage.order).all()
    
    images = []
    for psi in photo_set_images:
        upload = db.query(Upload).filter(Upload.id == psi.upload_id).first()
        if upload:
            images.append({
                "id": upload.id,
                "filename": upload.filename,
                "original_filename": upload.original_filename,
                "url": f"{settings.backend_url}/uploads/{upload.filename}",
                "order": psi.order
            })
    
    return {
        "id": photo_set.id,
        "name": photo_set.name,
        "description": photo_set.description,
        "images": images,
        "image_count": len(images),
        "created_at": photo_set.created_at.isoformat(),
        "updated_at": photo_set.updated_at.isoformat()
    }

