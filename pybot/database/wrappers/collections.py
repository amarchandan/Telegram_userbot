from functools import wraps
from pybot.database.wrappers import CachedDatabaseAdapter
from typing import Any, Optional, Dict, TypeVar, Type, Union
from pybot.core.logger import logger

T = TypeVar('T')

def handle_errors(default: Any = None):
    """Decorator for consistent error handling and default returns"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
                return default
        return wrapper
    return decorator

class CachedCollectionWrapper:
    def __init__(self, collection, parent_adapter: CachedDatabaseAdapter):
        self.collection = collection
        self.parent = parent_adapter
        
    def get(self, key: str, cast_to: Optional[Type] = None, default=None):
        """Get from collection with same caching/typing as parent"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.get(full_key, cast_to, default)
        
    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """Set in collection with same caching as parent"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.set(full_key, value, expire)
        
    def delete(self, key: str) -> bool:
        """Delete from collection (both cache and database)"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.delete(full_key)
        
    def exists(self, key: str) -> bool:
        """Check if exists in collection"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.exists(full_key)
        
    def expire(self, key: str, ttl: int) -> bool:
        """Set expiration in collection cache"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.expire(full_key, ttl)
        
    def ttl(self, key: str) -> Optional[int]:
        """Get TTL for collection key"""
        full_key = f"{self.collection.prefix}{key}" if hasattr(self.collection, 'prefix') else key
        return self.parent.ttl(full_key)