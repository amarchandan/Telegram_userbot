import os
from sqlalchemy import create_engine, Column, String, LargeBinary, DateTime, event, inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session

import pickle
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, Type, TypeVar, Union
from pybot.database.base import DatabaseAdapter
from pybot.core.logger import logger

T = TypeVar('T')
Base = declarative_base()

class KeyValueModel(Base):
    __tablename__ = 'key_value'
    key = Column(String(255), primary_key=True)
    value = Column(LargeBinary)
    expire_at = Column(DateTime)
    updated_at = Column(DateTime)

class SQLAdapter(DatabaseAdapter):
    def __init__(self):
        self.url = "sqlite:///pybot.db"  # Default SQLite database
        self.db_name = "pybot"
        self.connect_args = {}
        self.engine = None
        self.session_factory = None
        self.Session = None
        self._tables_created = False
        logger.info("Initialized SQLAdapter")

    def connect(self, connection_params):
        try:
            if 'sqlite' in self.url:
                self._ensure_sqlite_path(self.url)

            self.engine = create_engine(
                self.url,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
                pool_recycle=3600,
                connect_args={'check_same_thread': False if 'sqlite' in self.url else {}},
                **self.connect_args
            )
            
            # Configure session factory with scoped_session
            self.session_factory = sessionmaker(bind=self.engine)
            self.Session = scoped_session(self.session_factory)
            
            # Create tables if they don't exist
            self._create_tables()
            
            # Set up connection event listeners
            self._setup_event_listeners()

            logger.info("Connected to SQL")
            return True
            
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            self.engine = None
            self.Session = None
            return False

    def _ensure_sqlite_path(self, url):
        """Ensure directory exists for SQLite database"""
        if url.startswith('sqlite:///'):
            db_path = url[10:]  # Remove 'sqlite:///' prefix
            db_dir = os.path.dirname(db_path)
            if db_dir:  # If path contains directories
                os.makedirs(db_dir, exist_ok=True)
                logger.info(f"Created directory for SQLite database: {db_dir}")

    def _create_tables(self):
        """Ensure all required tables exist"""
        if not self._tables_created and self.engine:
            try:
                # Check if tables exist
                inspector = inspect(self.engine)
                if not inspector.has_table('key_value'):
                    Base.metadata.create_all(self.engine)
                    logger.info("Created required database tables")
                self._tables_created = True
            except Exception as e:
                logger.error(f"Error creating tables: {e}")
                raise

    def _setup_event_listeners(self):
        """Set up SQLAlchemy event listeners"""
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            if self.engine and getattr(self.engine, "url", None) and 'sqlite' in self.engine.url.drivername:
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA synchronous=NORMAL")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

    def get(self, key: str, cast_to: Optional[Type] = None, default: Any = None) -> Any:
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:
            record = session.query(KeyValueModel).filter_by(key=key).first()
            if record:
                raw_value = getattr(record, 'value', None)
                value = pickle.loads(raw_value) if raw_value is not None else None
                return value
            return None
        except Exception as e:
            logger.error(f"Error getting key {key}: {e}")
            session.rollback()
            return None
        finally:
            session.close()


    def set(self, key, value, expire=None):
        expire_at = datetime.now() + timedelta(seconds=expire) if expire else None
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:
            serialized = pickle.dumps(value) if value is not None else None
            record = session.query(KeyValueModel).filter_by(key=key).first()
            
            if record:
                setattr(record, 'value', serialized)
                setattr(record, 'expire_at', expire_at)
                setattr(record, 'updated_at', datetime.now())
            else:
                record = KeyValueModel(
                    key=key,
                    value=serialized,
                    expire_at=expire_at,
                    updated_at=datetime.now()
                )
                session.add(record)
            
            session.commit()
            return True
        except Exception as e:
            logger.error(f"Error setting key {key}: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def delete(self, key):
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:
            deleted = session.query(KeyValueModel).filter_by(key=key).delete()
            session.commit()
            return deleted > 0
        except Exception as e:
            logger.error(f"Error deleting key {key}: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def exists(self, key):
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:
            return session.query(KeyValueModel).filter_by(key=key).count() > 0
        except Exception as e:
            logger.error(f"Error checking existence of key {key}: {e}")
            return False
        finally:
            session.close()

    def expire(self, key, ttl):
        expire_at = datetime.now() + timedelta(seconds=ttl)
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:            # Update database
            updated = session.query(KeyValueModel).filter_by(key=key).update({
                'expire_at': expire_at,
                'updated_at': datetime.now()
            })
            session.commit()
            return updated > 0
        except Exception as e:
            logger.error(f"Error setting expiration for key {key}: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def ttl(self, key):
        if self.Session is None:
            raise RuntimeError("Database session is not initialized. Did you call connect()?")
        
        session = self.Session()
        try:
            record = session.query(KeyValueModel).filter_by(key=key).first()
            if record is not None and getattr(record, "expire_at", None):
                remaining = (record.expire_at - datetime.now()).total_seconds()
                return max(0, int(remaining)) if remaining > 0 else None
            return None
        except Exception as e:
            logger.error(f"Error getting TTL for key {key}: {e}")
            return None
        finally:
            session.close()

    def close(self):
        try:
            if self.Session:
                self.Session.remove()
            if self.engine:
                self.engine.dispose()
            logger.info("Closed database connection")
            return True
        except Exception as e:
            logger.error(f"Error closing database: {e}")
            return False

    def get_collection(self, collection_name):
        """For SQL, we'll use different tables as collections"""
        return SQLCollectionWrapper(self, collection_name)

class SQLCollectionWrapper:
    def __init__(self, adapter, table_name):
        self.adapter = adapter
        self.table_name = table_name
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Dynamically create table if it doesn't exist"""
        if not self.adapter.engine:
            raise RuntimeError("Database engine not initialized")
        
        inspector = inspect(self.adapter.engine)
        if not inspector.has_table(self.table_name):
            # Dynamically create the table
            metadata = Base.metadata
            table_class = type(
                f'Table_{self.table_name}',
                (Base,),
                {
                    '__tablename__': self.table_name,
                    '__table_args__': {'extend_existing': True},
                    'id': Column(String(255), primary_key=True),
                    'data': Column(LargeBinary),
                    'expire_at': Column(DateTime),
                    'updated_at': Column(DateTime)
                }
            )
            table_class.__table__.create(self.adapter.engine)
            logger.info(f"Created new table '{self.table_name}'")

    def get(self, key):
        session = self.adapter.Session()
        try:
            record = session.query(KeyValueModel).filter_by(key=key).first()
            if record:
                value = pickle.loads(record.value) if record.value else None
                return value
            return None
        except Exception as e:
            logger.error(f"Error getting key {key}: {e}")
            session.rollback()
            return None
        finally:
            session.close()

    def set(self, key, value):
        session = self.adapter.Session()
        try:
            table = Base.metadata.tables[self.table_name]
            serialized = pickle.dumps(value) if value is not None else None
            
            # Check if exists
            existing = session.execute(
                table.select().where(table.c.id == key)
            ).fetchone()
            
            if existing:
                session.execute(
                    table.update()
                    .where(table.c.id == key)
                    .values(
                        data=serialized,
                        updated_at=datetime.now()
                    )
                )
            else:
                session.execute(
                    table.insert().values(
                        id=key,
                        data=serialized,
                        updated_at=datetime.now()
                    )
                )
            session.commit()
            return True
        except Exception as e:
            logger.error(f"Error setting in collection {self.table_name}: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def delete(self, key):
        session = self.adapter.Session()
        try:
            table = Base.metadata.tables[self.table_name]
            deleted = session.execute(
                table.delete().where(table.c.id == key)
            ).rowcount
            session.commit()
            return deleted > 0
        except Exception as e:
            logger.error(f"Error deleting from collection {self.table_name}: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def exists(self, key):
        session = self.adapter.Session()
        try:
            table = Base.metadata.tables[self.table_name]
            count = session.execute(
                table.select().where(table.c.id == key)
            ).rowcount
            return count > 0
        except Exception as e:
            logger.error(f"Error checking existence in collection {self.table_name}: {e}")
            return False
        finally:
            session.close()