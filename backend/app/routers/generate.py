from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Optional, List
from pydantic import BaseModel, validator
import os
import uuid
import httpx
import tempfile
import json

from ..database import get_db
from ..models import User, Upload, SavedPlace, GeneratedImage, PhotoSet, PhotoSetImage
from ..utils.auth import get_current_user
from ..services.gemini_image import GeminiImageService
from ..services.google_maps import GoogleMapsService
from ..config import get_settings
from ..logging_config import get_logger

router = APIRouter(prefix="/api/generate", tags=["Generate"])
settings = get_settings()
logger = get_logger()


class KeywordsModel(BaseModel):
    """Keywords for image generation"""
    weather: Optional[str] = None
    mood: Optional[str] = None
    outfit: Optional[str] = None


class GenerateRequest(BaseModel):
    upload_id: Optional[int] = None
    photo_set_id: Optional[int] = None
    place_id: int
    place_photo_references: Optional[List[str]] = None  # Changed to list for multiple photos
    place_photo_urls: Optional[List[str]] = None  # For Google Search images (direct URLs)
    keywords: Optional[KeywordsModel] = None  # New field for weather/mood/outfit keywords
    use_two_step: bool = True  # New field: True for 2-step (face swap), False for 1-step (direct)
    
    @validator('photo_set_id')
    def validate_exactly_one_source(cls, v, values):
        """Ensure exactly one of upload_id or photo_set_id is provided"""
        upload_id = values.get('upload_id')
        if (upload_id is None and v is None) or (upload_id is not None and v is not None):
            raise ValueError('Exactly one of upload_id or photo_set_id must be provided')
        return v


