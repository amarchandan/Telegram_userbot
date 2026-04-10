import redis
from redis.exceptions import RedisError
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, Type, TypeVar, Union
from pybot.database.base import DatabaseAdapter
from pybot.core.logger import logger
    
class RedisAdapter(DatabaseAdapter):
    def __init__(self, url: str = "redis://localhost:6379/0", **kwargs):
        self.connection = None
        self.url = url
        logger.info("Initialized RedisAdapter with Hiredis parser")

    def connect(self, connection_params) -> bool:
        try:
            self.connection = redis.from_url(
                    self.url,
                    decode_responses=True,
                    socket_timeout=5,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                    max_connections=20,
                    health_check_interval=30
            )
            if not self.connection.ping():
                raise RedisError("Connection test failed")

            logger.info(f"Connected to Redis (Hiredis: {redis.connection.HIREDIS_AVAILABLE})")
            return True
        except redis.ConnectionError as e:
            logger.error(f"Redis connection failed: {e}")
            self.connection = None
            return False

    
    def get(self, key: str, cast_to: Optional[Type] = None, default: Any = None) -> Any:
        try:
            if self.connection:
                return self.connection.get(key)
            return None
        except RedisError as e:
            return logger.error(f"Error getting key {key}: {e}") or False

    
    def set(self, key, value, expire=None):
        try:
            if self.connection:
                self.connection.set(key, value)
            return True
        except RedisError as e:
            logger.error(f"Error setting key {key}: {e}")
            return False
    
    def delete(self, key):
        try:
            if self.connection:
                self.connection.delete(key)
            return True
        except RedisError as e:
            logger.error(f"Error deleting key {key}: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        try:
            if self.connection:
                return self.connection.exists(key) > 0 # type: ignore
            return False
        except RedisError as e:
            logger.error(f"Error checking existence of key {key}: {e}")
            return False

    def expire(self, key: str, ttl: int) -> bool:
        try:
            if self.connection:
                self.connection.expire(key, ttl)
            return True
        except RedisError:
            return False

    def ttl(self, key: str) -> Optional[int]:
        try:
            if self.connection:
                ttl = self.connection.ttl(key)
                if isinstance(ttl, int) and ttl >= 0:
                    return ttl
                else:
                    return None
            return None
        except RedisError:
            return None
    
    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None
        return True
    
    def get_collection(self, collection_name):
        """Redis doesn't have collections, so we use key prefixes"""
        return RedisCollectionWrapper(self, collection_name)

class RedisCollectionWrapper:
    def __init__(self, adapter, prefix):
        self.adapter = adapter
        self.prefix = f"{prefix}:"
    
    def _get_full_key(self, key):
        return f"{self.prefix}{key}"
    
    def get(self, key):
        return self.adapter.get(self._get_full_key(key))
    
    def set(self, key, value):
        return self.adapter.set(self._get_full_key(key), value)
    
    def delete(self, key):
        return self.adapter.delete(self._get_full_key(key))
    
    def exists(self, key):
        return self.adapter.exists(self._get_full_key(key))

    def expire(self, key: str, ttl: int) -> bool:
        return self.adapter.expire(self._get_full_key(key), ttl)
    
    def ttl(self, key: str) -> Optional[int]:
        return self.adapter.ttl(self._get_full_key(key))
    
    def close(self) -> bool:
        return self.adapter.close()
    
    def get_collection(self, collection_name):
        """Redis doesn't have nested collections, so we return self"""
        return self