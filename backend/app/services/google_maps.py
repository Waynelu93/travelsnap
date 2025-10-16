import googlemaps
import re
import httpx
import asyncio
from typing import List, Dict, Optional
from urllib.parse import urlparse, parse_qs
from ..config import get_settings
from ..logging_config import get_logger
from .cache_service import get_cache

settings = get_settings()
logger = get_logger()

# Try to import playwright, but make it optional
# Playwright support removed


class GoogleMapsService:
    """Service for Google Maps API"""
    
    def __init__(self):
        self.client = googlemaps.Client(key=settings.google_maps_api_key)
        self.cache = get_cache()
        logger.debug("GoogleMapsService initialized")
    
    def extract_city_from_address(self, formatted_address: Optional[str]) -> Optional[str]:
        """
        Extract city/locality from formatted address
        Common address format: "Name, Street, City, State/Province, Country"
        """
        if not formatted_address:
            return None
        
        try:
            # Split address by commas
            parts = [p.strip() for p in formatted_address.split(',')]
            
            # Typically, city is the second-to-last or third-to-last component
            # depending on whether postal code is included
            if len(parts) >= 3:
                # Usually: [Street, City, State/Province, Country] or [Street, City, Country]
                # Try to find the city component (usually before state/country)
                for i in range(len(parts) - 1, -1, -1):
                    part = parts[i].strip()
                    # Skip postal codes, countries, and state codes
                    if not re.match(r'^\d+$', part) and len(part) > 2:
                        # Return the component before the last one (likely city)
                        if i > 0 and i < len(parts) - 1:
                            return parts[i]
                        elif i == len(parts) - 1 and i >= 2:
                            return parts[i - 1]
                
                # Fallback: use second-to-last component
                return parts[-2] if len(parts) >= 2 else parts[0]
            elif len(parts) == 2:
                return parts[0]
            else:
                return formatted_address
        except Exception as e:
            logger.error(f"Error extracting city from address: {str(e)}")
            return None
    
    def get_place_details(self, place_id: str) -> Optional[Dict]:
        """Get detailed information about a place (cached)"""
        # Check cache first
        cache_key = self.cache._make_key('place_details', place_id)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached place details for: {place_id}")
            return cached_result
        
        try:
            logger.debug(f"Fetching place details for: {place_id}")
            result = self.client.place(place_id=place_id, fields=[
                'name', 'formatted_address', 'geometry', 'photo', 'type', 'place_id'
            ])
            place_data = result.get('result')
            if place_data:
                logger.info(f"Retrieved place details: {place_data.get('name')}")
                # Cache for 24 hours (place details don't change often)
                self.cache.set(cache_key, place_data, ttl=86400)
            return place_data
        except Exception as e:
            logger.error(f"Error fetching place details: {str(e)}", exc_info=True)
            return None
    
    def search_places(self, query: str, location: Optional[tuple] = None) -> List[Dict]:
        """Search for places by query (cached)"""
        # Check cache first
        cache_key = self.cache._make_key('place_search', query, location=location)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached search results for: {query}")
            return cached_result
        
        try:
            logger.debug(f"Searching places with query: {query}")
            if location:
                result = self.client.places_nearby(
                    location=location,
                    radius=5000,
                    keyword=query
                )
            else:
                result = self.client.places(query=query)
            
            results = result.get('results', [])
            logger.info(f"Found {len(results)} places for query: {query}")
            
            # Cache search results for 1 hour
            if results:
                self.cache.set(cache_key, results, ttl=3600)
            
            return results
        except Exception as e:
            logger.error(f"Error searching places: {str(e)}", exc_info=True)
            return []
    
    def get_place_photo_url(self, photo_reference: str, max_width: int = 800) -> str:
        """Get URL for a place photo"""
        return f"https://maps.googleapis.com/maps/api/place/photo?maxwidth={max_width}&photo_reference={photo_reference}&key={settings.google_maps_api_key}"
    
    def get_place_photos(self, place_id: str, max_photos: int = 15) -> List[Dict]:
        """
        Get photos for a place (cached)
        
        Args:
            place_id: Google Place ID
            max_photos: Maximum number of photos to return (default 15, can go higher for pagination)
            
        Returns:
            List of photo dictionaries with 'photo_reference' and 'url' keys
        """
        # Check cache first
        cache_key = self.cache._make_key('place_photos', place_id)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached photos for place: {place_id}")
            # Return up to max_photos from cache
            return cached_result[:max_photos]
        
        try:
            logger.debug(f"Fetching photos for place: {place_id} (max: {max_photos})")
            
            # Google Places API returns all available photos in one request
            # The photos array contains all photos, not just the first 10
            result = self.client.place(place_id=place_id, fields=['photo'])
            place_data = result.get('result', {})
            photos = place_data.get('photos', [])
            
            logger.info(f"Google API returned {len(photos)} photos for place: {place_id}")
            
            # The API might return 10 photos max per request, but we can work with what we get
            # Note: Google Places API typically returns between 1-10 photos per place
            # Some places have more photos available through other means
            
            # Build photo list with references and URLs (don't limit here, cache all)
            photo_list = []
            for photo in photos:
                photo_reference = photo.get('photo_reference')
                if photo_reference:
                    photo_list.append({
                        'photo_reference': photo_reference,
                        'url': self.get_place_photo_url(photo_reference, max_width=800)
                    })
            
            # Cache all photos for 12 hours (photos don't change frequently)
            if photo_list:
                self.cache.set(cache_key, photo_list, ttl=43200)
            
            logger.info(f"Returning {len(photo_list[:max_photos])} photos (requested max: {max_photos})")
            return photo_list[:max_photos]
            
        except Exception as e:
            logger.error(f"Error fetching place photos: {str(e)}", exc_info=True)
            return []
    
    def resolve_shortened_url(self, url: str) -> tuple[str, Optional[str]]:
        """
        Follow redirects to resolve shortened URLs
        Supports: https://maps.app.goo.gl/..., https://goo.gl/maps/...
        Returns: (resolved_url, html_content or None)
        """
        try:
            # Check if this is a shortened URL
            if 'goo.gl' in url or 'maps.app.goo.gl' in url:
                logger.info(f"Resolving shortened URL: {url}")
                # Use GET instead of HEAD to get full redirect chain
                # Add headers to simulate browser request
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                with httpx.Client(follow_redirects=True, timeout=15.0, headers=headers) as client:
                    response = client.get(url)
                    resolved_url = str(response.url)
                    html_content = response.text
                    logger.info(f"Resolved to: {resolved_url}")
                    
                    # If the resolved URL still doesn't have useful info, try to extract from response
                    if 'place_id' not in resolved_url and 'ChIJ' not in resolved_url and '/place/' not in resolved_url:
                        # Try multiple patterns for place_id
                        place_id_patterns = [
                            r'place_id["\']?\s*[:=]\s*["\']?(ChIJ[A-Za-z0-9_-]+)',
                            r'"ChIJ[A-Za-z0-9_-]+"',
                            r'ftid=(ChIJ[A-Za-z0-9_-]+)',
                        ]
                        
                        for pattern in place_id_patterns:
                            place_id_match = re.search(pattern, html_content)
                        if place_id_match:
                                place_id = place_id_match.group(1) if '(' in pattern else place_id_match.group(0).strip('"')
                                logger.info(f"Extracted place_id from HTML: {place_id}")
                                return (f"https://www.google.com/maps/place/?q=place_id:{place_id}", html_content)
                        
                        # Try to extract coordinates from HTML
                        coord_patterns = [
                            r'@(-?\d+\.\d+),(-?\d+\.\d+)',
                            r'center["\']?\s*[:=]\s*["\']?(-?\d+\.\d+),(-?\d+\.\d+)',
                            r'\[(-?\d+\.\d+),(-?\d+\.\d+)\]'
                        ]
                        
                        for pattern in coord_patterns:
                            coord_match = re.search(pattern, html_content)
                            if coord_match:
                                lat, lng = coord_match.group(1), coord_match.group(2)
                                logger.info(f"Extracted coordinates from HTML: ({lat}, {lng})")
                                return (f"{resolved_url}@{lat},{lng}", html_content)
                    
                    return (resolved_url, html_content)
            return (url, None)
        except Exception as e:
            logger.error(f"Error resolving shortened URL: {str(e)}", exc_info=True)
            return (url, None)  # Return original URL if resolution fails
    
    
    
    def extract_place_id_from_url(self, url: str, html_content: Optional[str] = None) -> Optional[str]:
        """
        Extract place ID from various Google Maps URL formats
        Supports:
        - https://maps.google.com/maps?cid=...
        - https://www.google.com/maps/place/...
        - https://goo.gl/maps/...
        - https://maps.app.goo.gl/...
        - Direct place_id parameter
        """
        try:
            logger.debug(f"Processing URL: {url}")
            # First resolve shortened URLs
            url, resolved_html = self.resolve_shortened_url(url)
            if not html_content:
                html_content = resolved_html
            
            # Try to find place_id parameter
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            if 'place_id' in query_params:
                place_id = query_params['place_id'][0]
                logger.info(f"Found place_id in query params: {place_id}")
                return place_id
            
            # Try to extract from path
            # Format: /maps/place/{name}/@{coords}/{zoom}z/data=!{data}
            path = parsed.path
            
            # Look for place ID in data parameter
            if 'data=' in url:
                # Extract the data parameter
                data_match = re.search(r'data=([^&]+)', url)
                if data_match:
                    data = data_match.group(1)
                    # Look for place ID pattern (ChIJ...)
                    place_id_match = re.search(r'(ChIJ[A-Za-z0-9_-]+)', data)
                    if place_id_match:
                        return place_id_match.group(1)
            
                    # Look for hex CID format in data parameter
                    # Format: !1s0x{hex}:0x{hex}
                    cid_match = re.search(r'!1s(?:0x[0-9a-fA-F]+:)?(0x[0-9a-fA-F]+)', data)
                    if cid_match:
                        cid_hex = cid_match.group(1)
                        # Convert hex CID to decimal
                        cid = str(int(cid_hex, 16))
                        logger.info(f"Found hex CID in data parameter: {cid_hex} -> {cid}")
                        return f"cid:{cid}"  # Return with cid: prefix to indicate special handling
            
            # Look for CID (Customer ID) in query parameter
            if 'cid=' in url:
                cid = query_params.get('cid', [None])[0]
                if cid:
                    logger.info(f"Found CID in query params: {cid}")
                    return f"cid:{cid}"  # Return with cid: prefix to indicate special handling
            
            # Try to find place_id pattern anywhere in URL
            place_id_match = re.search(r'(ChIJ[A-Za-z0-9_-]+)', url)
            if place_id_match:
                place_id = place_id_match.group(1)
                logger.info(f"Found place_id in URL: {place_id}")
                return place_id
            
            # Log details about why extraction failed
            parsed = urlparse(url)
            if parsed.path == '/@/' or not parsed.path or parsed.path == '/':
                logger.warning(f"URL appears to be a view/state URL, not a place URL: {url}")
            elif 'list' in parsed.path.lower() or 'saved' in parsed.path.lower():
                logger.warning(f"URL appears to be a saved places or list URL: {url}")
            else:
                logger.warning(f"Could not find place_id in URL: {url}")
            return None
            
        except Exception as e:
            logger.error(f"Error extracting place ID from URL: {str(e)}", exc_info=True)
            return None
    
    def get_place_by_coordinates(self, lat: float, lng: float, place_name: Optional[str] = None) -> Optional[Dict]:
        """Get place information by coordinates using Places API (cached)"""
        # Check cache first
        cache_key = self.cache._make_key('place_by_coords', lat, lng, name=place_name)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached place for coordinates: ({lat}, {lng})")
            return cached_result
        
        try:
            logger.debug(f"Getting place by coordinates: ({lat}, {lng}), name: {place_name}")
            
            # Use Places API nearbysearch instead of geocoding
            # This is more reliable and doesn't require Geocoding API
            result = self.client.places_nearby(
                location=(lat, lng),
                radius=50,  # Search within 50 meters
                name=place_name if place_name else None
            )
            
            if result and result.get('results'):
                # Get the first result (closest match)
                place_data = result['results'][0]
                place_id = place_data.get('place_id')
                if place_id:
                    logger.info(f"Found place by coordinates: {place_data.get('name')}")
                    place_details = self.get_place_details(place_id)
                    # Cache for 24 hours
                    if place_details:
                        self.cache.set(cache_key, place_details, ttl=86400)
                    return place_details
            
            logger.warning(f"No place found at coordinates: ({lat}, {lng})")
            return None
        except Exception as e:
            logger.error(f"Error getting place by coordinates: {str(e)}", exc_info=True)
            return None
    

    def get_place_by_cid(self, cid: str, url: str = None) -> Optional[Dict]:
        """Get place information by CID using name and coordinates from URL (cached)"""
        # Check cache first
        cache_key = self.cache._make_key('place_by_cid', cid, url=url)
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning cached place for CID: {cid}")
            return cached_result
        
        try:
            logger.debug(f"Getting place by CID: {cid}")
            
            # Extract place name and coordinates from URL if provided
            place_name = None
            coords = None
            
            if url:
                # Extract name from URL path
                name_match = re.search(r'/place/([^/@]+)', url)
                if name_match:
                    # URL decode and clean up the name
                    from urllib.parse import unquote
                    place_name = unquote(name_match.group(1)).replace('+', ' ')
                    logger.debug(f"Extracted place name: {place_name}")
                
                # Extract coordinates
                coord_match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', url)
                if coord_match:
                    coords = (float(coord_match.group(1)), float(coord_match.group(2)))
                    logger.debug(f"Extracted coordinates: {coords}")
            
            # Try to find the place using name and coordinates
            if place_name and coords:
                # Use nearby search with name
                place_details = self.get_place_by_coordinates(coords[0], coords[1], place_name)
                if place_details:
                    # Cache for 24 hours
                    self.cache.set(cache_key, place_details, ttl=86400)
                    return place_details
            
            # If we have just the name, do a text search
            if place_name:
                logger.debug(f"Searching by place name: {place_name}")
                result = self.client.find_place(
                    input=place_name,
                    input_type="textquery",
                    fields=['place_id', 'name']
                )
                
                if result and result.get('candidates'):
                    place_id = result['candidates'][0].get('place_id')
                    if place_id:
                        logger.info(f"Found place by name: {place_name}")
                        place_details = self.get_place_details(place_id)
                        # Cache for 24 hours
                        if place_details:
                            self.cache.set(cache_key, place_details, ttl=86400)
                        return place_details
            
            logger.warning(f"Could not find place with CID: {cid}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting place by CID: {str(e)}", exc_info=True)
            return None
    
    async def import_places_from_urls(self, urls: List[str]) -> List[Dict]:
        """
        Import multiple places from Google Maps URLs
        Supports individual place URLs and list URLs
        Returns list of place details
        """
        logger.info(f"Importing places from {len(urls)} URL(s)")
        places = []
        
        for url in urls:
            url = url.strip()
            if not url:
                continue
                
            # Resolve shortened URL and get HTML content
            resolved_url, html_content = self.resolve_shortened_url(url)
            
            # Process as single place URL
            place_id = self.extract_place_id_from_url(resolved_url, html_content)
            
            if place_id:
                # Check if it's a CID
                if place_id.startswith('cid:'):
                    cid = place_id[4:]  # Remove 'cid:' prefix
                    place_details = self.get_place_by_cid(cid, resolved_url)
                else:
                    place_details = self.get_place_details(place_id)
                
                if place_details:
                    places.append(place_details)
                    logger.debug(f"Added place: {place_details.get('name')}")
            else:
                # Try to extract coordinates and name from URL
                coord_match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', resolved_url)
                if coord_match:
                    lat = float(coord_match.group(1))
                    lng = float(coord_match.group(2))
                    
                    # Try to extract place name
                    place_name = None
                    name_match = re.search(r'/place/([^/@]+)', resolved_url)
                    if name_match:
                        from urllib.parse import unquote
                        place_name = unquote(name_match.group(1)).replace('+', ' ')
                    
                    place_details = self.get_place_by_coordinates(lat, lng, place_name)
                    if place_details:
                        places.append(place_details)
                        logger.debug(f"Added place by coordinates: {place_details.get('name')}")
        
        logger.info(f"Successfully imported {len(places)} place(s) from URLs")
        return places
    
    def import_places_from_ids(self, place_ids: List[str]) -> List[Dict]:
        """
        Import multiple places by their place IDs
        Returns list of place details
        """
        logger.info(f"Importing places from {len(place_ids)} place ID(s)")
        places = []
        
        for place_id in place_ids:
            place_id = place_id.strip()
            if not place_id:
                continue
                
            place_details = self.get_place_details(place_id)
            if place_details:
                places.append(place_details)
                logger.debug(f"Added place: {place_details.get('name')}")
        
        logger.info(f"Successfully imported {len(places)} place(s) from IDs")
        return places

