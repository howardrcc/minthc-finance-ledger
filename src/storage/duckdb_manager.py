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


class DuckDBManager:
    """Manages DuckDB database operations for transaction storage."""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        
        # Use provided path or get from config
        self.db_path = db_path or self.config.get_database_path()
        self.connection = None
        
        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def connect(self):
        """Connect to DuckDB database."""
        if self.connection is None:
            self.connection = duckdb.connect(str(self.db_path))
            self.logger.info(f"Connected to DuckDB: {self.db_path}")
            
            # Initialize schema if needed
            self._initialize_schema()
        
        return self.connection
    
    def disconnect(self):
        """Disconnect from DuckDB database."""
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            self.logger.info("Disconnected from DuckDB")
    
    def _initialize_schema(self):
        """Initialize database schema if it doesn't exist."""
        conn = self.connect()
        
        # Create transactions table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS asn_transactie (
                id INTEGER PRIMARY KEY,
                boekings_datum DATE NOT NULL,
                rekening_nr_self VARCHAR NOT NULL,
                rekening_nr VARCHAR,
                naam_rekening VARCHAR,
                adres VARCHAR,
                postcode VARCHAR,
                plaats VARCHAR,
                valuta_rekening VARCHAR NOT NULL,
                saldo_voor_mutatie DECIMAL(12,2),
                valuta_mutatie VARCHAR NOT NULL,
                bedrag DECIMAL(12,2) NOT NULL,
                journaal_datum DATE,
                valuta_datum DATE,
                transactie_code INTEGER,
                transactie_afk VARCHAR,
                transactie_volgnr INTEGER,
                betalingskenmerk VARCHAR,
                omschrijving TEXT,
                afschriftnr INTEGER,
                categorie_asn VARCHAR,
                
                -- New fields for processed data
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                category VARCHAR,
                confidence DECIMAL(4,3),
                vat_deductible BOOLEAN DEFAULT FALSE,
                vat_rate DECIMAL(4,3),
                source_file VARCHAR,
                
                -- Unique constraint to prevent duplicates
                UNIQUE(boekings_datum, bedrag, omschrijving, transactie_volgnr)
            )
        """)
        
        # Create the legacy view for compatibility
        conn.execute("""
            CREATE OR REPLACE VIEW vw_asn_transactie AS 
            SELECT
                CASE 
                    WHEN category IS NOT NULL THEN category
                    WHEN omschrijving LIKE '%Kosten gebruik%' AND naam_rekening IS NULL THEN 'bankkosten'
                    WHEN naam_rekening = 'Belastingdienst' THEN 'belasting'
                    WHEN naam_rekening LIKE '%RANDSTAD%' THEN 'inkomsten'
                    WHEN naam_rekening LIKE '%Amazon%' OR naam_rekening LIKE '%AMZN%' THEN 'kantoorkosten'
                    WHEN naam_rekening LIKE '%SHELL%' THEN 'autokosten'
                    ELSE 'overig/prive/uitzoeken'
                END as categorie,
                
                CASE WHEN bedrag < 0 THEN 'uitgaven' ELSE 'inkomsten' END as transactie_type,
                boekings_datum,
                omschrijving,
                bedrag,
                bedrag / 1.21 as bedrag_ex_btw,
                (bedrag / 1.21) * 0.21 as bedrag_btw,
                naam_rekening,
                rekening_nr,
                EXTRACT(quarter FROM boekings_datum) as kwartaal,
                betalingskenmerk,
                categorie_asn,
                confidence,
                vat_deductible,
                processed_at
                
            FROM asn_transactie
            WHERE bedrag != 0
            ORDER BY boekings_datum DESC
        """)
        
        # Create indexes for performance
        conn.execute("CREATE INDEX IF NOT EXISTS idx_booking_date ON asn_transactie(boekings_datum)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON asn_transactie(category)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_amount ON asn_transactie(bedrag)")
        
        self.logger.info("Database schema initialized")
    
    def store_transactions(self, transactions: List[StandardTransaction], 
                         category_results: List[CategoryResult] = None,
                         source_file: str = None) -> int:
        """Store processed transactions in the database."""
        if not transactions:
            return 0
        
        conn = self.connect()
        
        # Prepare data for insertion
        records = []
        for i, tx in enumerate(transactions):
            cat_result = category_results[i] if category_results and i < len(category_results) else None
            
            record = {
                'boekings_datum': tx.booking_date.date(),
                'rekening_nr_self': 'NL97ASNB8831419706',  # Default ASN account
                'rekening_nr': tx.counterparty_account,
                'naam_rekening': tx.counterparty_name,
                'adres': None,
                'postcode': None,
                'plaats': None,
                'valuta_rekening': tx.currency,
                'saldo_voor_mutatie': tx.balance_after - tx.amount if tx.balance_after else None,
                'valuta_mutatie': tx.currency,
                'bedrag': float(tx.amount),
                'journaal_datum': tx.booking_date.date(),
                'valuta_datum': tx.booking_date.date(),
                'transactie_code': 9999,  # Default code
                'transactie_afk': 'CLI',
                'transactie_volgnr': i + 1,
                'betalingskenmerk': tx.reference,
                'omschrijving': tx.description,
                'afschriftnr': 1,
                'categorie_asn': None,
                'processed_at': datetime.now(),
                'category': cat_result.category if cat_result else None,
                'confidence': float(cat_result.confidence) if cat_result else None,
                'vat_deductible': cat_result.vat_deductible if cat_result else False,
                'vat_rate': float(cat_result.vat_rate) if cat_result else 0.0,
                'source_file': source_file
            }
            records.append(record)
        
        # Convert to DataFrame for easier insertion
        df = pd.DataFrame(records)
        
        # Insert with conflict handling (INSERT OR IGNORE equivalent)
        try:
            # Use DuckDB's INSERT OR IGNORE equivalent
            conn.execute("BEGIN TRANSACTION")
            
            inserted_count = 0
            for _, row in df.iterrows():
                try:
                    conn.execute("""
                        INSERT INTO asn_transactie 
                        (boekings_datum, rekening_nr_self, rekening_nr, naam_rekening, adres, postcode, 
                         plaats, valuta_rekening, saldo_voor_mutatie, valuta_mutatie, bedrag, 
                         journaal_datum, valuta_datum, transactie_code, transactie_afk, transactie_volgnr,
                         betalingskenmerk, omschrijving, afschriftnr, categorie_asn, processed_at,
                         category, confidence, vat_deductible, vat_rate, source_file)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, tuple(row))
                    inserted_count += 1
                except duckdb.ConstraintException:
                    # Skip duplicate transactions
                    self.logger.debug(f"Skipped duplicate transaction: {row['omschrijving'][:50]}")
                    continue
            
            conn.execute("COMMIT")
            
            self.logger.info(f"Stored {inserted_count} new transactions (skipped {len(records) - inserted_count} duplicates)")
            return inserted_count
            
        except Exception as e:
            conn.execute("ROLLBACK")
            self.logger.error(f"Failed to store transactions: {e}")
            raise
    
    def query_transactions(self, query: str = None, **filters) -> pd.DataFrame:
        """Query transactions with optional filters."""
        conn = self.connect()
        
        if query:
            # Execute custom SQL query
            return conn.execute(query).df()
        
        # Build query from filters
        base_query = "SELECT * FROM vw_asn_transactie WHERE 1=1"
        params = []
        
        if 'start_date' in filters:
            base_query += " AND boekings_datum >= ?"
            params.append(filters['start_date'])
        
        if 'end_date' in filters:
            base_query += " AND boekings_datum <= ?"
            params.append(filters['end_date'])
        
        if 'category' in filters:
            base_query += " AND categorie = ?"
            params.append(filters['category'])
        
        if 'vat_deductible' in filters:
            base_query += " AND vat_deductible = ?"
            params.append(filters['vat_deductible'])
        
        base_query += " ORDER BY boekings_datum DESC"
        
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
            query += " AND EXTRACT(year FROM boekings_datum) = ?"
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
        """Get database statistics."""
        conn = self.connect()
        
        stats = {}
        
        # Transaction count
        stats['total_transactions'] = conn.execute("SELECT COUNT(*) FROM asn_transactie").fetchone()[0]
        
        # Date range
        date_range = conn.execute("""
            SELECT MIN(boekings_datum) as earliest, MAX(boekings_datum) as latest 
            FROM asn_transactie
        """).fetchone()
        stats['date_range'] = {'earliest': date_range[0], 'latest': date_range[1]}
        
        # Categories
        categories = conn.execute("""
            SELECT category, COUNT(*) as count 
            FROM asn_transactie 
            WHERE category IS NOT NULL 
            GROUP BY category 
            ORDER BY count DESC
        """).df()
        stats['categories'] = categories.to_dict('records')
        
        # VAT summary
        vat_summary = conn.execute("""
            SELECT 
                SUM(CASE WHEN vat_deductible AND bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as deductible_expenses,
                SUM(CASE WHEN vat_deductible AND bedrag < 0 THEN ABS(bedrag) * vat_rate ELSE 0 END) as potential_vat_reclaim
            FROM asn_transactie
        """).fetchone()
        stats['vat_summary'] = {
            'deductible_expenses': float(vat_summary[0] or 0),
            'potential_vat_reclaim': float(vat_summary[1] or 0)
        }
        
        return stats
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()