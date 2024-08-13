#!/usr/bin/env python3
"""
SQL Schema Manager for Finance Ledger.
Handles loading and executing SQL files for schema creation and maintenance.
"""
import sys
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import duckdb

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_config


class SQLSchemaManager:
    """Manages SQL schema files and database operations."""

    def __init__(self, connection: duckdb.DuckDBPyConnection = None):
        self.connection = connection
        self.logger = logging.getLogger(__name__)
        self.config = get_config()

        # Define SQL file locations
        self.project_root = Path(__file__).parent.parent.parent
        self.sql_dir = self.project_root / "sql"
        self.schema_dir = self.sql_dir / "schema"
        self.views_dir = self.sql_dir / "views"
        self.migrations_dir = self.sql_dir / "migrations"

    def get_schema_files(self) -> List[Path]:
        """Get all schema files in order."""
        if not self.schema_dir.exists():
            self.logger.warning(f"Schema directory not found: {self.schema_dir}")
            return []

        # Get files in order (01_, 02_, etc.)
        schema_files = sorted(self.schema_dir.glob("*.sql"))
        return schema_files

    def get_view_files(self) -> List[Path]:
        """Get all view files."""
        if not self.views_dir.exists():
            self.logger.warning(f"Views directory not found: {self.views_dir}")
            return []

        view_files = list(self.views_dir.glob("*.sql"))
        return view_files

    def get_migration_files(self) -> List[Path]:
        """Get all migration files in order."""
        if not self.migrations_dir.exists():
            self.logger.warning(f"Migrations directory not found: {self.migrations_dir}")
            return []

        # Get files in order (001_, 002_, etc.)
        migration_files = sorted(self.migrations_dir.glob("*.sql"))
        return migration_files

    def load_sql_file(self, file_path: Path) -> str:
        """Load SQL content from file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            self.logger.debug(f"Loaded SQL file: {file_path}")
            return content
        except Exception as e:
            self.logger.error(f"Failed to load SQL file {file_path}: {e}")
            raise

    def execute_sql_file(self, file_path: Path, connection: duckdb.DuckDBPyConnection = None) -> None:
        """Execute a SQL file."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        try:
            sql_content = self.load_sql_file(file_path)

            # Split SQL content by semicolons and execute each statement
            statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]

            for statement in statements:
                if statement:
                    conn.execute(statement)

            self.logger.info(f"Successfully executed SQL file: {file_path.name}")

        except Exception as e:
            self.logger.error(f"Failed to execute SQL file {file_path}: {e}")
            raise

    def create_schema(self, connection: duckdb.DuckDBPyConnection = None) -> None:
        """Create database schema by executing all schema files in order."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        self.logger.info("Creating database schema...")

        try:
            # Execute schema files in order
            schema_files = self.get_schema_files()

            if not schema_files:
                self.logger.warning("No schema files found")
                return

            for schema_file in schema_files:
                self.logger.info(f"Executing schema file: {schema_file.name}")
                self.execute_sql_file(schema_file, conn)

            self.logger.info(f"Schema creation completed - executed {len(schema_files)} files")

        except Exception as e:
            self.logger.error(f"Schema creation failed: {e}")
            raise

    def create_views(self, connection: duckdb.DuckDBPyConnection = None) -> None:
        """Create database views by executing all view files."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        self.logger.info("Creating database views...")

        try:
            view_files = self.get_view_files()

            if not view_files:
                self.logger.warning("No view files found")
                return

            for view_file in view_files:
                self.logger.info(f"Executing view file: {view_file.name}")
                try:
                    self.execute_sql_file(view_file, conn)
                except Exception as e:
                    self.logger.warning(f"Failed to create view from {view_file.name}: {e}")
                    # Continue with other views even if one fails

            self.logger.info(f"View creation completed - processed {len(view_files)} files")

        except Exception as e:
            self.logger.error(f"View creation failed: {e}")
            raise

    def initialize_database(self, connection: duckdb.DuckDBPyConnection = None) -> Dict[str, Any]:
        """Initialize complete database schema and views."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        self.logger.info("Initializing database...")

        result = {
            'schema_created': False,
            'views_created': False,
            'schema_files_count': 0,
            'view_files_count': 0,
            'errors': []
        }

        try:
            # Create schema first
            schema_files = self.get_schema_files()
            result['schema_files_count'] = len(schema_files)

            self.create_schema(conn)
            result['schema_created'] = True

            # Then create views
            view_files = self.get_view_files()
            result['view_files_count'] = len(view_files)

            self.create_views(conn)
            result['views_created'] = True

            self.logger.info("Database initialization completed successfully")

        except Exception as e:
            error_msg = f"Database initialization failed: {e}"
            self.logger.error(error_msg)
            result['errors'].append(error_msg)

        return result

    def recreate_views(self, connection: duckdb.DuckDBPyConnection = None) -> bool:
        """Recreate all views (useful after schema changes)."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        try:
            self.logger.info("Recreating database views...")
            self.create_views(conn)
            return True
        except Exception as e:
            self.logger.error(f"Failed to recreate views: {e}")
            return False

    def validate_schema(self, connection: duckdb.DuckDBPyConnection = None) -> Dict[str, Any]:
        """Validate that all required tables and views exist."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        validation = {
            'tables': {},
            'views': {},
            'sequences': {},
            'indexes': {},
            'valid': True,
            'errors': []
        }

        try:
            # Check tables
            expected_tables = ['asn_transactie_stg', 'asn_transactie']
            for table in expected_tables:
                try:
                    result = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
                    validation['tables'][table] = {'exists': True, 'count': result[0]}
                except Exception as e:
                    validation['tables'][table] = {'exists': False, 'error': str(e)}
                    validation['valid'] = False

            # Check views
            expected_views = ['vw_asn_transactie', 'vw_review_queue', 'vw_review_stats', 'vw_tax_adjustments']
            for view in expected_views:
                try:
                    result = conn.execute(f"SELECT COUNT(*) FROM {view}").fetchone()
                    validation['views'][view] = {'exists': True, 'count': result[0]}
                except Exception as e:
                    validation['views'][view] = {'exists': False, 'error': str(e)}
                    validation['valid'] = False

            # Check sequences
            try:
                conn.execute("SELECT nextval('asn_transactie_id_seq')")
                validation['sequences']['asn_transactie_id_seq'] = {'exists': True}
            except Exception as e:
                validation['sequences']['asn_transactie_id_seq'] = {'exists': False, 'error': str(e)}
                validation['valid'] = False

            self.logger.info(f"Schema validation completed - Valid: {validation['valid']}")

        except Exception as e:
            error_msg = f"Schema validation failed: {e}"
            validation['errors'].append(error_msg)
            validation['valid'] = False

        return validation

    def get_schema_info(self) -> Dict[str, Any]:
        """Get information about available schema files."""
        info = {
            'sql_directory': str(self.sql_dir),
            'schema_directory': str(self.schema_dir),
            'views_directory': str(self.views_dir),
            'schema_files': [],
            'view_files': []
        }

        # Get schema files info
        for file_path in self.get_schema_files():
            try:
                content = self.load_sql_file(file_path)
                info['schema_files'].append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'size': len(content),
                    'lines': len(content.split('\n'))
                })
            except Exception as e:
                info['schema_files'].append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'error': str(e)
                })

        # Get view files info
        for file_path in self.get_view_files():
            try:
                content = self.load_sql_file(file_path)
                info['view_files'].append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'size': len(content),
                    'lines': len(content.split('\n'))
                })
            except Exception as e:
                info['view_files'].append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'error': str(e)
                })

        return info

    def run_migrations(self, connection: duckdb.DuckDBPyConnection = None) -> Dict[str, Any]:
        """Run database migrations."""
        conn = connection or self.connection
        if not conn:
            raise ValueError("No database connection available")

        self.logger.info("Running database migrations...")

        result = {
            'migrations_run': 0,
            'migrations_skipped': 0,
            'errors': []
        }

        try:
            migration_files = self.get_migration_files()

            if not migration_files:
                self.logger.info("No migration files found")
                return result

            for migration_file in migration_files:
                self.logger.info(f"Running migration: {migration_file.name}")
                try:
                    self.execute_sql_file(migration_file, conn)
                    result['migrations_run'] += 1
                    self.logger.info(f"✅ Migration completed: {migration_file.name}")
                except Exception as e:
                    if "already exists" in str(e).lower() or "duplicate column" in str(e).lower():
                        self.logger.info(f"⏭️  Migration skipped (already applied): {migration_file.name}")
                        result['migrations_skipped'] += 1
                    else:
                        error_msg = f"Migration failed {migration_file.name}: {e}"
                        self.logger.error(error_msg)
                        result['errors'].append(error_msg)

            self.logger.info(f"Migrations completed - ran {result['migrations_run']}, skipped {result['migrations_skipped']}")

        except Exception as e:
            error_msg = f"Migration process failed: {e}"
            self.logger.error(error_msg)
            result['errors'].append(error_msg)

        return result