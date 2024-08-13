#!/usr/bin/env python3
"""
Connection manager for DuckDB to handle single connection instance.
Prevents multiple connections to the same database file.
"""
import sys
import threading
import logging
import duckdb
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_config


class DuckDBConnectionManager:
    """Singleton connection manager for DuckDB."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # Only initialize once
        if hasattr(self, '_initialized'):
            return

        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        self.db_path = self.config.get_database_path()
        self._connection = None
        self._connection_lock = threading.Lock()
        self._initialized = True

        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Get the singleton database connection."""
        if self._connection is None:
            with self._connection_lock:
                if self._connection is None:
                    self._connect()
        return self._connection

    def _connect(self):
        """Create database connection with retry logic."""
        max_retries = 3
        retry_delay = 1

        for attempt in range(max_retries):
            try:
                self._connection = duckdb.connect(str(self.db_path))
                self.logger.info(f"Connected to DuckDB: {self.db_path}")
                return

            except Exception as e:
                if "already open" in str(e) or "being used by another process" in str(e):
                    if attempt < max_retries - 1:
                        self.logger.warning(f"Database locked, retry {attempt + 1}/{max_retries} in {retry_delay}s...")
                        import time
                        time.sleep(retry_delay)
                        retry_delay *= 2
                    else:
                        raise Exception(
                            f"Database file locked after {max_retries} attempts. "
                            f"Please close other connections and try again. "
                            f"Run 'python fix_database_lock.py' to identify blocking processes."
                        )
                else:
                    raise e

    def close_connection(self):
        """Close the database connection."""
        with self._connection_lock:
            if self._connection is not None:
                try:
                    self._connection.close()
                    self.logger.info("Closed DuckDB connection")
                except Exception as e:
                    self.logger.warning(f"Error closing connection: {e}")
                finally:
                    self._connection = None

    def is_connected(self) -> bool:
        """Check if connection is active."""
        return self._connection is not None

    def execute_query(self, query: str, params: list = None):
        """Execute a query using the singleton connection."""
        conn = self.get_connection()
        if params:
            return conn.execute(query, params)
        else:
            return conn.execute(query)

    def reconnect(self):
        """Force reconnection (useful for error recovery)."""
        self.close_connection()
        return self.get_connection()

    @classmethod
    def reset_instance(cls):
        """Reset the singleton instance (for testing)."""
        with cls._lock:
            if cls._instance is not None:
                if hasattr(cls._instance, '_connection') and cls._instance._connection:
                    cls._instance.close_connection()
                cls._instance = None


# Global convenience function
def get_db_connection() -> duckdb.DuckDBPyConnection:
    """Get the global database connection."""
    manager = DuckDBConnectionManager()
    return manager.get_connection()


# Context manager for safe connection usage
class DatabaseContext:
    """Context manager for database operations."""

    def __init__(self):
        self.manager = DuckDBConnectionManager()
        self.connection = None

    def __enter__(self):
        self.connection = self.manager.get_connection()
        return self.connection

    def __exit__(self, exc_type, exc_val, exc_tb):
        # Don't close the connection - it's managed by the singleton
        pass