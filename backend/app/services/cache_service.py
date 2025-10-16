"""
Cache service for API responses with TTL support
"""
import time
import hashlib
import json
from typing import Any, Optional, Dict, Callable
from functools import wraps
from ..logging_config import get_logger

logger = get_logger()


class CacheEntry:
    """Single cache entry with TTL"""
    def __init__(self, value: Any, ttl: int):
        self.value = value
        self.expires_at = time.time() + ttl
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired"""
        return time.time() > self.expires_at
    
    def get_remaining_ttl(self) -> float:
        """Get remaining TTL in seconds"""
        return max(0, self.expires_at - time.time())


class CacheService:
    """In-memory cache service with TTL support"""
    
    def __init__(self):
        self._cache: Dict[str, CacheEntry] = {}
        self._stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'expirations': 0
        }
        logger.info("CacheService initialized")
    
    def _make_key(self, prefix: str, *args, **kwargs) -> str:
        """
        Create a cache key from prefix and arguments
        
        Args:
            prefix: Cache key prefix (e.g., 'place_search', 'place_details')
            *args: Positional arguments to include in key
            **kwargs: Keyword arguments to include in key
            
        Returns:
            SHA256 hash of the serialized arguments
        """
        key_parts = [prefix]
        if args:
            key_parts.extend(str(arg) for arg in args)
        if kwargs:
            # Sort kwargs to ensure consistent key generation
            sorted_kwargs = sorted(kwargs.items())
            key_parts.extend(f"{k}={v}" for k, v in sorted_kwargs)
        
        key_string = "|".join(key_parts)
        key_hash = hashlib.sha256(key_string.encode()).hexdigest()
        return f"{prefix}:{key_hash}"
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        entry = self._cache.get(key)
        
        if entry is None:
            self._stats['misses'] += 1
            return None
        
        if entry.is_expired():
            self._stats['expirations'] += 1
            self._stats['misses'] += 1
            del self._cache[key]
            logger.debug(f"Cache expired: {key}")
            return None
        
        self._stats['hits'] += 1
        logger.debug(f"Cache hit: {key} (TTL remaining: {entry.get_remaining_ttl():.0f}s)")
        return entry.value
    
    def set(self, key: str, value: Any, ttl: int = 3600):
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default: 1 hour)
        """
        self._cache[key] = CacheEntry(value, ttl)
        self._stats['sets'] += 1
        logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
    
    def delete(self, key: str) -> bool:
        """
        Delete value from cache
        
        Args:
            key: Cache key
            
        Returns:
            True if key was deleted, False if not found
        """
        if key in self._cache:
            del self._cache[key]
            self._stats['deletes'] += 1
            logger.debug(f"Cache deleted: {key}")
            return True
        return False
    
    def clear(self, prefix: Optional[str] = None):
        """
        Clear cache entries
        
        Args:
            prefix: If provided, only clear entries with this prefix
        """
        if prefix:
            keys_to_delete = [k for k in self._cache.keys() if k.startswith(prefix)]
            for key in keys_to_delete:
                del self._cache[key]
            logger.info(f"Cleared {len(keys_to_delete)} cache entries with prefix: {prefix}")
        else:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cleared all {count} cache entries")
    
    def cleanup_expired(self):
        """Remove all expired entries from cache"""
        expired_keys = [k for k, v in self._cache.items() if v.is_expired()]
        for key in expired_keys:
            del self._cache[key]
        if expired_keys:
            logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
        return len(expired_keys)
    
    def get_stats(self) -> Dict:
        """Get cache statistics"""
        total_requests = self._stats['hits'] + self._stats['misses']
        hit_rate = (self._stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'entries': len(self._cache),
            'hits': self._stats['hits'],
            'misses': self._stats['misses'],
            'sets': self._stats['sets'],
            'deletes': self._stats['deletes'],
            'expirations': self._stats['expirations'],
            'hit_rate': round(hit_rate, 2),
            'total_requests': total_requests
        }
    
    def get_entry_info(self, key: str) -> Optional[Dict]:
        """Get information about a cache entry"""
        entry = self._cache.get(key)
        if entry is None:
            return None
        
        return {
            'key': key,
            'expired': entry.is_expired(),
            'remaining_ttl': entry.get_remaining_ttl(),
            'value_type': type(entry.value).__name__
        }


# Global cache instance
_cache_instance: Optional[CacheService] = None


def get_cache() -> CacheService:
    """Get global cache instance (singleton)"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheService()
    return _cache_instance


def cached(prefix: str, ttl: int = 3600):
    """
    Decorator to cache function results
    
    Args:
        prefix: Cache key prefix
        ttl: Time to live in seconds (default: 1 hour)
        
    Example:
        @cached('place_search', ttl=1800)
        def search_places(query: str):
            # ... expensive API call
            return results
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_cache()
            
            # Generate cache key
            cache_key = cache._make_key(prefix, *args, **kwargs)
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.info(f"Returning cached result for {func.__name__}")
                return cached_value
            
            # Call function and cache result
            logger.info(f"Cache miss for {func.__name__}, calling function")
            result = func(*args, **kwargs)
            
            # Only cache non-None results
            if result is not None:
                cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


