from fastapi import APIRouter, Depends, HTTPException, status, Query, Body, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from pydantic import BaseModel
import os
import uuid
import shutil

from ..database import get_db
from ..models import User, SavedPlace, PlacePhoto
from ..utils.auth import get_current_user
from ..services.google_maps import GoogleMapsService
from ..services.google_search import GoogleSearchService
from ..services.cache_service import get_cache
from ..config import get_settings
from ..logging_config import get_logger

router = APIRouter(prefix="/api/places", tags=["Places"])
settings = get_settings()
logger = get_logger()
cache = get_cache()


class ImportUrlsRequest(BaseModel):
    """Request model for importing places from URLs"""
    urls: List[str]


class ImportIdsRequest(BaseModel):
    """Request model for importing places from IDs"""
    place_ids: List[str]


@router.get("/saved-lists")
async def get_saved_lists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """
    Get user's saved places
    Note: Since Google Maps doesn't provide direct API to fetch saved lists,
    we return places the user has saved in our database
    """
    saved_places = db.query(SavedPlace).filter(SavedPlace.user_id == current_user.id).all()
    
    return [
        {
            "id": place.id,
            "place_id": place.place_id,
            "name": place.name,
            "address": place.address,
            "city": place.city,
            "latitude": place.latitude,
            "longitude": place.longitude,
            "photo_reference": place.photo_reference,
        }
        for place in saved_places
    ]


