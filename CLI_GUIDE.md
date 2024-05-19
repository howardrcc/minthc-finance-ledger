# Finance Ledger CLI Guide

## Overview

The Finance Ledger CLI provides a professional command-line interface for processing bank transaction data. It supports automated processing, validation, categorization, and scheduled operations.

## Installation & Setup

### Requirements
```bash
pip install duckdb pandas pyyaml schedule
```

### Quick Start
```bash
# Check system status
python finance_ledger.py status --check-config --check-data

# Process transaction files
python finance_ledger.py process data/ --bank asn

# Schedule daily processing
python finance_ledger.py schedule --daily --time 09:00
```

## Commands Reference

### 1. Process Command
Process transaction files with validation and categorization.

```bash
# Process single file
python finance_ledger.py process data/transactions.csv --bank asn

# Process entire directory
python finance_ledger.py process data/ --bank asn --output results.json

# Process with date filter
python finance_ledger.py process data/ --since 2024-01-01

# Skip validation or categorization
python finance_ledger.py process data/ --no-validate --no-categorize
```

**Options:**
- `--bank`: Specify bank type (asn, ing, rabobank)
- `--output`: Output file path
- `--format`: Output format (json, csv, excel)
- `--no-validate`: Skip data validation
- `--no-categorize`: Skip transaction categorization
- `--since`: Process only transactions after date (YYYY-MM-DD)

### 2. Status Command
Display system status and health checks.

```bash
# Basic status
python finance_ledger.py status

# With configuration check
python finance_ledger.py status --check-config

# With data directory check
python finance_ledger.py status --check-data

# Full system check
python finance_ledger.py status --check-config --check-data
```

**Options:**
- `--check-config`: Validate configuration files
- `--check-data`: Check data directory and files

### 3. Validate Command
Run data quality checks on transaction files.

```bash
# Validate file
python finance_ledger.py validate data/transactions.csv

# Validate directory (strict mode)
python finance_ledger.py validate data/ --strict

# Run specific validation rules
python finance_ledger.py validate data/ --rules future_dates,extreme_amounts
```

**Options:**
- `--strict`: Fail on any validation warning
- `--rules`: Comma-separated list of validation rules

### 4. Schedule Command
Manage automated processing schedules.

```bash
# Schedule daily processing at 9:00 AM
python finance_ledger.py schedule --daily --time 09:00

# Schedule weekly processing on Monday at 10:30 AM  
python finance_ledger.py schedule --weekly --time 10:30

# List all scheduled jobs
python finance_ledger.py schedule --list

# Remove scheduled job
python finance_ledger.py schedule --remove <job_id>
```

**Options:**
- `--daily`: Set up daily processing
- `--weekly`: Set up weekly processing  
- `--time`: Time to run (HH:MM format)
- `--list`: List current schedules
- `--remove`: Remove scheduled job by ID

### 5. Config Command
View and manage system configuration.

```bash
# Show full configuration
python finance_ledger.py config --show

# Validate configuration
python finance_ledger.py config --validate

# Get specific configuration value
python finance_ledger.py config --get system.default_currency

# Set configuration value
python finance_ledger.py config --set logging.level DEBUG
```

**Options:**
- `--show`: Display current configuration
- `--validate`: Validate configuration files
- `--get`: Get specific configuration value
- `--set`: Set configuration value (KEY VALUE)

### 6. Report Command
Generate financial reports and summaries.

```bash
# Quarterly report
python finance_ledger.py report --quarter 2024-Q1

# Yearly report
python finance_ledger.py report --year 2024

# Category-specific report
python finance_ledger.py report --category kantoorkosten

# VAT-deductible transactions only
python finance_ledger.py report --vat-only --output vat_report.json
```

**Options:**
- `--quarter`: Generate quarterly report (YYYY-QN)
- `--year`: Generate yearly report
- `--category`: Report for specific category
- `--vat-only`: Show only VAT-deductible transactions
- `--output`: Output file for report

## Global Options

Available for all commands:

```bash
# Set log level
python finance_ledger.py --log-level DEBUG process data/

# Quiet mode (errors only)
python finance_ledger.py --quiet process data/

# Verbose mode
python finance_ledger.py -v process data/
python finance_ledger.py -vv process data/  # More verbose
python finance_ledger.py -vvv process data/  # Most verbose

# Custom configuration file
python finance_ledger.py --config custom_config.yaml process data/
```

## Scheduling & Automation

### Running Scheduler Daemon
```bash
# Start scheduler daemon (runs in foreground)
python scheduler_daemon.py

# Or run in background (Linux/macOS)
nohup python scheduler_daemon.py > scheduler.log 2>&1 &
```

### Platform-Specific Scheduling

**Windows (Task Scheduler):**
```bash
# Use Windows batch file
finance-ledger.bat process data/ --bank asn
```

**Linux/macOS (Cron):**
```bash
# Make script executable
chmod +x finance-ledger.sh

# Add to crontab (daily at 9:00 AM)
0 9 * * * /path/to/finance-ledger.sh process data/ --bank asn
```

## Configuration

Configuration is automatically loaded from `config/settings.yaml`. Key settings:

```yaml
# Data paths
paths:
  data_directory: "./data"
  database_directory: "./database"

# Parser settings
parsers:
  asn:
    enabled: true
    encoding: 'utf-8'

# Validation settings  
validation:
  enabled: true
  strict_mode: false

# Logging
logging:
  level: 'INFO'
  file:
    enabled: true
```

## Output Formats

### JSON Output
```json
{
  "processed_at": "2024-01-15T10:30:00",
  "total_transactions": 150,
  "transactions": [
    {
      "booking_date": "2024-01-10",
      "amount": -123.45,
      "description": "Office supplies",
      "counterparty_name": "Amazon EU SARL",
      "category": "kantoorkosten",
      "vat_deductible": true,
      "confidence": 1.0
    }
  ]
}
```

### Processing Summary
```
Processing Summary:
  Files processed: 3
  Total transactions: 229
  Categories: 9
  VAT deductible expenses: €8,711.41
  Potential VAT reclaim: €1,829.40
```

## Error Handling

The CLI provides clear error messages and exit codes:

- `0`: Success
- `1`: General error
- `130`: Interrupted by user (Ctrl+C)

### Common Issues

**Configuration errors:**
```bash
python finance_ledger.py config --validate
```

**Data directory issues:**
```bash
python finance_ledger.py status --check-data
```

**Validation failures:**
```bash
python finance_ledger.py validate data/ --strict
```

## Advanced Usage

### Batch Processing with Filtering
```bash
# Process recent transactions only
python finance_ledger.py process data/ --since 2024-01-01 --output recent.json

# Process and validate strictly
python finance_ledger.py process data/ --bank asn > processing.log 2>&1
```

### Automation Scripts
```bash
#!/bin/bash
# Daily processing script

# Process new transactions
python finance_ledger.py process data/ --bank asn --output daily_$(date +%Y%m%d).json

# Validate results
python finance_ledger.py validate data/ || echo "Validation warnings found"

# Generate summary report
python finance_ledger.py report --vat-only --output vat_summary.json
```

## Integration Examples

### CI/CD Pipeline
```yaml
# GitHub Actions example
- name: Process Financial Data
  run: |
    python finance_ledger.py process data/ --bank asn --output results.json
    python finance_ledger.py validate data/ --strict
```

### Monitoring & Alerts
```bash
# Check for issues and alert
python finance_ledger.py validate data/ --strict || send_alert.sh
```

The CLI provides a complete, professional interface for managing your financial transaction processing workflow!