@router.post("")
async def generate_image(
    request: GenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Generate AI travel photo(s) - one for each selected place photo background"""
    num_place_photos = len(request.place_photo_references) if request.place_photo_references else 0
    logger.info(f"User {current_user.id} generating image: upload={request.upload_id}, photo_set={request.photo_set_id}, place={request.place_id}, place_photos={num_place_photos}")
    
    # Handle single upload or photo set
    photo_paths = []
    source_photo_id = None
    photo_set_id = None
    
    if request.upload_id is not None:
        # Single photo mode
        upload = db.query(Upload).filter(
            Upload.id == request.upload_id,
            Upload.user_id == current_user.id
        ).first()
        
        if not upload:
            logger.warning(f"Upload not found: {request.upload_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Upload not found"
            )
        
        photo_paths = [upload.file_path]
        source_photo_id = upload.id
        
    else:
        # Photo set mode
        photo_set = db.query(PhotoSet).filter(
            PhotoSet.id == request.photo_set_id,
            PhotoSet.user_id == current_user.id
        ).first()
        
        if not photo_set:
            logger.warning(f"Photo set not found: {request.photo_set_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Photo set not found"
            )
        
        # Get all photos from the set in order
        photo_set_images = db.query(PhotoSetImage).filter(
            PhotoSetImage.photo_set_id == photo_set.id
        ).order_by(PhotoSetImage.order).all()
        
        for psi in photo_set_images:
            upload = db.query(Upload).filter(Upload.id == psi.upload_id).first()
            if upload:
                photo_paths.append(upload.file_path)
        
        if not photo_paths:
            logger.error(f"Photo set {photo_set.id} has no valid images")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Photo set has no valid images"
            )
        
        photo_set_id = photo_set.id
    
    # Get place
    place = db.query(SavedPlace).filter(
        SavedPlace.id == request.place_id,
        SavedPlace.user_id == current_user.id
    ).first()
    
    if not place:
        logger.warning(f"Place not found: {request.place_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found"
        )
    
    # Determine which place photos to use
    place_photo_refs = request.place_photo_references if request.place_photo_references else [None]
    place_photo_urls_list = request.place_photo_urls if request.place_photo_urls else []
    
    # Create a mapping of photo_reference to URL for easy lookup (for Google Search images)
    photo_ref_to_url = {}
    if place_photo_urls_list and len(place_photo_urls_list) == len(place_photo_refs):
        photo_ref_to_url = {ref: url for ref, url in zip(place_photo_refs, place_photo_urls_list) if url}
        logger.debug(f"Created photo reference to URL mapping with {len(photo_ref_to_url)} entries")
    
    logger.info(f"Generating {len(place_photo_refs)} image(s) for place: {place.name} with {len(photo_paths)} user photo(s)")
    
    gemini_service = GeminiImageService()
    maps_service = GoogleMapsService()
    generated_dir = os.path.join(settings.upload_dir, "generated")
    os.makedirs(generated_dir, exist_ok=True)
    
    place_description = f"{place.name}"
    if place.address:
        place_description += f", {place.address}"
    
    user_photo_input = photo_paths[0] if len(photo_paths) == 1 else photo_paths
    is_multiple = len(photo_paths) > 1
    
    generated_results = []
    
    # Generate one image for each place photo background
    for idx, place_photo_ref in enumerate(place_photo_refs):
        place_photo_path = None
        temp_place_photo = None
        
        try:
            # Download place photo if provided
            if place_photo_ref:
                try:
                    # Check if this is a custom uploaded photo, Google Search result, or Google Maps photo
                    if place_photo_ref.startswith('custom_'):
                        # Custom uploaded photo - get it from database
                        custom_photo_id = int(place_photo_ref.replace('custom_', ''))
                        from ..models import PlacePhoto
                        custom_photo = db.query(PlacePhoto).filter(PlacePhoto.id == custom_photo_id).first()
                        
                        if custom_photo and os.path.exists(custom_photo.file_path):
                            place_photo_path = custom_photo.file_path
                            logger.info(f"[{idx+1}/{len(place_photo_refs)}] Using custom uploaded photo: {custom_photo.filename}")
                        else:
                            logger.warning(f"Custom photo not found: {custom_photo_id}")
                            place_photo_path = None
                    elif place_photo_ref.startswith('search_') or place_photo_ref.startswith('http'):
                        # Google Search result - download directly from URL
                        logger.info(f"[{idx+1}/{len(place_photo_refs)}] Downloading Google Search image...")
                        
                        # The photo_reference might be the URL itself or we need to look it up in our mapping
                        if place_photo_ref.startswith('http'):
                            photo_url = place_photo_ref
                        else:
                            # Look up the URL from our mapping
                            photo_url = photo_ref_to_url.get(place_photo_ref)
                            if photo_url:
                                logger.debug(f"Found URL for {place_photo_ref[:30]}: {photo_url[:50]}...")
                        
                        if photo_url:
                            with httpx.Client(timeout=30.0, follow_redirects=True) as client:
                                response = client.get(photo_url)
                                response.raise_for_status()
                                
                                temp_place_photo = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
                                temp_place_photo.write(response.content)
                                temp_place_photo.close()
                                place_photo_path = temp_place_photo.name
                                logger.info(f"Search image downloaded successfully: {len(response.content)} bytes")
                        else:
                            logger.warning(f"Cannot download search image: {place_photo_ref} - no URL mapping found")
                            place_photo_path = None
                    else:
                        # Google Maps photo - download it
                        logger.info(f"[{idx+1}/{len(place_photo_refs)}] Downloading Google Maps photo with reference: {place_photo_ref[:20]}...")
                        photo_url = maps_service.get_place_photo_url(place_photo_ref, max_width=800)
                        
                        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
                            response = client.get(photo_url)
                            response.raise_for_status()
                            
                            temp_place_photo = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
                            temp_place_photo.write(response.content)
                            temp_place_photo.close()
                            place_photo_path = temp_place_photo.name
                            logger.info(f"Place photo downloaded successfully: {len(response.content)} bytes")
                except Exception as e:
                    logger.error(f"Failed to load place photo: {str(e)}", exc_info=True)
                    if temp_place_photo:
                        try:
                            os.unlink(temp_place_photo.name)
                        except:
                            pass
                    place_photo_path = None
            
            # Generate image
            generation_mode = "two-step" if request.use_two_step else "one-step"
            logger.info(f"[{idx+1}/{len(place_photo_refs)}] Generating image with Gemini ({generation_mode} mode)...")
            generated_image = await gemini_service.generate_travel_photo(
                user_photo_path=user_photo_input,
                place_name=place.name,
                place_description=place_description,
                place_photo_path=place_photo_path,
                keywords=request.keywords.dict() if request.keywords else None,
                use_two_step=request.use_two_step
            )
            
            if not generated_image:
                logger.error(f"[{idx+1}/{len(place_photo_refs)}] Failed to generate image")
                continue
            
            # Save generated image
            filename = f"{uuid.uuid4()}.jpg"
            file_path = os.path.join(generated_dir, filename)
            
            success = await gemini_service.save_generated_image(generated_image, file_path)
            if not success:
                logger.error(f"[{idx+1}/{len(place_photo_refs)}] Failed to save generated image")
                continue
            
            # Create database record
            keywords_dict = request.keywords.dict() if request.keywords else None
            prompt = gemini_service.get_combined_prompt_description(
                place_name=place.name,
                place_description=place_description,
                is_multiple=is_multiple,
                keywords=keywords_dict
            )
            
            generated_record = GeneratedImage(
                user_id=current_user.id,
                source_photo_id=source_photo_id,
                photo_set_id=photo_set_id,
                place_id=place.id,
                filename=filename,
                file_path=file_path,
                prompt=prompt,
                keywords=json.dumps(keywords_dict) if keywords_dict else None
            )
            
            db.add(generated_record)
            db.commit()
            db.refresh(generated_record)
            
            logger.info(f"[{idx+1}/{len(place_photo_refs)}] Image generated successfully (ID: {generated_record.id})")
            generated_results.append({
                "id": generated_record.id,
                "url": f"{settings.backend_url}/uploads/generated/{filename}",
                "place_name": place.name,
                "created_at": generated_record.created_at.isoformat()
            })
            
        finally:
            # Clean up temporary place photo (only for Google photos, not custom uploads)
            if place_photo_path and temp_place_photo and os.path.exists(place_photo_path):
                try:
                    os.unlink(place_photo_path)
                    logger.debug(f"Cleaned up temporary place photo: {place_photo_path}")
                except Exception as e:
                    logger.warning(f"Failed to clean up temporary file: {str(e)}")
    
    if not generated_results:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate any images"
        )
    
    logger.info(f"Successfully generated {len(generated_results)} image(s)")
    
    # Return first result for single image, or summary for multiple
    if len(generated_results) == 1:
        return generated_results[0]
    else:
        return {
            "count": len(generated_results),
            "images": generated_results,
            "place_name": place.name
        }

