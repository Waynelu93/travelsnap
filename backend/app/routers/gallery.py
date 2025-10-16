from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
import os

from ..database import get_db
from ..models import User, GeneratedImage, PhotoSetImage
from ..utils.auth import get_current_user
from ..config import get_settings
from ..logging_config import get_logger

router = APIRouter(prefix="/api/gallery", tags=["Gallery"])
settings = get_settings()
logger = get_logger()


@router.get("")
async def get_gallery(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    group_by_place: bool = False
) -> Dict:
    """Get user's generated images gallery, optionally grouped by place"""
    
    generated_images = db.query(GeneratedImage).filter(
        GeneratedImage.user_id == current_user.id
    ).order_by(GeneratedImage.created_at.desc()).all()
    
    result = []
    for img in generated_images:
        # Determine source (single photo or photo set)
        source_info = {}
        if img.source_photo_id and img.source_photo:
            # Single photo
            source_info = {
                "type": "single",
                "source_photo_url": f"{settings.backend_url}/uploads/{img.source_photo.filename}"
            }
        elif img.photo_set_id and img.photo_set:
            # Photo set - get first photo as thumbnail
            photo_set_images = db.query(PhotoSetImage).filter(
                PhotoSetImage.photo_set_id == img.photo_set_id
            ).order_by(PhotoSetImage.order).first()
            
            if photo_set_images and photo_set_images.upload:
                source_info = {
                    "type": "photo_set",
                    "photo_set_name": img.photo_set.name,
                    "source_photo_url": f"{settings.backend_url}/uploads/{photo_set_images.upload.filename}"
                }
            else:
                source_info = {
                    "type": "photo_set",
                    "photo_set_name": img.photo_set.name,
                    "source_photo_url": None
                }
        else:
            # Fallback
            source_info = {
                "type": "unknown",
                "source_photo_url": None
            }
        
        result.append({
            "id": img.id,
            "url": f"{settings.backend_url}/uploads/generated/{img.filename}",
            "place_id": img.place_id,
            "place_name": img.place.name,
            "place_address": img.place.address,
            "place_city": img.place.city,
            **source_info,
            "created_at": img.created_at.isoformat()
        })
    
    # Group by place if requested
    if group_by_place:
        grouped = {}
        for img in result:
            place_id = img["place_id"]
            if place_id not in grouped:
                grouped[place_id] = {
                    "place_id": place_id,
                    "place_name": img["place_name"],
                    "place_address": img["place_address"],
                    "place_city": img["place_city"],
                    "images": []
                }
            grouped[place_id]["images"].append(img)
        
        return {
            "grouped": True,
            "places": list(grouped.values())
        }
    
    return {
        "grouped": False,
        "images": result
    }


@router.get("/{image_id}")
async def get_image_detail(
    image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Get detailed information about a generated image"""
    
    image = db.query(GeneratedImage).filter(
        GeneratedImage.id == image_id,
        GeneratedImage.user_id == current_user.id
    ).first()
    
    if not image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found"
        )
    
    # Determine source (single photo or photo set)
    source_data: Dict = {}
    if image.source_photo_id and image.source_photo:
        # Single photo
        source_data = {
            "type": "single",
            "source_photo": {
                "id": image.source_photo.id,
                "url": f"{settings.backend_url}/uploads/{image.source_photo.filename}",
            }
        }
    elif image.photo_set_id and image.photo_set:
        # Photo set - get all photos
        photo_set_images = db.query(PhotoSetImage).filter(
            PhotoSetImage.photo_set_id == image.photo_set_id
        ).order_by(PhotoSetImage.order).all()
        
        photos = []
        for psi in photo_set_images:
            if psi.upload:
                photos.append({
                    "id": psi.upload.id,
                    "url": f"{settings.backend_url}/uploads/{psi.upload.filename}",
                    "filename": psi.upload.original_filename
                })
        
        source_data = {
            "type": "photo_set",
            "photo_set": {
                "id": image.photo_set.id,
                "name": image.photo_set.name,
                "photos": photos
            }
        }
    else:
        source_data = {"type": "unknown"}
    
    return {
        "id": image.id,
        "url": f"{settings.backend_url}/uploads/generated/{image.filename}",
        "place": {
            "id": image.place.id,
            "name": image.place.name,
            "address": image.place.address,
        },
        **source_data,
        "prompt": image.prompt,
        "created_at": image.created_at.isoformat()
    }


@router.delete("/{image_id}")
async def delete_image(
    image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a generated image"""
    logger.info(f"User {current_user.id} deleting generated image: {image_id}")
    
    image = db.query(GeneratedImage).filter(
        GeneratedImage.id == image_id,
        GeneratedImage.user_id == current_user.id
    ).first()
    
    if not image:
        logger.warning(f"Generated image not found: {image_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found"
        )
    
    # Delete file from disk
    if os.path.exists(image.file_path):
        os.remove(image.file_path)
        logger.info(f"Generated file deleted from disk: {image.filename}")
    
    # Delete database record
    db.delete(image)
    db.commit()
    
    logger.info(f"Generated image deleted successfully: {image_id}")
    return {"message": "Image deleted successfully"}

