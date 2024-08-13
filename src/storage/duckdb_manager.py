"""
DuckDB database manager for persistent storage of transactions.
"""
import duckdb
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.base import StandardTransaction
from categorization.rules_engine import CategoryResult
from config import get_config
from storage.sql_schema_manager import SQLSchemaManager
from storage.connection_manager import DuckDBConnectionManager


class DuckDBManager:
    """Manages DuckDB database operations with staging and integration layers."""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.config = get_config()
        self.logger = logging.getLogger(__name__)

        # Use singleton connection manager
        self.connection_manager = DuckDBConnectionManager()

        # Layer configuration
        self.staging_table = "asn_transactie_stg"
        self.integration_table = "asn_transactie"
        self.business_view = "vw_asn_transactie"

        # Initialize SQL schema manager
        self.sql_manager = SQLSchemaManager()
    
    def connect(self):
        """Get database connection via connection manager."""
        connection = self.connection_manager.get_connection()

        # Update SQL manager connection
        self.sql_manager.connection = connection

        return connection

    def initialize_schema(self):
        """Initialize database schema using SQL files."""
        conn = self.connect()

        # First, run the base schema initialization
        result = self.sql_manager.initialize_database(conn)

        # Then run any pending migrations
        try:
            migration_result = self.sql_manager.run_migrations(conn)
            result['migrations'] = migration_result

            if migration_result['errors']:
                self.logger.warning(f"Some migrations had errors: {migration_result['errors']}")
            else:
                self.logger.info(f"Migrations completed successfully")

        except Exception as e:
            self.logger.error(f"Migration process failed: {e}")
            result['migration_error'] = str(e)

        return result
    
    def disconnect(self):
        """Disconnect from DuckDB database."""
        # Don't actually close - let connection manager handle it
        self.logger.debug("Disconnect called - managed by connection manager")

    @classmethod
    def force_disconnect_all(cls):
        """Force disconnect all DuckDB connections (emergency use)."""
        DuckDBConnectionManager.reset_instance()

        import gc
        import duckdb

        # Force garbage collection to clean up any orphaned connections
        gc.collect()

        # Try to close any remaining connections
        try:
            duckdb.close()
        except:
            pass
    
    def recreate_business_view(self):
        """Recreate business view after data ingestion."""
        conn = self.connect()
        try:
            self.sql_manager.recreate_views(conn)
            self.logger.info("Business view recreated successfully")
            return True
        except Exception as e:
            self.logger.warning(f"Could not recreate business view: {e}")
            return False
    
    def ingest_csv_to_staging(self, csv_file_path: str, source_file_hash: str = None) -> Dict[str, Any]:
        """Ingest CSV file into staging layer with raw data."""
        conn = self.connect()
        
        try:
            # Calculate file hash if not provided
            if not source_file_hash:
                import hashlib
                with open(csv_file_path, 'rb') as f:
                    source_file_hash = hashlib.md5(f.read()).hexdigest()
            
            # Check if file already ingested
            existing = conn.execute(f"""
                SELECT COUNT(*) FROM {self.staging_table} 
                WHERE source_file = ? AND source_file_hash = ?
            """, [csv_file_path, source_file_hash]).fetchone()[0]
            
            if existing > 0:
                self.logger.info(f"File {csv_file_path} already ingested with same hash")
                return {'status': 'skipped', 'reason': 'already_exists', 'records': 0}
            
            # Use DuckDB's CSV reader to insert directly into staging
            insert_query = f"""
                INSERT INTO {self.staging_table} 
                (source_file, source_file_hash, boekings_datum, rekening_nr_self, rekening_nr, 
                 naam_rekening, adres, postcode, plaats, valuta_rekening, saldo_voor_mutatie, 
                 valuta_mutatie, bedrag, journaal_datum, valuta_datum, transactie_code, 
                 transactie_afk, transactie_volgnr, betalingskenmerk, omschrijving, 
                 afschriftnr, business_key)
                SELECT 
                    ? as source_file,
                    ? as source_file_hash,
                    column00, column01, column02, column03, column04, column05, column06,
                    column07, column08, column09, column10, column11, column12, column13,
                    column14, column15, column16, column17, column18,
                    concat(column00, '|', column10, '|', coalesce(column17, ''), '|', column15) as business_key
                FROM read_csv_auto(?)
            """
            
            conn.execute(insert_query, [csv_file_path, source_file_hash, csv_file_path])
            
            # Get count of inserted records
            record_count = conn.execute(f"""
                SELECT COUNT(*) FROM {self.staging_table} 
                WHERE source_file = ? AND source_file_hash = ?
            """, [csv_file_path, source_file_hash]).fetchone()[0]
            
            self.logger.info(f"Ingested {record_count} records from {csv_file_path} into staging")
            
            return {
                'status': 'success',
                'records': record_count,
                'source_file': csv_file_path,
                'source_file_hash': source_file_hash
            }
            
        except Exception as e:
            self.logger.error(f"Failed to ingest {csv_file_path}: {e}")
            raise
    
    def process_staging_to_integration(self, batch_size: int = 1000) -> Dict[str, Any]:
        """Process staging records into integration layer with deduplication."""
        conn = self.connect()
        
        try:
            conn.execute("BEGIN TRANSACTION")
            
            # Get unprocessed staging records
            staging_records = conn.execute(f"""
                SELECT * FROM {self.staging_table} 
                WHERE is_processed = FALSE AND has_errors = FALSE
                ORDER BY loaded_at
                LIMIT {batch_size}
            """).df()
            
            if staging_records.empty:
                self.logger.info("No unprocessed staging records found")
                return {'status': 'no_data', 'processed': 0, 'errors': 0, 'duplicates': 0}
            
            processed_count = 0
            error_count = 0
            duplicate_count = 0
            
            for _, row in staging_records.iterrows():
                try:
                    # Data quality checks and transformations
                    cleaned_record = self._clean_staging_record(row)
                    
                    # Check for existing record with same business key
                    existing = conn.execute(f"""
                        SELECT id, record_hash FROM {self.integration_table}
                        WHERE business_key = ? AND is_current = TRUE
                    """, [row['business_key']]).fetchone()
                    
                    if existing:
                        # Check if record has changed
                        current_hash = self._calculate_record_hash(cleaned_record)
                        if existing[1] == current_hash:
                            # Duplicate - mark as processed but don't insert
                            duplicate_count += 1
                        else:
                            # Update - mark old as not current, insert new
                            conn.execute(f"""
                                UPDATE {self.integration_table} 
                                SET is_current = FALSE, last_updated_at = CURRENT_TIMESTAMP
                                WHERE id = ?
                            """, [existing[0]])
                            
                            self._insert_integration_record(conn, cleaned_record, row['load_id'], row['source_file'])
                            processed_count += 1
                    else:
                        # New record
                        self._insert_integration_record(conn, cleaned_record, row['load_id'], row['source_file'])
                        processed_count += 1
                    
                    # Mark staging record as processed
                    conn.execute(f"""
                        UPDATE {self.staging_table} 
                        SET is_processed = TRUE 
                        WHERE load_id = ?
                    """, [row['load_id']])
                    
                except Exception as e:
                    error_count += 1
                    error_msg = str(e)
                    self.logger.warning(f"Error processing staging record {row['load_id']}: {error_msg}")
                    
                    # Mark staging record with error
                    conn.execute(f"""
                        UPDATE {self.staging_table} 
                        SET has_errors = TRUE, error_messages = ?
                        WHERE load_id = ?
                    """, [error_msg, row['load_id']])
            
            conn.execute("COMMIT")
            
            result = {
                'status': 'success',
                'processed': processed_count,
                'errors': error_count,
                'duplicates': duplicate_count,
                'total_records': len(staging_records)
            }
            
            self.logger.info(f"Processed staging batch: {result}")
            return result
            
        except Exception as e:
            conn.execute("ROLLBACK")
            self.logger.error(f"Failed to process staging to integration: {e}")
            raise
    
    def _clean_staging_record(self, row) -> Dict[str, Any]:
        """Clean and validate staging record data."""
        cleaned = {}
        
        # Date parsing with error handling
        try:
            cleaned['boekings_datum'] = pd.to_datetime(row['boekings_datum']).date()
            cleaned['journaal_datum'] = pd.to_datetime(row['journaal_datum']).date() if row['journaal_datum'] else None
            cleaned['valuta_datum'] = pd.to_datetime(row['valuta_datum']).date() if row['valuta_datum'] else None
        except:
            raise ValueError(f"Invalid date format in record: {row['boekings_datum']}")
        
        # Numeric parsing
        try:
            cleaned['bedrag'] = float(row['bedrag']) if row['bedrag'] else 0.0
            cleaned['saldo_voor_mutatie'] = float(row['saldo_voor_mutatie']) if row['saldo_voor_mutatie'] else None
            cleaned['transactie_volgnr'] = int(row['transactie_volgnr']) if row['transactie_volgnr'] else None
            cleaned['transactie_code'] = int(row['transactie_code']) if row['transactie_code'] else None
            cleaned['afschriftnr'] = int(row['afschriftnr']) if row['afschriftnr'] else None
        except:
            raise ValueError(f"Invalid numeric format in record: {row['bedrag']}")
        
        # String fields
        cleaned['rekening_nr_self'] = row['rekening_nr_self']
        cleaned['rekening_nr'] = row['rekening_nr'] if row['rekening_nr'] else None
        cleaned['naam_rekening'] = row['naam_rekening'] if row['naam_rekening'] else None
        cleaned['adres'] = row['adres'] if row['adres'] else None
        cleaned['postcode'] = row['postcode'] if row['postcode'] else None
        cleaned['plaats'] = row['plaats'] if row['plaats'] else None
        cleaned['valuta_rekening'] = row['valuta_rekening']
        cleaned['valuta_mutatie'] = row['valuta_mutatie']
        cleaned['transactie_afk'] = row['transactie_afk'] if row['transactie_afk'] else None
        cleaned['betalingskenmerk'] = row['betalingskenmerk'] if row['betalingskenmerk'] else None
        cleaned['omschrijving'] = row['omschrijving'] if row['omschrijving'] else None
        # categorie_asn removed from schema
        cleaned['categorie_asn'] = None
        
        # Business key
        cleaned['business_key'] = row['business_key']
        
        # Data quality score calculation
        quality_score = self._calculate_data_quality_score(cleaned)
        cleaned['data_quality_score'] = quality_score
        cleaned['validation_status'] = 'validated' if quality_score > 0.8 else 'warning'
        
        return cleaned
    
    def _calculate_data_quality_score(self, record: Dict[str, Any]) -> float:
        """Calculate data quality score for a record."""
        score = 1.0
        
        # Required fields check
        if not record.get('boekings_datum'):
            score -= 0.3
        if not record.get('bedrag') or record.get('bedrag') == 0:
            score -= 0.3
        if not record.get('rekening_nr_self'):
            score -= 0.2
        
        # Optional but valuable fields
        if not record.get('omschrijving'):
            score -= 0.1
        if not record.get('naam_rekening'):
            score -= 0.05
        
        return max(0.0, min(1.0, score))
    
    def _calculate_record_hash(self, record: Dict[str, Any]) -> str:
        """Calculate hash for record to detect changes."""
        import hashlib
        
        # Create hash from key fields
        hash_fields = [
            str(record.get('boekings_datum', '')),
            str(record.get('bedrag', '')),
            str(record.get('omschrijving', '')),
            str(record.get('naam_rekening', '')),
            str(record.get('rekening_nr', ''))
        ]
        
        hash_string = '|'.join(hash_fields)
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    def _insert_integration_record(self, conn, record: Dict[str, Any], load_id: str, source_file: str):
        """Insert record into integration table."""
        record_hash = self._calculate_record_hash(record)
        
        conn.execute(f"""
            INSERT INTO {self.integration_table}
            (source_load_id, source_file, boekings_datum, rekening_nr_self, rekening_nr,
             naam_rekening, adres, postcode, plaats, valuta_rekening, saldo_voor_mutatie,
             valuta_mutatie, bedrag, journaal_datum, valuta_datum, transactie_code,
             transactie_afk, transactie_volgnr, betalingskenmerk, omschrijving,
             afschriftnr, categorie_asn, business_key, record_hash, data_quality_score,
             validation_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            load_id, source_file, record['boekings_datum'], record['rekening_nr_self'],
            record['rekening_nr'], record['naam_rekening'], record['adres'], record['postcode'],
            record['plaats'], record['valuta_rekening'], record['saldo_voor_mutatie'],
            record['valuta_mutatie'], record['bedrag'], record['journaal_datum'],
            record['valuta_datum'], record['transactie_code'], record['transactie_afk'],
            record['transactie_volgnr'], record['betalingskenmerk'], record['omschrijving'],
            record['afschriftnr'], record['categorie_asn'], record['business_key'],
            record_hash, record['data_quality_score'], record['validation_status']
        ])
    
    def store_transactions(self, transactions: List[StandardTransaction], 
                         category_results: List[CategoryResult] = None,
                         source_file: str = None) -> int:
        """Store processed transactions directly into integration layer (legacy compatibility)."""
        if not transactions:
            return 0
        
        conn = self.connect()
        
        try:
            conn.execute("BEGIN TRANSACTION")
            inserted_count = 0
            
            for i, tx in enumerate(transactions):
                cat_result = category_results[i] if category_results and i < len(category_results) else None
                
                # Create business key
                business_key = f"{tx.booking_date.date()}|{tx.amount}|{tx.description or ''}|{i+1}"
                
                # Check for existing record
                existing = conn.execute(f"""
                    SELECT id FROM {self.integration_table}
                    WHERE business_key = ? AND is_current = TRUE
                """, [business_key]).fetchone()
                
                if not existing:
                    # Create record hash
                    record_data = {
                        'boekings_datum': tx.booking_date.date(),
                        'bedrag': float(tx.amount),
                        'omschrijving': tx.description,
                        'naam_rekening': tx.counterparty_name,
                        'rekening_nr': tx.counterparty_account
                    }
                    record_hash = self._calculate_record_hash(record_data)
                    
                    conn.execute(f"""
                        INSERT INTO {self.integration_table}
                        (source_file, boekings_datum, rekening_nr_self, rekening_nr, naam_rekening,
                         adres, postcode, plaats, valuta_rekening, saldo_voor_mutatie, valuta_mutatie,
                         bedrag, journaal_datum, valuta_datum, transactie_code, transactie_afk,
                         transactie_volgnr, betalingskenmerk, omschrijving, afschriftnr, categorie_asn,
                         category, confidence, vat_deductible, vat_rate, business_key, record_hash,
                         data_quality_score, validation_status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, [
                        source_file, tx.booking_date.date(), 'NL97ASNB8831419706', tx.counterparty_account,
                        tx.counterparty_name, None, None, None, tx.currency,
                        tx.balance_after - tx.amount if tx.balance_after else None, tx.currency,
                        float(tx.amount), tx.booking_date.date(), tx.booking_date.date(), 9999, 'CLI',
                        i + 1, tx.reference, tx.description, 1, None,
                        cat_result.category if cat_result else None,
                        float(cat_result.confidence) if cat_result else None,
                        cat_result.vat_deductible if cat_result else False,
                        float(cat_result.vat_rate) if cat_result else 0.0,
                        business_key, record_hash, 0.95, 'validated'
                    ])
                    inserted_count += 1
            
            conn.execute("COMMIT")
            
            self.logger.info(f"Stored {inserted_count} new transactions in integration layer (skipped {len(transactions) - inserted_count} duplicates)")
            return inserted_count
            
        except Exception as e:
            conn.execute("ROLLBACK")
            self.logger.error(f"Failed to store transactions: {e}")
            raise
    
    def run_full_pipeline(self, csv_file_path: str) -> Dict[str, Any]:
        """Run complete ingestion pipeline: CSV -> Staging -> Integration."""
        self.logger.info(f"Starting full pipeline for {csv_file_path}")

        # Ensure schema is initialized
        try:
            self._initialize_schema()
        except Exception as e:
            self.logger.warning(f"Schema initialization had issues, continuing anyway: {e}")

        # Step 1: Ingest to staging
        staging_result = self.ingest_csv_to_staging(csv_file_path)
        
        if staging_result['status'] == 'skipped':
            return staging_result
        
        # Step 2: Process to integration
        integration_result = self.process_staging_to_integration()

        # Step 3: Try to recreate business view with full functionality
        view_recreated = False
        if integration_result.get('processed', 0) > 0:
            view_recreated = self.recreate_business_view()

        # Combine results
        result = {
            'status': 'success',
            'pipeline_steps': {
                'staging': staging_result,
                'integration': integration_result
            },
            'total_processed': integration_result.get('processed', 0),
            'total_errors': integration_result.get('errors', 0),
            'total_duplicates': integration_result.get('duplicates', 0),
            'business_view_recreated': view_recreated
        }

        self.logger.info(f"Pipeline completed: {result}")
        return result
    
    def query_transactions(self, query: str = None, layer: str = 'business', **filters) -> pd.DataFrame:
        """Query transactions with optional filters from different layers."""
        conn = self.connect()
        
        if query:
            # Execute custom SQL query
            return conn.execute(query).df()
        
        # Choose table/view based on layer
        if layer == 'staging':
            table_name = self.staging_table
            date_field = "boekings_datum"  # varchar in staging
        elif layer == 'integration':
            table_name = self.integration_table
            date_field = "boekings_datum"
        else:  # business layer
            table_name = self.business_view
            date_field = "boekings_datum"
        
        # Build query from filters
        base_query = f"SELECT * FROM {table_name} WHERE 1=1"
        params = []
        
        # Add layer-specific filters
        if layer == 'integration':
            base_query += " AND is_current = TRUE"
        
        if 'start_date' in filters:
            if layer == 'staging':
                base_query += f" AND {date_field} >= ?"
            else:
                base_query += f" AND {date_field} >= ?"
            params.append(filters['start_date'])
        
        if 'end_date' in filters:
            base_query += f" AND {date_field} <= ?"
            params.append(filters['end_date'])
        
        if 'category' in filters and layer != 'staging':
            if layer == 'business':
                base_query += " AND categorie = ?"
            else:
                base_query += " AND category = ?"
            params.append(filters['category'])
        
        if 'vat_deductible' in filters and layer != 'staging':
            base_query += " AND vat_deductible = ?"
            params.append(filters['vat_deductible'])
        
        if 'source_file' in filters:
            base_query += " AND source_file = ?"
            params.append(filters['source_file'])
        
        if 'data_quality_min' in filters and layer == 'integration':
            base_query += " AND data_quality_score >= ?"
            params.append(filters['data_quality_min'])
        
        # Order by date
        if layer == 'staging':
            base_query += " ORDER BY loaded_at DESC"
        else:
            base_query += f" ORDER BY {date_field} DESC"
        
        if 'limit' in filters:
            base_query += f" LIMIT {filters['limit']}"
        
        return conn.execute(base_query, params).df()
    
    def get_category_summary(self, year: int = None, quarter: int = None) -> pd.DataFrame:
        """Get transaction summary by category."""
        conn = self.connect()
        
        query = """
            SELECT 
                categorie,
                COUNT(*) as transaction_count,
                SUM(bedrag) as total_amount,
                SUM(CASE WHEN vat_deductible THEN ABS(bedrag) ELSE 0 END) as vat_deductible_amount,
                SUM(CASE WHEN vat_deductible THEN ABS(bedrag_btw) ELSE 0 END) as total_vat
            FROM vw_asn_transactie
            WHERE 1=1
        """
        
        params = []
        if year:
            query += " AND date_part('year', boekings_datum) = ?"
            params.append(year)
        
        if quarter:
            query += " AND kwartaal = ?"
            params.append(quarter)
        
        query += """
            GROUP BY categorie
            ORDER BY total_amount DESC
        """
        
        return conn.execute(query, params).df()
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get comprehensive database statistics across all layers."""
        conn = self.connect()
        
        stats = {}
        
        # Staging layer stats
        staging_stats = conn.execute(f"""
            SELECT 
                COUNT(*) as total_records,
                COUNT(DISTINCT source_file) as unique_files,
                SUM(CASE WHEN is_processed THEN 1 ELSE 0 END) as processed_records,
                SUM(CASE WHEN has_errors THEN 1 ELSE 0 END) as error_records,
                MIN(loaded_at) as earliest_load,
                MAX(loaded_at) as latest_load
            FROM {self.staging_table}
        """).fetchone()
        
        stats['staging_layer'] = {
            'total_records': staging_stats[0],
            'unique_files': staging_stats[1],
            'processed_records': staging_stats[2],
            'error_records': staging_stats[3],
            'earliest_load': staging_stats[4],
            'latest_load': staging_stats[5]
        }
        
        # Integration layer stats
        integration_stats = conn.execute(f"""
            SELECT 
                COUNT(*) as total_records,
                COUNT(CASE WHEN is_current THEN 1 END) as current_records,
                COUNT(DISTINCT source_file) as unique_sources,
                AVG(data_quality_score) as avg_quality_score,
                MIN(boekings_datum) as earliest_transaction,
                MAX(boekings_datum) as latest_transaction
            FROM {self.integration_table}
        """).fetchone()
        
        stats['integration_layer'] = {
            'total_records': integration_stats[0],
            'current_records': integration_stats[1],
            'unique_sources': integration_stats[2],
            'avg_quality_score': float(integration_stats[3] or 0),
            'earliest_transaction': integration_stats[4],
            'latest_transaction': integration_stats[5]
        }
        
        # Business view stats (using the view)
        business_stats = conn.execute(f"""
            SELECT 
                COUNT(*) as total_transactions,
                SUM(CASE WHEN vat_deductible AND bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as deductible_expenses,
                SUM(CASE WHEN vat_deductible AND bedrag < 0 THEN ABS(bedrag_btw) ELSE 0 END) as potential_vat_reclaim,
                COUNT(DISTINCT categorie) as unique_categories
            FROM {self.business_view}
        """).fetchone()
        
        stats['business_layer'] = {
            'total_transactions': business_stats[0],
            'deductible_expenses': float(business_stats[1] or 0),
            'potential_vat_reclaim': float(business_stats[2] or 0),
            'unique_categories': business_stats[3]
        }
        
        # Data quality distribution
        quality_dist = conn.execute(f"""
            SELECT 
                validation_status,
                COUNT(*) as count,
                AVG(data_quality_score) as avg_score
            FROM {self.integration_table}
            WHERE is_current = TRUE
            GROUP BY validation_status
        """).df()
        stats['data_quality'] = quality_dist.to_dict('records')
        
        # Categories
        categories = conn.execute(f"""
            SELECT categorie, COUNT(*) as count 
            FROM {self.business_view}
            GROUP BY categorie 
            ORDER BY count DESC
        """).df()
        stats['categories'] = categories.to_dict('records')
        
        return stats
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline processing status."""
        conn = self.connect()
        
        # Staging processing status
        staging_status = conn.execute(f"""
            SELECT 
                COUNT(CASE WHEN is_processed = FALSE AND has_errors = FALSE THEN 1 END) as pending,
                COUNT(CASE WHEN is_processed = TRUE THEN 1 END) as processed,
                COUNT(CASE WHEN has_errors = TRUE THEN 1 END) as errors,
                MAX(loaded_at) as last_load
            FROM {self.staging_table}
        """).fetchone()
        
        return {
            'staging': {
                'pending_records': staging_status[0],
                'processed_records': staging_status[1],
                'error_records': staging_status[2],
                'last_load': staging_status[3]
            },
            'needs_processing': staging_status[0] > 0
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        # Don't disconnect - connection is managed globally
        pass

    # Review Queue Management Methods
    def create_review_views(self):
        """Create SQL views for transaction review management."""
        conn = self.connect()
        try:
            self.sql_manager.create_views(conn)
            self.logger.info("Review views created successfully")
        except Exception as e:
            self.logger.error(f"Failed to create review views: {e}")
            raise

    def get_review_queue(self, status: str = None, priority: int = None,
                        risk_level: str = None, limit: int = 100) -> pd.DataFrame:
        """Get transactions in review queue with optional filters."""
        conn = self.connect()

        try:
            query = "SELECT * FROM vw_review_queue WHERE 1=1"
            params = []

            if status:
                query += " AND review_status = ?"
                params.append(status)

            if priority:
                query += " AND review_priority = ?"
                params.append(priority)

            if risk_level:
                query += " AND risk_level = ?"
                params.append(risk_level)

            query += f" LIMIT {limit}"

            result = conn.execute(query, params).df()
            print(f"DEBUG: Main query result type: {type(result)}, is_none: {result is None}")
            return result if result is not None else pd.DataFrame()

        except Exception as e:
            # Fallback to direct table query if view doesn't exist
            print(f"Warning: vw_review_queue view not found, using fallback query: {e}")

            query = f"""
            SELECT
                id, boekings_datum, naam_rekening, omschrijving, bedrag,
                category, confidence, vat_deductible, vat_rate,
                review_status, review_priority, review_flags,
                reviewed_by, reviewed_at, review_notes,
                CASE
                    WHEN ABS(bedrag) > 5000 THEN 'HIGH'
                    WHEN confidence < 0.7 THEN 'MEDIUM'
                    ELSE 'LOW'
                END as risk_level
            FROM {self.integration_table}
            WHERE is_current = TRUE
                AND review_status = COALESCE(?, review_status)
            ORDER BY review_priority ASC, ABS(bedrag) DESC
            LIMIT {limit}
            """

            params = [status] if status else [None]
            result = conn.execute(query, params).df()
            print(f"DEBUG: Fallback query result type: {type(result)}, is_none: {result is None}")
            return result if result is not None else pd.DataFrame()

    def flag_transaction_for_review(self, transaction_id: int, priority: int = 2,
                                  flags: List[str] = None, reason: str = None):
        """Flag a transaction for manual review."""
        conn = self.connect()

        flags_json = str(flags) if flags else None
        review_notes = reason or "Flagged for manual review"

        conn.execute(f"""
            UPDATE {self.integration_table}
            SET review_status = 'flagged',
                review_priority = ?,
                review_flags = ?,
                review_notes = ?
            WHERE id = ? AND is_current = TRUE
        """, [priority, flags_json, review_notes, transaction_id])

        self.logger.info(f"Transaction {transaction_id} flagged for review with priority {priority}")

    def update_review_status(self, transaction_id: int, status: str,
                           reviewed_by: str, notes: str = None):
        """Update the review status of a transaction."""
        conn = self.connect()

        conn.execute(f"""
            UPDATE {self.integration_table}
            SET review_status = ?,
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                review_notes = COALESCE(?, review_notes)
            WHERE id = ? AND is_current = TRUE
        """, [status, reviewed_by, notes, transaction_id])

        self.logger.info(f"Transaction {transaction_id} review status updated to {status} by {reviewed_by}")

    def apply_tax_override(self, transaction_id: int, tax_amount: float,
                          tax_rate: float = None, reason: str = None,
                          reviewed_by: str = None):
        """Apply manual tax override to a transaction."""
        conn = self.connect()

        conn.execute(f"""
            UPDATE {self.integration_table}
            SET tax_override_amount = ?,
                tax_override_rate = ?,
                tax_override_reason = ?,
                review_status = 'approved',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND is_current = TRUE
        """, [tax_amount, tax_rate, reason, reviewed_by, transaction_id])

        self.logger.info(f"Tax override applied to transaction {transaction_id}: {tax_amount}")

    def bulk_approve_transactions(self, transaction_ids: List[int], reviewed_by: str,
                                notes: str = "Bulk approval"):
        """Bulk approve multiple transactions."""
        conn = self.connect()

        conn.execute("BEGIN TRANSACTION")
        try:
            for tx_id in transaction_ids:
                conn.execute(f"""
                    UPDATE {self.integration_table}
                    SET review_status = 'approved',
                        reviewed_by = ?,
                        reviewed_at = CURRENT_TIMESTAMP,
                        review_notes = ?
                    WHERE id = ? AND is_current = TRUE
                """, [reviewed_by, notes, tx_id])

            conn.execute("COMMIT")
            self.logger.info(f"Bulk approved {len(transaction_ids)} transactions by {reviewed_by}")

        except Exception as e:
            conn.execute("ROLLBACK")
            self.logger.error(f"Bulk approval failed: {e}")
            raise

    def get_review_statistics(self) -> Dict[str, Any]:
        """Get comprehensive review queue statistics."""
        conn = self.connect()

        # Basic review stats
        stats_df = conn.execute("SELECT * FROM vw_review_stats").df()

        # Additional metrics
        metrics = conn.execute(f"""
            SELECT
                COUNT(CASE WHEN review_status = 'flagged' AND review_priority <= 2 THEN 1 END) as urgent_reviews,
                COUNT(CASE WHEN tax_override_amount IS NOT NULL THEN 1 END) as tax_overrides,
                AVG(DATE_DIFF('day', first_seen_at, COALESCE(reviewed_at, CURRENT_TIMESTAMP))) as avg_review_time_days,
                COUNT(CASE WHEN review_flags IS NOT NULL THEN 1 END) as total_flagged
            FROM {self.integration_table}
            WHERE is_current = TRUE
        """).fetchone()

        return {
            'status_breakdown': stats_df.to_dict('records'),
            'urgent_reviews': metrics[0],
            'tax_overrides_count': metrics[1],
            'avg_review_time_days': float(metrics[2] or 0),
            'total_flagged': metrics[3]
        }