"""
CLI commands for the finance ledger system.
"""
import sys
import argparse
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_config, setup_logging
from ingestion import TransactionIngestionManager, ASNParser, TransactionValidator
from categorization import RulesEngine
from storage import DuckDBManager


class FinanceCLI:
    """Main CLI application for the finance ledger system."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = setup_logging()
        
        # Initialize components
        self.ingestion_manager = TransactionIngestionManager()
        self.validator = TransactionValidator()
        self.categorizer = RulesEngine()
        
        # Register parsers based on config
        if self.config.is_parser_enabled('asn'):
            self.ingestion_manager.register_parser(ASNParser())
    
    def create_parser(self) -> argparse.ArgumentParser:
        """Create the main argument parser."""
        parser = argparse.ArgumentParser(
            prog='finance-ledger',
            description='Professional Finance Ledger System with Data Lakehouse Architecture',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Data Pipeline Operations (Recommended)
  finance-ledger pipeline data/transactions.csv --full
  finance-ledger pipeline --status
  finance-ledger pipeline --process
  
  # Legacy Processing (bypasses staging)
  finance-ledger process data/transactions.csv --store-db
  
  # Database Operations
  finance-ledger database --stats
  finance-ledger database --categories --year 2024
  finance-ledger database --query "SELECT * FROM vw_asn_transactie LIMIT 10"
  
  # System Management
  finance-ledger status
  finance-ledger schedule --daily
            """
        )
        
        parser.add_argument(
            '--config',
            help='Path to configuration file',
            type=Path
        )
        
        parser.add_argument(
            '--log-level',
            choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
            help='Set logging level'
        )
        
        parser.add_argument(
            '--quiet', '-q',
            action='store_true',
            help='Suppress output except errors'
        )
        
        parser.add_argument(
            '--verbose', '-v',
            action='count',
            default=0,
            help='Increase verbosity (use -v, -vv, -vvv)'
        )
        
        # Create subparsers
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Process command
        self._add_process_command(subparsers)
        
        # Status command
        self._add_status_command(subparsers)
        
        # Report command
        self._add_report_command(subparsers)
        
        # Validate command
        self._add_validate_command(subparsers)
        
        # Schedule command
        self._add_schedule_command(subparsers)
        
        # Config command
        self._add_config_command(subparsers)
        
        # Database command
        self._add_database_command(subparsers)
        
        # Pipeline command
        self._add_pipeline_command(subparsers)
        
        return parser
    
    def _add_process_command(self, subparsers):
        """Add the process command."""
        process_parser = subparsers.add_parser(
            'process',
            help='Process transaction files',
            description='Ingest, validate, and categorize transaction data'
        )
        
        process_parser.add_argument(
            'input',
            help='Input file or directory to process',
            type=Path
        )
        
        process_parser.add_argument(
            '--bank',
            choices=['asn', 'ing', 'rabobank'],
            help='Bank type (auto-detected if not specified)'
        )
        
        process_parser.add_argument(
            '--output', '-o',
            help='Output file for results (JSON format)',
            type=Path
        )
        
        process_parser.add_argument(
            '--format',
            choices=['json', 'csv', 'excel'],
            default='json',
            help='Output format'
        )
        
        process_parser.add_argument(
            '--no-validate',
            action='store_true',
            help='Skip data validation'
        )
        
        process_parser.add_argument(
            '--no-categorize',
            action='store_true',
            help='Skip transaction categorization'
        )
        
        process_parser.add_argument(
            '--since',
            help='Only process transactions since date (YYYY-MM-DD)',
            type=str
        )
        
        process_parser.add_argument(
            '--store-db',
            action='store_true',
            help='Store results in DuckDB database'
        )
    
    def _add_status_command(self, subparsers):
        """Add the status command."""
        status_parser = subparsers.add_parser(
            'status',
            help='Show system status',
            description='Display configuration and system information'
        )
        
        status_parser.add_argument(
            '--check-config',
            action='store_true',
            help='Validate configuration files'
        )
        
        status_parser.add_argument(
            '--check-data',
            action='store_true',
            help='Check data directory status'
        )
    
    def _add_report_command(self, subparsers):
        """Add the report command."""
        report_parser = subparsers.add_parser(
            'report',
            help='Generate reports',
            description='Generate financial reports and summaries'
        )
        
        report_parser.add_argument(
            '--quarter',
            help='Generate quarterly report (e.g., 2024-Q1)',
            type=str
        )
        
        report_parser.add_argument(
            '--year',
            help='Generate yearly report',
            type=int
        )
        
        report_parser.add_argument(
            '--category',
            help='Report for specific category',
            type=str
        )
        
        report_parser.add_argument(
            '--vat-only',
            action='store_true',
            help='Show only VAT-deductible transactions'
        )
        
        report_parser.add_argument(
            '--output', '-o',
            help='Output file for report',
            type=Path
        )
    
    def _add_validate_command(self, subparsers):
        """Add the validate command."""
        validate_parser = subparsers.add_parser(
            'validate',
            help='Validate transaction data',
            description='Run data quality checks on transaction files'
        )
        
        validate_parser.add_argument(
            'input',
            help='File or directory to validate',
            type=Path
        )
        
        validate_parser.add_argument(
            '--strict',
            action='store_true',
            help='Fail on any validation warning'
        )
        
        validate_parser.add_argument(
            '--rules',
            help='Comma-separated list of validation rules to run'
        )
    
    def _add_schedule_command(self, subparsers):
        """Add the schedule command."""
        schedule_parser = subparsers.add_parser(
            'schedule',
            help='Manage scheduled processing',
            description='Set up automated processing schedules'
        )
        
        schedule_parser.add_argument(
            '--daily',
            action='store_true',
            help='Set up daily processing'
        )
        
        schedule_parser.add_argument(
            '--weekly',
            action='store_true',
            help='Set up weekly processing'
        )
        
        schedule_parser.add_argument(
            '--time',
            default='09:00',
            help='Time to run scheduled processing (HH:MM)'
        )
        
        schedule_parser.add_argument(
            '--list',
            action='store_true',
            help='List current schedules'
        )
        
        schedule_parser.add_argument(
            '--remove',
            help='Remove scheduled job by ID'
        )
    
    def _add_config_command(self, subparsers):
        """Add the config command."""
        config_parser = subparsers.add_parser(
            'config',
            help='Manage configuration',
            description='View and modify system configuration'
        )
        
        config_parser.add_argument(
            '--show',
            action='store_true',
            help='Show current configuration'
        )
        
        config_parser.add_argument(
            '--validate',
            action='store_true',
            help='Validate configuration files'
        )
        
        config_parser.add_argument(
            '--get',
            help='Get specific configuration value (dot notation)'
        )
        
        config_parser.add_argument(
            '--set',
            nargs=2,
            metavar=('KEY', 'VALUE'),
            help='Set configuration value'
        )
    
    def _add_database_command(self, subparsers):
        """Add the database command."""
        db_parser = subparsers.add_parser(
            'database',
            help='Database operations',
            description='Interact with the DuckDB database'
        )
        
        db_parser.add_argument(
            '--store',
            action='store_true',
            help='Store processed results in database'
        )
        
        db_parser.add_argument(
            '--query',
            help='Execute SQL query'
        )
        
        db_parser.add_argument(
            '--stats',
            action='store_true',
            help='Show database statistics'
        )
        
        db_parser.add_argument(
            '--categories',
            action='store_true',
            help='Show category summary'
        )
        
        db_parser.add_argument(
            '--year',
            type=int,
            help='Filter by year'
        )
        
        db_parser.add_argument(
            '--quarter',
            type=int,
            choices=[1, 2, 3, 4],
            help='Filter by quarter'
        )
        
        db_parser.add_argument(
            '--init',
            action='store_true',
            help='Initialize database schema'
        )
        
        db_parser.add_argument(
            '--layer',
            choices=['staging', 'integration', 'business'],
            default='business',
            help='Which data layer to query (default: business)'
        )
    
    def run(self, args=None) -> int:
        """Run the CLI application."""
        parser = self.create_parser()
        
        if args is None:
            args = parser.parse_args()
        else:
            args = parser.parse_args(args)
        
        # Handle global options
        if args.log_level:
            logging.getLogger().setLevel(getattr(logging, args.log_level))
        
        if args.quiet:
            logging.getLogger().setLevel(logging.ERROR)
        elif args.verbose:
            levels = [logging.WARNING, logging.INFO, logging.DEBUG]
            level = levels[min(args.verbose - 1, len(levels) - 1)]
            logging.getLogger().setLevel(level)
        
        # Route to command handlers
        try:
            if args.command == 'process':
                return self._handle_process(args)
            elif args.command == 'status':
                return self._handle_status(args)
            elif args.command == 'report':
                return self._handle_report(args)
            elif args.command == 'validate':
                return self._handle_validate(args)
            elif args.command == 'schedule':
                return self._handle_schedule(args)
            elif args.command == 'config':
                return self._handle_config(args)
            elif args.command == 'database':
                return self._handle_database(args)
            elif args.command == 'pipeline':
                return self._handle_pipeline(args)
            else:
                parser.print_help()
                return 1
                
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
            return 130
        except Exception as e:
            self.logger.error(f"Command failed: {e}")
            if args.verbose > 1:
                self.logger.exception("Full traceback:")
            return 1
    
    def _handle_process(self, args) -> int:
        """Handle the process command."""
        self.logger.info(f"Processing {args.input}")
        
        # Find files to process
        files_to_process = self._find_files(args.input)
        
        if not files_to_process:
            self.logger.error("No files found to process")
            return 1
        
        all_transactions = []
        all_category_results = []
        
        for file_path in files_to_process:
            self.logger.info(f"Processing file: {file_path}")
            
            # Ingest file
            result = self.ingestion_manager.ingest_file(file_path, args.bank)
            
            if not result.success:
                self.logger.error(f"Failed to ingest {file_path}: {result.errors}")
                continue
            
            self.logger.info(f"Ingested {result.total_count} transactions")
            
            # Validate if requested
            if not args.no_validate:
                enhanced_result, validation_results = self.validator.validate_ingestion_result(result)
                
                # Report validation issues
                for val_result in validation_results:
                    if not val_result.passed:
                        self.logger.warning(f"Validation: {val_result.message}")
                
                result = enhanced_result
            
            # Filter by date if requested
            if args.since:
                since_date = datetime.strptime(args.since, '%Y-%m-%d').date()
                result.transactions = [
                    tx for tx in result.transactions 
                    if tx.booking_date.date() >= since_date
                ]
                self.logger.info(f"Filtered to {len(result.transactions)} transactions since {args.since}")
            
            # Categorize if requested
            category_results = []
            if not args.no_categorize:
                category_results = self.categorizer.categorize_batch(result.transactions)
                
                # Log categorization summary
                summary = self.categorizer.get_category_summary(category_results)
                self.logger.info(f"Categorized into {len(summary)} categories")
                
                for category, data in summary.items():
                    vat_info = f" ({data['vat_deductible_count']} VAT deductible)" if data['vat_deductible_count'] > 0 else ""
                    self.logger.info(f"  {category}: {data['count']} transactions{vat_info}")
            
            all_transactions.extend(result.transactions)
            all_category_results.extend(category_results)
        
        # Store in database if requested
        if args.store_db and all_transactions:
            try:
                with DuckDBManager() as db:
                    stored_count = db.store_transactions(
                        all_transactions, 
                        all_category_results, 
                        source_file=f"CLI batch processing {len(files_to_process)} files"
                    )
                    self.logger.info(f"Stored {stored_count} transactions in database")
                    print(f"  Database: {stored_count} transactions stored")
            except Exception as e:
                self.logger.error(f"Failed to store in database: {e}")
                print(f"  Database storage failed: {e}")
                # Don't fail the entire process for database issues
        
        # Generate output
        if args.output:
            self._save_results(args.output, args.format, all_transactions, all_category_results)
            self.logger.info(f"Results saved to {args.output}")
        
        # Print summary
        print(f"\nProcessing Summary:")
        print(f"  Files processed: {len(files_to_process)}")
        print(f"  Total transactions: {len(all_transactions)}")
        
        if all_category_results:
            summary = self.categorizer.get_category_summary(all_category_results)
            print(f"  Categories: {len(summary)}")
            
            # Calculate VAT summary
            vat_deductible_total = sum(
                tx.amount for tx, cat in zip(all_transactions, all_category_results)
                if cat.vat_deductible and tx.amount < 0
            )
            
            if vat_deductible_total < 0:
                vat_amount = abs(vat_deductible_total) * self.config.get_vat_rate()
                print(f"  VAT deductible expenses: €{abs(vat_deductible_total):,.2f}")
                print(f"  Potential VAT reclaim: €{vat_amount:,.2f}")
        
        return 0
    
    def _handle_status(self, args) -> int:
        """Handle the status command."""
        print("Finance Ledger System Status")
        print("=" * 40)
        
        # System information
        print(f"Configuration: {self.config.get_database_path().parent}")
        print(f"Database: {self.config.get_database_path()}")
        print(f"Data directory: {self.config.get_data_directory()}")
        print(f"Default currency: {self.config.get_default_currency()}")
        print(f"VAT rate: {self.config.get_vat_rate() * 100:.1f}%")
        
        # Parser status
        print(f"\nEnabled parsers:")
        for parser_name in ['asn', 'ing', 'rabobank']:
            enabled = self.config.is_parser_enabled(parser_name)
            status = "[OK]" if enabled else "[--]"
            print(f"  {status} {parser_name.upper()}")
        
        # Configuration validation
        if args.check_config:
            print(f"\nConfiguration validation:")
            try:
                # Try to access key configuration values
                self.config.get_categorization_rules()
                print("  [OK] Configuration files valid")
            except Exception as e:
                print(f"  [ERROR] Configuration error: {e}")
                return 1
        
        # Data directory check
        if args.check_data:
            print(f"\nData directory check:")
            data_dir = self.config.get_data_directory()
            
            if not data_dir.exists():
                print(f"  [ERROR] Data directory does not exist: {data_dir}")
                return 1
            
            csv_files = list(data_dir.glob("*.csv"))
            print(f"  [OK] Data directory exists: {data_dir}")
            print(f"  [OK] CSV files found: {len(csv_files)}")
            
            if csv_files:
                latest_file = max(csv_files, key=lambda f: f.stat().st_mtime)
                mod_time = datetime.fromtimestamp(latest_file.stat().st_mtime)
                print(f"  [OK] Latest file: {latest_file.name} ({mod_time.strftime('%Y-%m-%d %H:%M')})")
        
        return 0
    
    def _handle_report(self, args) -> int:
        """Handle the report command."""
        print("Report generation not yet implemented")
        return 0
    
    def _handle_validate(self, args) -> int:
        """Handle the validate command."""
        self.logger.info(f"Validating {args.input}")
        
        files_to_validate = self._find_files(args.input)
        
        if not files_to_validate:
            self.logger.error("No files found to validate")
            return 1
        
        total_issues = 0
        
        for file_path in files_to_validate:
            self.logger.info(f"Validating file: {file_path}")
            
            # Ingest file
            result = self.ingestion_manager.ingest_file(file_path)
            
            if not result.success:
                self.logger.error(f"Failed to ingest {file_path}: {result.errors}")
                total_issues += len(result.errors)
                continue
            
            # Run validation
            enhanced_result, validation_results = self.validator.validate_ingestion_result(result)
            
            # Report results
            for val_result in validation_results:
                if not val_result.passed:
                    level = "ERROR" if args.strict else "WARNING"
                    print(f"{level}: {val_result.rule.name} - {val_result.message}")
                    total_issues += 1
        
        # Summary
        if total_issues == 0:
            print("[OK] All validations passed")
            return 0
        else:
            print(f"[WARN] Found {total_issues} validation issues")
            return 1 if args.strict else 0
    
    def _handle_schedule(self, args) -> int:
        """Handle the schedule command."""
        # Import scheduler here to avoid import issues
        try:
            from .scheduler import ScheduleManager
        except ImportError:
            self.logger.error("Scheduling not available. Install 'schedule' package: pip install schedule")
            return 1
        
        scheduler = ScheduleManager(self.config)
        
        if args.list:
            schedules = scheduler.list_schedules()
            if schedules:
                print("Scheduled jobs:")
                for schedule_id, info in schedules.items():
                    print(f"  {schedule_id}: {info['description']} - Next run: {info['next_run']}")
            else:
                print("No scheduled jobs")
            return 0
        
        if args.remove:
            scheduler.remove_schedule(args.remove)
            print(f"Removed schedule: {args.remove}")
            return 0
        
        if args.daily:
            schedule_id = scheduler.schedule_daily(args.time)
            print(f"Scheduled daily processing at {args.time} (ID: {schedule_id})")
            return 0
        
        if args.weekly:
            schedule_id = scheduler.schedule_weekly(args.time)
            print(f"Scheduled weekly processing at {args.time} (ID: {schedule_id})")
            return 0
        
        print("No scheduling action specified. Use --daily, --weekly, --list, or --remove")
        return 1
    
    def _handle_config(self, args) -> int:
        """Handle the config command."""
        if args.show:
            config_dict = self.config.dump_config()
            print(json.dumps(config_dict, indent=2, default=str))
            return 0
        
        if args.validate:
            try:
                # Try to reload configuration
                self.config.reload_config()
                print("[OK] Configuration is valid")
                return 0
            except Exception as e:
                print(f"[ERROR] Configuration error: {e}")
                return 1
        
        if args.get:
            value = self.config.get(args.get)
            if value is not None:
                print(json.dumps(value, default=str))
            else:
                print(f"Configuration key not found: {args.get}")
                return 1
            return 0
        
        if args.set:
            print("Configuration modification not yet implemented")
            return 0
        
        print("No config action specified. Use --show, --validate, --get, or --set")
        return 1
    
    def _handle_database(self, args) -> int:
        """Handle the database command."""
        try:
            with DuckDBManager() as db:
                if args.init:
                    # Database initialization happens automatically in connect()
                    print("[OK] Database schema initialized")
                    return 0
                
                if args.stats:
                    stats = db.get_database_stats()
                    print("Database Statistics:")
                    print("="*50)
                    
                    # Staging layer
                    print("\nStaging Layer:")
                    staging = stats['staging_layer']
                    print(f"  Total records: {staging['total_records']}")
                    print(f"  Processed: {staging['processed_records']}")
                    print(f"  Errors: {staging['error_records']}")
                    print(f"  Files ingested: {staging['unique_files']}")
                    
                    # Integration layer
                    print("\nIntegration Layer:")
                    integration = stats['integration_layer']
                    print(f"  Total records: {integration['total_records']}")
                    print(f"  Current records: {integration['current_records']}")
                    print(f"  Avg quality score: {integration['avg_quality_score']:.3f}")
                    
                    # Business layer
                    print("\nBusiness Layer:")
                    business = stats['business_layer']
                    print(f"  Total transactions: {business['total_transactions']}")
                    print(f"  Categories: {business['unique_categories']}")
                    print(f"  VAT deductible expenses: €{business['deductible_expenses']:,.2f}")
                    print(f"  Potential VAT reclaim: €{business['potential_vat_reclaim']:,.2f}")
                    
                    # Data quality
                    if stats['data_quality']:
                        print("\nData Quality Distribution:")
                        for quality in stats['data_quality']:
                            print(f"  {quality['validation_status']}: {quality['count']} records (avg score: {quality['avg_score']:.3f})")
                    
                    return 0
                
                if args.categories:
                    summary = db.get_category_summary(year=args.year, quarter=args.quarter)
                    if not summary.empty:
                        print("Category Summary:")
                        for _, row in summary.iterrows():
                            vat_info = f" (VAT: €{row['total_vat']:.2f})" if row['total_vat'] > 0 else ""
                            print(f"  {row['categorie']}: {row['transaction_count']} transactions, €{row['total_amount']:.2f}{vat_info}")
                    else:
                        print("No transactions found for the specified criteria")
                    return 0
                
                if args.query:
                    try:
                        result = db.query_transactions(query=args.query, layer=args.layer)
                        if not result.empty:
                            print(f"Results from {args.layer} layer:")
                            print(result.to_string(index=False))
                        else:
                            print("Query returned no results")
                    except Exception as e:
                        print(f"Query error: {e}")
                        return 1
                    return 0
                
                if args.store:
                    print("Use 'process --store-db' to store new transactions")
                    return 0
                
                print("No database action specified. Use --stats, --categories, --query, or --init")
                return 1
                
        except Exception as e:
            self.logger.error(f"Database operation failed: {e}")
            return 1
    
    def _find_files(self, input_path: Path) -> List[Path]:
        """Find CSV files to process."""
        if input_path.is_file():
            return [input_path]
        
        if input_path.is_dir():
            return list(input_path.glob("*.csv"))
        
        return []
    
    def _save_results(self, output_path: Path, format_type: str, transactions: List, category_results: List):
        """Save processing results to file."""
        if format_type == 'json':
            # Convert to JSON-serializable format
            data = {
                'processed_at': datetime.now().isoformat(),
                'total_transactions': len(transactions),
                'transactions': []
            }
            
            for tx, cat_result in zip(transactions, category_results):
                tx_data = {
                    'booking_date': tx.booking_date.isoformat(),
                    'amount': tx.amount,
                    'description': tx.description,
                    'counterparty_name': tx.counterparty_name,
                    'counterparty_account': tx.counterparty_account,
                    'category': cat_result.category if cat_result else None,
                    'vat_deductible': cat_result.vat_deductible if cat_result else False,
                    'confidence': cat_result.confidence if cat_result else None
                }
                data['transactions'].append(tx_data)
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
        
        elif format_type == 'csv':
            # CSV export would require pandas
            raise NotImplementedError("CSV export requires pandas")
        
        elif format_type == 'excel':
            # Excel export would require pandas + openpyxl
            raise NotImplementedError("Excel export requires pandas and openpyxl")
    
    def _add_pipeline_command(self, subparsers):
        """Add the pipeline command."""
        pipeline_parser = subparsers.add_parser(
            'pipeline',
            help='Data pipeline operations',
            description='Run data ingestion and processing pipelines'
        )
        
        pipeline_parser.add_argument(
            'input',
            nargs='?',
            help='Input CSV file or directory to process through pipeline',
            type=Path
        )
        
        pipeline_parser.add_argument(
            '--ingest',
            action='store_true',
            help='Ingest CSV files to staging layer'
        )
        
        pipeline_parser.add_argument(
            '--process',
            action='store_true',
            help='Process staging records to integration layer'
        )
        
        pipeline_parser.add_argument(
            '--full',
            action='store_true',
            help='Run full pipeline: ingest + process'
        )
        
        pipeline_parser.add_argument(
            '--status',
            action='store_true',
            help='Show pipeline processing status'
        )
        
        pipeline_parser.add_argument(
            '--batch-size',
            type=int,
            default=1000,
            help='Batch size for processing (default: 1000)'
        )
    
    def _handle_pipeline(self, args) -> int:
        """Handle the pipeline command."""
        try:
            with DuckDBManager() as db:
                if args.status:
                    status = db.get_pipeline_status()
                    print("Pipeline Status:")
                    print("="*30)
                    staging = status['staging']
                    print(f"Pending records: {staging['pending_records']}")
                    print(f"Processed records: {staging['processed_records']}")
                    print(f"Error records: {staging['error_records']}")
                    
                    if status['needs_processing']:
                        print("\n[ACTION NEEDED] Run 'pipeline --process' to process pending records")
                    else:
                        print("\n[OK] All staging records processed")
                    
                    return 0
                
                if args.ingest and args.input:
                    files_to_ingest = self._find_files(args.input)
                    
                    if not files_to_ingest:
                        print("No CSV files found to ingest")
                        return 1
                    
                    total_ingested = 0
                    for file_path in files_to_ingest:
                        print(f"Ingesting {file_path}...")
                        result = db.ingest_csv_to_staging(str(file_path))
                        
                        if result['status'] == 'success':
                            print(f"  [OK] Ingested {result['records']} records")
                            total_ingested += result['records']
                        elif result['status'] == 'skipped':
                            print(f"  [SKIP] {result['reason']}")
                        else:
                            print(f"  [ERROR] Failed to ingest")
                    
                    print(f"\nTotal records ingested: {total_ingested}")
                    return 0
                
                if args.process:
                    print("Processing staging records to integration layer...")
                    
                    total_processed = 0
                    total_errors = 0
                    total_duplicates = 0
                    
                    while True:
                        result = db.process_staging_to_integration(batch_size=args.batch_size)
                        
                        if result['status'] == 'no_data':
                            break
                        
                        print(f"Batch: +{result['processed']} processed, {result['errors']} errors, {result['duplicates']} duplicates")
                        
                        total_processed += result['processed']
                        total_errors += result['errors']
                        total_duplicates += result['duplicates']
                        
                        if result['processed'] == 0:
                            break
                    
                    print(f"\nProcessing complete:")
                    print(f"  Processed: {total_processed}")
                    print(f"  Errors: {total_errors}")
                    print(f"  Duplicates: {total_duplicates}")
                    return 0
                
                if args.full and args.input:
                    files_to_process = self._find_files(args.input)
                    
                    if not files_to_process:
                        print("No CSV files found to process")
                        return 1
                    
                    for file_path in files_to_process:
                        print(f"\nRunning full pipeline for {file_path}...")
                        result = db.run_full_pipeline(str(file_path))
                        
                        if result['status'] == 'success':
                            print(f"  [OK] Processed {result['total_processed']} transactions")
                            if result['total_errors'] > 0:
                                print(f"  [WARN] {result['total_errors']} errors occurred")
                            if result['total_duplicates'] > 0:
                                print(f"  [INFO] {result['total_duplicates']} duplicates skipped")
                        else:
                            print(f"  [ERROR] Pipeline failed")
                    
                    return 0
                
                print("No pipeline action specified. Use --ingest, --process, --full, or --status")
                return 1
                
        except Exception as e:
            self.logger.error(f"Pipeline operation failed: {e}")
            return 1


def main():
    """Main entry point for the CLI."""
    cli = FinanceCLI()
    return cli.run()


if __name__ == '__main__':
    exit(main())