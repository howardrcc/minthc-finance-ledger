# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a professional finance ledger system built with Python, DuckDB, and configurable modules for analyzing bank transaction data. The system features generic ingestion patterns, rule-based categorization, data validation, and comprehensive configuration management.

## Architecture Overview

The system follows a modular architecture with clear separation of concerns:

```
src/
├── ingestion/          # Generic bank data parsers
│   ├── base.py        # Abstract base classes
│   ├── asn_parser.py  # ASN bank implementation
│   └── validators.py  # Data validation framework
├── categorization/     # Rule-based transaction categorization
│   └── rules_engine.py
├── config/            # Configuration management
│   └── config_manager.py
└── storage/           # Database operations (future)

config/
├── settings.yaml      # Main system configuration
└── categorization_rules.yaml  # Transaction categorization rules
```

## Environment Setup

The project uses a Python virtual environment located in the repository root:

**Windows activation:**
```
.\Scripts\Activate.ps1
```

**Linux activation:**
```
source bin/activate
```

**Package installation:**
```
pip install duckdb==0.9.2 notebook jupysql pandas matplotlib duckdb-engine pyyaml
```

## Core Architecture

### Professional System Components

1. **Configuration Management**: All settings centralized in YAML files
   - `config/settings.yaml`: Database paths, parser settings, validation rules
   - `config/categorization_rules.yaml`: Transaction categorization logic
   - Platform-specific path resolution (Windows/Linux/portable)

2. **Generic Ingestion System**:
   - `TransactionIngestionManager`: Orchestrates multiple bank parsers
   - `BankParser`: Abstract base class for bank-specific CSV parsers
   - `StandardTransaction`: Unified data model for all transactions
   - Comprehensive data validation with configurable rules

3. **Rule-Based Categorization**:
   - `RulesEngine`: Configurable transaction categorization
   - Priority-based rule matching with confidence scores
   - VAT deductibility tracking and calculations

4. **Data Validation Framework**:
   - Checks for future dates, extreme amounts, duplicates
   - Configurable severity levels (error/warning/info)
   - Validation results integration with ingestion

### Legacy Components (for reference)

- **main.py**: Original entry point script (replaced by configuration system)
- **asn.ipynb**: Jupyter notebook for interactive analysis (still useful for exploration)
- **data/**: Directory containing CSV transaction files

### Database Schema

The system uses DuckDB with these main objects:
- **asn_transactie**: Main transaction table with columns for booking date, amounts, account details, descriptions
- **vw_asn_transactie**: View that categorizes transactions and calculates VAT amounts (21% rate)

## Working with the Professional System

### Quick Start
```python
# Modern approach using configuration system
python example_with_config.py
```

### Key Usage Patterns

1. **Configuration-Based Processing**:
   ```python
   from src.config import get_config
   from src.ingestion import TransactionIngestionManager, ASNParser
   
   config = get_config()
   manager = TransactionIngestionManager()
   manager.register_parser(ASNParser())
   
   result = manager.ingest_file(csv_file, "asn")
   ```

2. **Rule-Based Categorization**:
   ```python
   from src.categorization import RulesEngine
   
   categorizer = RulesEngine()
   category_results = categorizer.categorize_batch(transactions)
   ```

3. **Data Validation**:
   ```python
   from src.ingestion import TransactionValidator
   
   validator = TransactionValidator()
   enhanced_result, validation_results = validator.validate_ingestion_result(result)
   ```

### Configuration Management
- All settings in `config/settings.yaml` and `config/categorization_rules.yaml`
- Platform-specific paths automatically resolved
- Environment variable overrides supported (`FINANCE_DB_PATH`, `FINANCE_LOG_LEVEL`, etc.)
- Centralized logging configuration with file rotation

### Professional CLI Usage

**Main Commands:**
```bash
# Process transactions with full workflow
python finance_ledger.py process data/ --bank asn --output results.json

# Check system status
python finance_ledger.py status --check-config --check-data

# Validate data quality
python finance_ledger.py validate data/ --strict

# Schedule automated processing
python finance_ledger.py schedule --daily --time 09:00

# View configuration
python finance_ledger.py config --show
```

**Quick Scripts:**
```bash
# Windows
finance-ledger.bat process data/ --bank asn

# Linux/macOS
./finance-ledger.sh process data/ --bank asn
```

### Legacy Interactive Analysis
1. Start Jupyter: `jupyter lab` or `jupyter notebook`
2. Open `asn.ipynb` for interactive analysis (still useful for exploration)
3. Use CLI for automated processing and production workflows

## Important Notes

- Always check for `.wal` files and close DuckDB connections properly
- The system expects Dutch bank CSV format from ASN Bank
- VAT calculations assume 21% rate (Dutch standard rate)
- Transaction categorization may need updates for new merchants/patterns

## TODO

- [ ] ignore VAT on international invoices/bank statements
- [ ] create tutorial
- [ ] what is the use of scheduling of the .csv is static/manual?
- [ ] visualizing with Apache Echarts

