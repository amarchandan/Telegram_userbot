from abc import ABC, abstractmethod
from typing import Any, Optional, Dict, Type, TypeVar, Union
from pybot.core.logger import logger

class DatabaseAdapter(ABC):
    @abstractmethod
    def connect(self, connection_params: Dict) -> bool:
        """Establish database connection"""
        pass
    
    @abstractmethod
    def get(self, key: str, cast_to: Optional[Type] = None, default: Any = None) -> Any:
        """Get value by key with optional type casting"""
        pass
    
    @abstractmethod
    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """Set key-value pair with optional expiration"""
        pass
    
    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete a key"""
        pass
    
    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        pass
    
    @abstractmethod
    def expire(self, key: str, ttl: int) -> bool:
        """Set expiration time for key"""
        pass
    
    @abstractmethod
    def ttl(self, key: str) -> Optional[int]:
        """Get remaining time to live for key"""
        pass
    
    @abstractmethod
    def close(self) -> bool:
        """Close the connection"""
        pass
    
    @abstractmethod
    def get_collection(self, collection_name: str) -> Any:
        """Get a collection/table"""
        pass