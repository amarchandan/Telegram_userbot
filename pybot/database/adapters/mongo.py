import pip
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import pickle
from bson import Binary
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, Type, TypeVar, Union
from pybot.database.base import DatabaseAdapter
from pybot.core.logger import logger

class MongoAdapter(DatabaseAdapter):
    def __init__(self, url: str = "mongodb://localhost:27017/", db_name: str = "telegram_bot", **kwargs):
        self.client = None
        self.db = None
        self.logger = logger
        self.url = url
        self.db_name = db_name
        self.logger.info("Initialized MongoAdapter")

    def connect(self, connection_params: Dict) -> bool:
        try:
            url = connection_params.get("url", self.url)
            db_name = connection_params.get("db_name", self.db_name)
            self.client = MongoClient(
                url,
                maxPoolSize=100,
                connectTimeoutMS=3000,
                socketTimeoutMS=30000,
                serverSelectionTimeoutMS=5000,
                retryWrites=True,
                retryReads=True
            )
            self.db = self.client[db_name]

            self.client.admin.command('ping')
            self.logger.info("Connected to MongoDB")
            return True
        except PyMongoError as e:
            self.logger.error(f"MongoDB connection failed: {e}")
            self.client = None
            self.db = None
            return False

    def get_collection(self, collection_name):
        """Get a MongoDB collection with proper connection checking"""
        if self.db is None:
            raise ConnectionError("Database not connected")
        return MongoCollectionWrapper(self.db, collection_name)

    def get(self, key: str, cast_to: Optional[Type] = None, default: Any = None) -> Any:
        try:
            if self.db is not None:
                doc = self.db['key_value'].find_one({'_id': key})
                if doc:
                    value = pickle.loads(doc['value']) if isinstance(doc['value'], Binary) else doc['value']
                    return value
            return None
        except PyMongoError:
            return None

    def set(self, key, value, expire=None):
        try:
            if self.db is not None:
                serialized = Binary(pickle.dumps(value)) if not isinstance(value, (str, int, float, bool)) else value
                self.db['key_value'].update_one(
                    {'_id': key},
                    {'$set': {
                        'value': serialized,
                        'updated_at': datetime.now()
                    }},
                    upsert=True
                )
            return True
        except PyMongoError:
            return False

    def delete(self, key):
        try:
            if self.db is not None:
                self.db['key_value'].delete_one({'_id': key})
            return True
        except PyMongoError:
            return False

    def exists(self, key):
        try:
            if self.db is not None:
                return self.db['key_value'].count_documents({'_id': key}) > 0
            return False
        except PyMongoError:
            return False
    
    def expire(self, key, ttl):
        try:
            expire_at = datetime.now() + timedelta(seconds=ttl)
            if self.db is not None:
                self.db['key_value'].update_one(
                    {'_id': key},
                    {'$set': {'expire_at': expire_at}}
                )
            return True
        except PyMongoError:
            return False
    
    def ttl(self, key):
        try:
            if self.db is not None:
                doc = self.db['key_value'].find_one(
                    {'_id': key},
                    {'expire_at': 1}
                )
                if doc and 'expire_at' in doc and doc['expire_at'] is not None:
                    remaining = (doc['expire_at'] - datetime.now()).total_seconds()
                    return max(0, int(remaining)) if remaining > 0 else None
            return None
        except PyMongoError:
            return None
    
    def close(self):
        if self.client:
            self.client.close()
            self.client = None
            self.db = None
        return True

class MongoCollectionWrapper:
    def __init__(self, db, collection_name: str):
        """
        Initialize MongoDB collection wrapper
        
        Args:
            db: MongoDB database instance
            collection_name: Name of the collection to wrap
        """
        self.collection = db[collection_name]
        from pybot.core.logger import logger
        self.logger = logger
        self.logger.info(f"Initialized MongoDB collection wrapper for '{collection_name}'")

    def _serialize_value(self, value: Any) -> Any:
        """Serialize non-basic types for MongoDB storage"""
        if isinstance(value, (str, int, float, bool, bytes)):
            return value
        return Binary(pickle.dumps(value))

    def _deserialize_value(self, value: Any) -> Any:
        """Deserialize value if it was serialized"""
        if isinstance(value, Binary):
            return pickle.loads(value)
        return value

    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """
        Store a document in the collection
        
        Args:
            key: Document ID
            value: Value to store
            expire: Optional expiration in seconds
            
        Returns:
            True if successful, False otherwise
        """
        try:
            expire_at = datetime.now() + timedelta(seconds=expire) if expire else None
            serialized = self._serialize_value(value)

            result = self.collection.update_one(
                {'_id': key},
                {'$set': {
                    'value': serialized,
                    'updated_at': datetime.now()
                }},
                upsert=True
            )
            return result.acknowledged
        except Exception as e:
            self.logger.error(f"Error setting document '{key}': {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a document from the collection
        
        Args:
            key: Document ID to retrieve
            
        Returns:
            The stored value or None if not found/expired
        """
        try:
            self.collection.find_one({'_id': key})
        except Exception as e:
            self.logger.error(f"Error getting document '{key}': {e}")
            return None

    def delete(self, key: str) -> bool:
        """
        Delete a document from the collection
        
        Args:
            key: Document ID to delete
            
        Returns:
            True if document was deleted, False otherwise
        """
        try:
            result = self.collection.delete_one({'_id': key})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"Error deleting document '{key}': {e}")
            return False

    def exists(self, key: str) -> bool:
        """
        Check if a document exists in the collection
        
        Args:
            key: Document ID to check
            
        Returns:
            True if document exists and isn't expired, False otherwise
        """
        try:
            doc = self.collection.find_one({'_id': key}, {'_id': 1, 'expire_at': 1})
            if doc:
                if doc.get('expire_at') and doc['expire_at'] < datetime.now():
                    self.collection.delete_one({'_id': key})
                    return False
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error checking document '{key}': {e}")
            return False

    def expire(self, key: str, ttl: int) -> bool:
        """
        Set expiration time for a document
        
        Args:
            key: Document ID
            ttl: Time to live in seconds
            
        Returns:
            True if expiration was set, False otherwise
        """
        try:
            expire_at = datetime.now() + timedelta(seconds=ttl)
            result = self.collection.update_one(
                {'_id': key},
                {'$set': {
                    'expire_at': expire_at,
                    'updated_at': datetime.now()
                }}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error setting expiration for '{key}': {e}")
            return False

    def ttl(self, key: str) -> Optional[int]:
        """
        Get remaining time to live for a document
        
        Args:
            key: Document ID
            
        Returns:
            Remaining TTL in seconds or None if no expiration
        """
        try:
            doc = self.collection.find_one(
                {'_id': key},
                {'expire_at': 1}
            )
            if doc and doc.get('expire_at'):
                remaining = (doc['expire_at'] - datetime.now()).total_seconds()
                return max(0, int(remaining)) if remaining > 0 else None
            return None
        except Exception as e:
            self.logger.error(f"Error getting TTL for '{key}': {e}")
            return None

    def count(self) -> int:
        """
        Count documents in the collection
        
        Returns:
            Number of documents in the collection
        """
        try:
            return self.collection.count_documents({})
        except Exception as e:
            self.logger.error(f"Error counting documents: {e}")
            return 0

    def clear(self) -> bool:
        """
        Clear all documents from the collection
        
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.collection.delete_many({})
            return result.acknowledged
        except Exception as e:
            self.logger.error(f"Error clearing collection: {e}")
            return False