@router.get("/{place_id}/photos")
async def get_place_photos(
    place_id: int,
    offset: int = 0,
    limit: int = 15,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Get photos for a saved place - combines Google Maps photos + custom uploaded photos
    
    Args:
        place_id: ID of the saved place
        offset: Number of photos to skip (for pagination)
        limit: Maximum number of photos to return (default 15, max 20)
    
    Returns:
        Dictionary with photos array, has_more flag, and total count
    """
    logger.info(f"User {current_user.id} fetching photos for place {place_id} (offset={offset}, limit={limit})")
    
    # Verify the place belongs to the user
    place = db.query(SavedPlace).filter(
        SavedPlace.id == place_id,
        SavedPlace.user_id == current_user.id
    ).first()
    
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found"
        )
    
    # Limit the max photos per request
    limit = min(limit, 20)
    
    # 1. Fetch custom uploaded photos for this place
    custom_photos_db = db.query(PlacePhoto).filter(
        PlacePhoto.place_id == place_id,
        PlacePhoto.user_id == current_user.id
    ).order_by(PlacePhoto.created_at.desc()).all()
    
    # Convert custom photos to same format as Google photos
    custom_photos = []
    for photo in custom_photos_db:
        custom_photos.append({
            'photo_reference': f'custom_{photo.id}',  # Prefix to identify custom photos
            'url': f"{settings.backend_url}/uploads/place_photos/{photo.filename}",
            'is_custom': True,
            'id': photo.id
        })
    
    # 2. Fetch photos from Google Maps API
    maps_service = GoogleMapsService()
    google_maps_photos = maps_service.get_place_photos(place.place_id, max_photos=50)  # Get all available
    
    # 3. Fetch photos from Google Image Search
    search_service = GoogleSearchService()
    google_search_photos = []
    if search_service.is_configured():
        google_search_photos = search_service.search_location_images(
            place_name=place.name,
            place_address=place.address,
            num_results=20  # Get 20 images from search
        )
        logger.info(f"Retrieved {len(google_search_photos)} photos from Google Search")
    else:
        logger.info("Google Custom Search not configured, skipping image search")
    
    # 4. Combine: Custom photos first, then Google Maps, then Google Search
    all_photos = custom_photos + google_maps_photos + google_search_photos
    
    logger.info(f"Combined photos: {len(custom_photos)} custom + {len(google_maps_photos)} Maps + {len(google_search_photos)} Search = {len(all_photos)} total")
    
    # 4. Apply pagination
    photos = all_photos[offset:offset + limit]
    has_more = len(all_photos) > offset + limit
    
    logger.info(f"Returning {len(photos)} photos for place: {place.name} (has_more={has_more})")
    
    return {
        "photos": photos,
        "has_more": has_more,
        "total": len(all_photos),
        "offset": offset,
        "limit": limit,
        "custom_count": len(custom_photos),
        "google_maps_count": len(google_maps_photos),
        "google_search_count": len(google_search_photos)
    }


@router.get("/search")
async def search_places(
    query: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user)
) -> List[Dict]:
    """Search for places using Google Maps API"""
    logger.info(f"User {current_user.id} searching places: {query}")
    maps_service = GoogleMapsService()
    places = maps_service.search_places(query)
    logger.info(f"Found {len(places)} places for query: {query}")
    
    return [
        {
            "place_id": place.get("place_id"),
            "name": place.get("name"),
            "address": place.get("formatted_address", place.get("vicinity")),
            "latitude": place.get("geometry", {}).get("location", {}).get("lat"),
            "longitude": place.get("geometry", {}).get("location", {}).get("lng"),
            "photo_reference": place.get("photos", [{}])[0].get("photo_reference") if place.get("photos") else None,
        }
        for place in places
    ]


@router.post("/save")
async def save_place(
    place_data: Dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Save a place to user's list"""
    logger.info(f"User {current_user.id} saving place: {place_data.get('name')}")
    
    # Check if already saved
    existing = db.query(SavedPlace).filter(
        SavedPlace.user_id == current_user.id,
        SavedPlace.place_id == place_data["place_id"]
    ).first()
    
    if existing:
        logger.info(f"Place already saved: {place_data.get('name')}")
        return {"message": "Place already saved", "id": existing.id}
    
    # Extract city from address
    maps_service = GoogleMapsService()
    city = maps_service.extract_city_from_address(place_data.get("address"))
    
    # Create new saved place
    saved_place = SavedPlace(
        user_id=current_user.id,
        place_id=place_data["place_id"],
        name=place_data["name"],
        address=place_data.get("address"),
        city=city,
        latitude=place_data.get("latitude"),
        longitude=place_data.get("longitude"),
        photo_reference=place_data.get("photo_reference"),
    )
    
    db.add(saved_place)
    db.commit()
    db.refresh(saved_place)
    
    logger.info(f"Place saved successfully: {place_data.get('name')} (ID: {saved_place.id}, City: {city})")
    return {
        "message": "Place saved successfully",
        "id": saved_place.id
    }


@router.delete("/{place_id}")
async def delete_place(
    place_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a saved place"""
    place = db.query(SavedPlace).filter(
        SavedPlace.id == place_id,
        SavedPlace.user_id == current_user.id
    ).first()
    
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found"
        )
    
    db.delete(place)
    db.commit()
    
    return {"message": "Place deleted successfully"}


@router.delete("/all")
async def delete_all_places(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete all saved places for the current user"""
    logger.info(f"User {current_user.id} requesting to delete all places")
    
    # Get count of places to be deleted
    places_count = db.query(SavedPlace).filter(SavedPlace.user_id == current_user.id).count()
    
    if places_count == 0:
        logger.info(f"User {current_user.id} has no places to delete")
        return {"message": "No places to delete", "deleted_count": 0}
    
    # Delete all places for the user
    db.query(SavedPlace).filter(SavedPlace.user_id == current_user.id).delete()
    db.commit()
    
    logger.info(f"User {current_user.id} deleted {places_count} places")
    return {"message": f"Successfully deleted {places_count} place(s)", "deleted_count": places_count}


@router.post("/import/urls")
async def import_from_urls(
    request: ImportUrlsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Import places from Google Maps URLs
    Supports multiple URL formats:
    - https://www.google.com/maps/place/...
    - https://maps.google.com/maps?cid=...
    - https://goo.gl/maps/...
    """
    logger.info(f"User {current_user.id} importing {len(request.urls)} URL(s)")
    maps_service = GoogleMapsService()
    
    # Get place details from URLs
    places_data = await maps_service.import_places_from_urls(request.urls)
    logger.info(f"Extracted {len(places_data)} place(s) from URLs")
    
    if not places_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not extract valid places from provided URLs"
        )
    
    # Save places to database
    saved_count = 0
    skipped_count = 0
    saved_places = []
    
    for place_data in places_data:
        place_id = place_data.get('place_id')
        
        # Check if already saved
        existing = db.query(SavedPlace).filter(
            SavedPlace.user_id == current_user.id,
            SavedPlace.place_id == place_id
        ).first()
        
        if existing:
            skipped_count += 1
            continue
        
        # Create new saved place
        saved_place = SavedPlace(
            user_id=current_user.id,
            place_id=place_id,
            name=place_data.get('name'),
            address=place_data.get('formatted_address'),
            latitude=str(place_data.get('geometry', {}).get('location', {}).get('lat', '')),
            longitude=str(place_data.get('geometry', {}).get('location', {}).get('lng', '')),
            photo_reference=place_data.get('photos', [{}])[0].get('photo_reference') if place_data.get('photos') else None,
            types=','.join(place_data.get('types', [])) if place_data.get('types') else None,
        )
        
        db.add(saved_place)
        saved_count += 1
        saved_places.append({
            "place_id": place_id,
            "name": place_data.get('name'),
            "address": place_data.get('formatted_address')
        })
    
    db.commit()
    
    logger.info(f"Import complete: {saved_count} saved, {skipped_count} skipped")
    return {
        "message": f"Successfully imported {saved_count} place(s), skipped {skipped_count} duplicate(s)",
        "saved_count": saved_count,
        "skipped_count": skipped_count,
        "saved_places": saved_places
    }


@router.post("/import/ids")
async def import_from_ids(
    request: ImportIdsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Import places from Google Place IDs
    Example: ChIJN1t_tDeuEmsRUsoyG83frY4
    """
    maps_service = GoogleMapsService()
    
    # Get place details from IDs
    places_data = maps_service.import_places_from_ids(request.place_ids)
    
    if not places_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not fetch valid places from provided IDs"
        )
    
    # Save places to database
    saved_count = 0
    skipped_count = 0
    saved_places = []
    
    for place_data in places_data:
        place_id = place_data.get('place_id')
        
        # Check if already saved
        existing = db.query(SavedPlace).filter(
            SavedPlace.user_id == current_user.id,
            SavedPlace.place_id == place_id
        ).first()
        
        if existing:
            skipped_count += 1
            continue
        
        # Extract city from address
        address = place_data.get('formatted_address')
        city = maps_service.extract_city_from_address(address)
        
        # Create new saved place
        saved_place = SavedPlace(
            user_id=current_user.id,
            place_id=place_id,
            name=place_data.get('name'),
            address=address,
            city=city,
            latitude=str(place_data.get('geometry', {}).get('location', {}).get('lat', '')),
            longitude=str(place_data.get('geometry', {}).get('location', {}).get('lng', '')),
            photo_reference=place_data.get('photos', [{}])[0].get('photo_reference') if place_data.get('photos') else None,
            types=','.join(place_data.get('types', [])) if place_data.get('types') else None,
        )
        
        db.add(saved_place)
        saved_count += 1
        saved_places.append({
            "place_id": place_id,
            "name": place_data.get('name'),
            "address": place_data.get('formatted_address')
        })
    
    db.commit()
    
    return {
        "message": f"Successfully imported {saved_count} place(s), skipped {skipped_count} duplicate(s)",
        "saved_count": saved_count,
        "skipped_count": skipped_count,
        "saved_places": saved_places
    }


@router.post("/{place_id}/photos/upload")
async def upload_place_photo(
    place_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """Upload a custom photo for a place"""
    logger.info(f"User {current_user.id} uploading photo for place {place_id}")
    
    # Verify the place belongs to the user
    place = db.query(SavedPlace).filter(
        SavedPlace.id == place_id,
        SavedPlace.user_id == current_user.id
    ).first()
    
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found"
        )
    
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only image files are allowed"
        )
    
    # Create place photos directory
    place_photos_dir = os.path.join(settings.upload_dir, "place_photos")
    os.makedirs(place_photos_dir, exist_ok=True)
    
    # Generate unique filename
    file_extension = os.path.splitext(file.filename)[1] or ".jpg"
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(place_photos_dir, unique_filename)
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = os.path.getsize(file_path)
        
        # Create database record
        place_photo = PlacePhoto(
            place_id=place.id,
            user_id=current_user.id,
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type
        )
        
        db.add(place_photo)
        db.commit()
        db.refresh(place_photo)
        
        logger.info(f"Place photo uploaded successfully: {unique_filename}")
        
        return {
            "id": place_photo.id,
            "filename": unique_filename,
            "original_filename": file.filename,
            "url": f"{settings.backend_url}/uploads/place_photos/{unique_filename}",
            "file_size": file_size
        }
    except Exception as e:
        logger.error(f"Error uploading place photo: {str(e)}", exc_info=True)
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload photo"
        )


