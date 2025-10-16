"""
Google Custom Search API service for finding location images
"""
import httpx
from typing import List, Dict, Optional
from ..config import get_settings
from ..logging_config import get_logger
from .cache_service import get_cache

settings = get_settings()
logger = get_logger()


class GoogleSearchService:
    """Service for Google Custom Search API to find location images"""
    
    def __init__(self):
        self.api_key = settings.google_search_api_key
        self.cx = settings.google_search_cx
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        self.cache = get_cache()
        logger.debug("GoogleSearchService initialized")
    
    def search_location_images(
        self, 
        place_name: str, 
        place_address: Optional[str] = None,
        num_results: int = 20
    ) -> List[Dict]:
        """
        Search for images of a location using Google Custom Search API (cached)
        
        Args:
            place_name: Name of the place/location
            place_address: Optional address for more specific results
            num_results: Number of images to return (max 10 per request, we'll make multiple)
            
        Returns:
            List of image dictionaries with 'url', 'thumbnail', 'title' keys
        """
        if not self.api_key or not self.cx:
            logger.warning("Google Custom Search API key or CX not configured")
            return []
        
        # Check cache first
        cache_key = self.cache._make_key('search_images', place_name, address=place_address)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached search images for: {place_name}")
            # Return up to num_results from cache
            return cached_result[:num_results]
        
        try:
            # Build search query optimized for check-in photo backgrounds
            # Keep it simple - what tourists actually search for
            query = f'"{place_name}" tourist photo'
            
            logger.info(f"Searching images for: {query}")
            
            all_images = []
            # Google Custom Search allows max 10 results per request
            # We'll make multiple requests if needed
            requests_needed = (num_results + 9) // 10  # Ceiling division
            
            for i in range(requests_needed):
                start_index = i * 10 + 1  # Google uses 1-based indexing
                
                params = {
                    'key': self.api_key,
                    'cx': self.cx,
                    'q': query,
                    'searchType': 'image',
                    'num': min(10, num_results - len(all_images)),
                    'start': start_index,
                    'imgSize': 'large',     # Large images (at least 1024x768) - xlarge sometimes limits results
                    'imgType': 'photo',     # Only actual photos, not clipart/drawings
                    'safe': 'active',       # Filter explicit content
                    'fileType': 'jpg,png',  # High quality formats
                    'imgColorType': 'color', # Color photos only (no black & white)
                }
                
                with httpx.Client(timeout=15.0) as client:
                    response = client.get(self.base_url, params=params)
                    response.raise_for_status()
                    data = response.json()
                    
                    items = data.get('items', [])
                    if not items:
                        break  # No more results
                    
                    for item in items:
                        all_images.append({
                            'photo_reference': f'search_{item.get("link", "").split("/")[-1][:20]}',
                            'url': item.get('link'),
                            'thumbnail': item.get('image', {}).get('thumbnailLink'),
                            'title': item.get('title', ''),
                            'is_search_result': True,
                            'context': item.get('image', {}).get('contextLink', '')
                        })
                    
                    if len(all_images) >= num_results:
                        break
            
            logger.info(f"Found {len(all_images)} images from Google Search")
            
            # Cache all images for 6 hours (search results are relatively stable)
            if all_images:
                self.cache.set(cache_key, all_images, ttl=21600)
            
            return all_images[:num_results]
            
        except Exception as e:
            logger.error(f"Error searching images: {str(e)}", exc_info=True)
            return []
    
    def is_configured(self) -> bool:
        """Check if Google Custom Search is properly configured"""
        return bool(self.api_key and self.cx)

