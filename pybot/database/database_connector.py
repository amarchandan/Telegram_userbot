from typing import Optional, Dict
from abc import ABC
from pybot.database.base import DatabaseAdapter
from pybot.database.wrappers import CachedDatabaseAdapter
from pybot.core.logger import logger


class CylixDB(ABC):
    """
    Unified connector for database initialization with auto db-type detection,
    adapter creation, and optional caching layer.
    """

    def __init__(self, url: str, cache_settings: Optional[Dict] = None):
        self.url = url.strip()
        self.db_type = self.detect_db_type()
        self.cache_settings = cache_settings or {
            'enabled': True,
            'max_size': 1000,
            'ttl': 43200  # 12 hours
        }
        self.adapter: Optional[DatabaseAdapter] = None

    def detect_db_type(self) -> str:
        """Detect database type from URL."""
        if self.url.startswith("redis://") or self.url.startswith("rediss://"):
            return "redis"
        elif self.url.startswith("mongodb://") or self.url.startswith("mongodb+srv://"):
            return "mongodb"
        else:
            return "sql"

    def create_adapter(self) -> DatabaseAdapter:
        """Create the correct adapter with optional cache."""
        try:
            logger.info(f"Creating {self.db_type} adapter")
            if self.db_type == "redis":
                from pybot.database.adapters import RedisAdapter
                adapter = RedisAdapter(self.url)
            elif self.db_type == "mongodb":
                from pybot.database.adapters import MongoAdapter
                adapter = MongoAdapter(self.url)
            else:
                from pybot.database.adapters import SQLAdapter
                adapter = SQLAdapter()

            # Add caching layer
            if self.cache_settings.get("enabled", False):
                logger.info("Adding cache layer to adapter")
                return CachedDatabaseAdapter(adapter, self.cache_settings)

            return adapter

        except ImportError as e:
            logger.error(f"Missing dependencies for {self.db_type}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error creating adapter: {e}")
            raise

    def connect(self) -> Optional[DatabaseAdapter]:
        """Final connector: creates, wraps and connects adapter."""
        self.adapter = self.create_adapter()

        success = self.adapter.connect(connection_params={})
        if success:
            logger.info(f"Successfully connected to {self.db_type.upper()} database.")
            return self.adapter
        else:
            logger.error(f"Failed to connect to {self.db_type.upper()} database.")
            return None