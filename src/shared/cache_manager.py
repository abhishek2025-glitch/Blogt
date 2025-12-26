"""Cache management for optimized performance."""

import json
import time
import hashlib
from pathlib import Path
from typing import Any, Optional, Dict, List
import logging

logger = logging.getLogger(__name__)

class CacheManager:
    """Manages caching for API responses, embeddings, and frequently accessed data."""
    
    def __init__(self, cache_dir: str = "data/cache", ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl  # Time to live in seconds
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached data by key."""
        cache_file = self._get_cache_file(key)
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
            
            # Check if cache is expired
            cache_time = data.get('_cache_time', 0)
            if time.time() - cache_time > self.ttl:
                self.delete(key)
                return None
            
            # Remove metadata and return actual data
            if '_cache_time' in data:
                del data['_cache_time']
            
            return data.get('value')
            
        except Exception as e:
            logger.error(f"Failed to read cache for key {key}: {e}")
            self.delete(key)
            return None
    
    def set(self, key: str, value: Any) -> bool:
        """Store data in cache."""
        cache_file = self._get_cache_file(key)
        
        try:
            data = {
                '_cache_time': time.time(),
                'value': value
            }
            
            with open(cache_file, 'w') as f:
                json.dump(data, f)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to write cache for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete cached data."""
        cache_file = self._get_cache_file(key)
        
        try:
            if cache_file.exists():
                cache_file.unlink()
            return True
        except Exception as e:
            logger.error(f"Failed to delete cache for key {key}: {e}")
            return False
    
    def clear_expired(self) -> int:
        """Remove all expired cache entries."""
        expired_count = 0
        
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                
                cache_time = data.get('_cache_time', 0)
                if time.time() - cache_time > self.ttl:
                    cache_file.unlink()
                    expired_count += 1
            except Exception:
                # Remove corrupted cache files
                cache_file.unlink()
                expired_count += 1
        
        logger.info(f"Cleared {expired_count} expired cache entries")
        return expired_count
    
    def clear_all(self) -> int:
        """Clear all cache entries."""
        count = 0
        
        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink()
            count += 1
        
        logger.info(f"Cleared all {count} cache entries")
        return count
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cache_files = list(self.cache_dir.glob("*.json"))
        
        total_size = sum(f.stat().st_size for f in cache_files)
        
        return {
            "total_entries": len(cache_files),
            "total_size_bytes": total_size,
            "cache_dir": str(self.cache_dir),
            "ttl_seconds": self.ttl
        }
    
    def _get_cache_file(self, key: str) -> Path:
        """Generate cache file path from key."""
        # Create hash of key for filesystem-safe filename
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.json"
    
    def cache_response(self, func, *args, **kwargs):
        """Decorator to cache function responses."""
        # Create cache key from function name and arguments
        import inspect
        func_name = func.__name__
        args_str = str(args)
        kwargs_str = str(sorted(kwargs.items()))
        cache_key = f"{func_name}_{args_str}_{kwargs_str}"
        
        # Check cache first
        cached_result = self.get(cache_key)
        if cached_result is not None:
            return cached_result
        
        # Execute function and cache result
        result = func(*args, **kwargs)
        self.set(cache_key, result)
        
        return result