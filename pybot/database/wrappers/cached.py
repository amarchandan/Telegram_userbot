from datetime import datetime, timedelta
from typing import Any, Optional, Dict, TypeVar, Type, Union
from functools import wraps
from pybot.database.base import DatabaseAdapter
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

class CachedDatabaseAdapter(DatabaseAdapter):
    def __init__(self, real_adapter: DatabaseAdapter, cache_settings: Dict):
        self.real_adapter = real_adapter
        self.cache_enabled = cache_settings.get('enabled', True)
        self.cache: Dict[str, Dict] = {}
        self.max_cache_size = cache_settings.get('max_size', 10000)
        self.default_cache_ttl = cache_settings.get('ttl', 43200)  # Default 12 hours
        
        if self.max_cache_size <= 0:
            raise ValueError("max_cache_size must be a positive integer")
        
        self._clean_cache()
        
        if not self.cache_enabled:
            if self.max_cache_size or self.default_cache_ttl:
                logger.warning("Cache is disabled - max_size and ttl settings will be ignored")
            logger.warning("Cache disabled - all operations will bypass cache and hit database directly")
        elif self.max_cache_size <= 0 or self.default_cache_ttl <= 0:
            logger.warning("Cache enabled but with invalid size/TTL - using default values")
        
        if not self.cache_enabled:
            logger.warning("Cache is disabled, all operations will hit the database directly.")
        else:
            logger.info(f"""
    Initialized CachedDatabaseAdapter with:
    - Real Adapter: {self.real_adapter.__class__.__name__}
    - Cache Status: {'ENABLED' if self.cache_enabled else 'DISABLED'}
    - Max Cache Size: {self.max_cache_size:,} items
    - Default TTL: {self.default_cache_ttl} seconds ({self.default_cache_ttl/3600:.1f} hours)
    """)

    def _clean_cache(self) -> None:
        """Remove expired items and enforce size limit"""
        now = datetime.now()
        expired_keys = [k for k, v in self.cache.items() 
                       if v['expire'] and v['expire'] <= now]
        for k in expired_keys:
            self.cache.pop(k, None)
        if len(self.cache) > self.max_cache_size:
            for k in list(self.cache.keys())[:len(self.cache)-self.max_cache_size]:
                self.cache.pop(k, None)

    @handle_errors(default=False)
    def connect(self, connection_params: Dict) -> bool:
        """Establish connection to database"""
        return self.real_adapter.connect(connection_params)

    def _cast_value(self, value: Any, cast_to: Optional[Type], default: Any) -> Any:
        """Helper method for safe type casting"""
        if value is None:
            return default
            
        if cast_to is None:
            return value
            
        try:
            if cast_to is bool:
                if isinstance(value, str):
                    return value.lower() in ('true', '1', 't', 'y', 'yes')
                return bool(value)
            return cast_to(value)
        except (ValueError, TypeError):
            return default

    def _get_default_for_type(self, type_: Optional[Type[T]]) -> Optional[T]:
        """Get sensible default for common types"""
        if type_ is None:
            return None
        defaults = {
            list: [],
            dict: {},
            str: "",
            int: 0,
            float: 0.0,
            bool: False
        }
        return defaults.get(type_, None)
    
    @handle_errors(default=None)
    def get(self, key: str, cast_to: Optional[Type] = None, default: Any = None) -> Any:
        """
        Get value with optional type casting
        
        Args:
            key: Key to retrieve
            cast_to: Type to cast to (None for raw value)
            default: Default value if key not found
            
        Returns:
            Retrieved value (cast to specified type if requested)
        """
        if self.cache_enabled and key in self.cache:
            cached = self.cache[key]
            if not cached['expire'] or cached['expire'] > datetime.now():
                return self._cast_value(cached['value'], cast_to, default)
        db_value = self.real_adapter.get(key)
        if db_value is not None and self.cache_enabled:
            self.cache[key] = {
                'value': db_value,
                'expire': datetime.now() + timedelta(seconds=self.default_cache_ttl)
            }
        return self._cast_value(db_value, cast_to, default)

    @handle_errors(default=False)
    def set(self, key: str, value: Any, expire: Optional[Union[int, str]] = None) -> bool:
        """
        Store value in both cache and database
    
        Args:
            key: Key to set
            value: Value to store
            expire: Optional TTL in seconds
    
        Returns:
            True if successful in both cache and database
        """
        if isinstance(expire, str):
            try:
                expire = int(expire)
            except ValueError:
                logger.warning(f"Invalid expire value for key '{key}', using default TTL")
                expire = self.default_cache_ttl
        db_success = self.real_adapter.set(key, value, expire=None)

        if db_success and self.cache_enabled:
            cache_ttl = expire if expire is not None else self.default_cache_ttl
            if isinstance(cache_ttl, str):
                try:
                    cache_ttl = int(cache_ttl)
                except ValueError:
                    logger.warning(f"Invalid expire value for key '{key}', using default TTL")
                    cache_ttl = self.default_cache_ttl
            expire_time = datetime.now() + timedelta(seconds=cache_ttl)
            self.cache[key] = {
                'value': value,
                'expire': expire_time
            }
            self._clean_cache()
        return db_success


    @handle_errors(default=False)
    def delete(self, key: str) -> bool:
        """
        Delete key from BOTH cache and database
        
        Args:
            key: Key to delete
            
        Returns:
            True if deleted from both, False otherwise
        """
        cache_deleted = False
        if self.cache_enabled and key in self.cache:
            self.cache.pop(key)
            cache_deleted = True

        db_deleted = self.real_adapter.delete(key)
        
        return db_deleted and (not self.cache_enabled or cache_deleted)

    @handle_errors(default=False)
    def exists(self, key: str) -> bool:
        """
        Check if key exists in cache or database
        
        Args:
            key: Key to check
            
        Returns:
            True if exists in either cache or database
        """
        if self.cache_enabled and key in self.cache:
            cached = self.cache[key]
            if not cached['expire'] or cached['expire'] > datetime.now():
                return True
                
        return self.real_adapter.exists(key)

    @handle_errors(default=False)
    def expire(self, key: str, ttl: int) -> bool:
        """
        Set expiration time for key in CACHE ONLY
        
        Args:
            key: Key to set expiration for
            ttl: Time-to-live in seconds (cache only)
            
        Returns:
            True if expiration set in cache, False otherwise
        """
        if not self.cache_enabled:
            return False
            
        if key in self.cache:
            self.cache[key]['expire'] = datetime.now() + timedelta(seconds=ttl)
            return True

        value = self.real_adapter.get(key)
        if value is not None:
            self.cache[key] = {
                'value': value,
                'expire': datetime.now() + timedelta(seconds=ttl)
            }
            return True
        return False

    @handle_errors(default=None)
    def ttl(self, key: str) -> Optional[int]:
        """
        Get remaining time-to-live for key (cache only)
        
        Args:
            key: Key to check
            
        Returns:
            Remaining seconds in cache or None if no expiration
        """
        if self.cache_enabled and key in self.cache:
            cached = self.cache[key]
            if cached['expire']:
                remaining = (cached['expire'] - datetime.now()).total_seconds()
                return max(0, int(remaining))
                
        return None

    @handle_errors(default=False)
    def close(self) -> bool:
        """Close connections and clear cache"""
        self.cache.clear()
        return self.real_adapter.close()

    def get_collection(self, collection_name: str) -> Any:
        """
        Get collection from underlying database with cache support
        
        Args:
            collection_name: Name of collection/table
            
        Returns:
            Collection wrapper instance
        """
        return CachedCollectionWrapper(
            self.real_adapter.get_collection(collection_name),
            self
        )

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