@router.get("/{place_id}/photos/custom")
async def get_custom_place_photos(
    place_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """Get custom uploaded photos for a place"""
    logger.info(f"User {current_user.id} fetching custom photos for place {place_id}")
    
    # Verify the place belongs to the user
    place = db.query(SavedPlace).filter(
        SavedPlace.id == place_id,
        SavedPlace.user_id == current_user.id
    ).first()
    
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found"
        )
    
    # Get custom photos
    place_photos = db.query(PlacePhoto).filter(
        PlacePhoto.place_id == place_id,
        PlacePhoto.user_id == current_user.id
    ).order_by(PlacePhoto.created_at.desc()).all()
    
    logger.info(f"Retrieved {len(place_photos)} custom photos for place: {place.name}")
    
    return [
        {
            "id": photo.id,
            "filename": photo.filename,
            "original_filename": photo.original_filename,
            "url": f"{settings.backend_url}/uploads/place_photos/{photo.filename}",
            "file_size": photo.file_size,
            "created_at": photo.created_at.isoformat()
        }
        for photo in place_photos
    ]


@router.delete("/{place_id}/photos/{photo_id}")
async def delete_place_photo(
    place_id: int,
    photo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a custom place photo"""
    logger.info(f"User {current_user.id} deleting place photo {photo_id}")
    
    # Verify the photo belongs to the user and place
    photo = db.query(PlacePhoto).filter(
        PlacePhoto.id == photo_id,
        PlacePhoto.place_id == place_id,
        PlacePhoto.user_id == current_user.id
    ).first()
    
    if not photo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found"
        )
    
    # Delete file from disk
    if os.path.exists(photo.file_path):
        os.remove(photo.file_path)
        logger.info(f"Place photo file deleted from disk: {photo.filename}")
    
    # Delete database record
    db.delete(photo)
    db.commit()
    
    logger.info(f"Place photo deleted successfully: {photo_id}")
    return {"message": "Photo deleted successfully"}


# ========== Cache Management Endpoints ==========

@router.get("/cache/stats")
async def get_cache_stats(
    current_user: User = Depends(get_current_user)
) -> Dict:
    """
    Get cache statistics
    
    Returns:
        Dictionary with cache stats including hit rate, entries count, etc.
    """
    logger.info(f"User {current_user.id} requesting cache stats")
    stats = cache.get_stats()
    logger.debug(f"Cache stats: {stats}")
    return stats


@router.post("/cache/clear")
async def clear_cache(
    prefix: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_user)
) -> Dict:
    """
    Clear cache entries
    
    Args:
        prefix: Optional cache key prefix to clear specific types:
            - 'place_search': Clear place search results
            - 'place_details': Clear place details
            - 'place_photos': Clear Google Maps photos
            - 'search_images': Clear Google Search images
            - 'place_by_coords': Clear coordinate lookups
            - 'place_by_cid': Clear CID lookups
            - None: Clear all cache entries
    
    Returns:
        Success message
    """
    logger.info(f"User {current_user.id} requesting cache clear (prefix: {prefix or 'all'})")
    
    # Clean up expired entries first
    expired_count = cache.cleanup_expired()
    
    # Clear cache with optional prefix
    cache.clear(prefix=prefix)
    
    message = f"Cache cleared successfully"
    if prefix:
        message += f" (prefix: {prefix})"
    if expired_count > 0:
        message += f". Also cleaned up {expired_count} expired entries"
    
    logger.info(message)
    return {"message": message, "expired_cleaned": expired_count}


@router.post("/cache/cleanup")
async def cleanup_expired_cache(
    current_user: User = Depends(get_current_user)
) -> Dict:
    """
    Remove expired cache entries without clearing active ones
    
    Returns:
        Number of expired entries removed
    """
    logger.info(f"User {current_user.id} requesting cache cleanup")
    
    expired_count = cache.cleanup_expired()
    
    logger.info(f"Cleaned up {expired_count} expired cache entries")
    return {
        "message": f"Cleaned up {expired_count} expired cache entries",
        "expired_count": expired_count
    }

