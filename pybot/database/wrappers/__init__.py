"""
Adapter Wrappers Package

Provides:
- CachedDatabaseAdapter: Caching layer wrapper
- Collection wrappers
"""

from .cached import CachedDatabaseAdapter
from .collections import CachedCollectionWrapper

__all__ = ['CachedDatabaseAdapter', 'CachedCollectionWrapper']