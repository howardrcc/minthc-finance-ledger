# Project Overview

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

## Quick Start

### 🚀 Development Scripts

**Start both backend and frontend:**

```bash
# PowerShell (Windows)
.\start-dev.ps1

# Bash (Linux/macOS)
./start-dev.sh
```

**Start individual services:**

```bash
# Backend only
.\start-dev.ps1 backend    # or ./start-dev.sh backend

# Frontend only
.\start-dev.ps1 frontend   # or ./start-dev.sh frontend
```

### 🎯 VSCode Integration

Open the project in VSCode for the best development experience:

**Quick Actions (Ctrl+Shift+P):**

- `Tasks: Run Task` → "Start Both (Backend + Frontend)"
- `Debug: Start Debugging` → "🚀 Debug Full Stack"

**Available Tasks:**

- Install Backend Dependencies
- Install Frontend Dependencies
- Start Backend API
- Start Frontend Dev Server
- Build Frontend
- Lint Frontend
- Test Frontend
- Database: Initialize Fresh DB

**Debug Configurations:**

- 🐍 Debug Backend API
- ⚛️ Debug Frontend (Node.js)
- 🚀 Debug Full Stack (both together)
- 🧪 Debug Backend Tests
- 💾 Debug Database Initialization

### 📊 Application URLs

After starting the development servers:

- **Frontend**: http://localhost:3000 (React + Vite)
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **Health Check**: http://localhost:8000/api/health

## Environment Setup

The project uses separate environments for backend and frontend:

### Backend (Python)

**Create virtual environment:**

```bash
python3 -m venv venv
```

**Virtual environment activation:**

```bash
# Windows
.\venv\Scripts\Activate.ps1

# Linux/macOS
source venv/bin/activate
```

**Backend dependencies:**

```bash
pip install -r requirements-api.txt
```

### Frontend (Node.js)

**Frontend dependencies:**

```bash
cd frontend
npm install
```

## Core Architecture

### Modern Full-Stack Architecture

The system now features a modern React frontend with FastAPI backend:

```
finance-ledger/
├── backend/
│   ├── src/api/           # FastAPI endpoints & services
│   ├── src/storage/       # DuckDB connection management
│   ├── sql/migrations/    # Database schema migrations
│   └── sql/views/         # Tax reporting views
├── frontend/
│   ├── src/components/    # React components
│   │   ├── transactions/  # Transaction table & tax editor
│   │   ├── common/        # Reusable components (filters)
│   │   └── layout/        # App layout components
│   ├── src/hooks/         # React Query data fetching
│   ├── src/stores/        # Zustand state management
│   └── src/types/         # TypeScript type definitions
└── .vscode/              # VSCode tasks & debug configs
```

**Technology Stack:**

- **Frontend**: React 18 + TypeScript + Vite + Antd + TanStack Query + Zustand
- **Backend**: FastAPI + Python + DuckDB + Pydantic
- **Development**: VSCode tasks, debug configurations, cross-platform scripts

**Key Features:**

- 🏦 **Tax Review Interface**: Review and modify tax calculations with confidence scoring
- 📊 **Advanced Filtering**: Period-based filters, saved filter sets, faceted search
- 💰 **Tax Override System**: Manual tax adjustments with audit trails
- 📈 **Real-time Analytics**: Tax summaries by quarter/year with aggregations
- 🔍 **Transaction Search**: Full-text search with sorting and pagination
- 🏧 **Multi-Account Support**: Manage multiple bank accounts with user-friendly names
- 🎯 **Business Rules**: Automated categorization with rule management (planned)

### Frontend Features & User Experience

**Search & Filtering:**
- **Smart Search Bar**: Multi-field search (counterparty, description, category) with 300ms debounce
  - Search across all fields or focus on specific field (counterparty, description, category)
  - Real-time autocomplete suggestions from your transaction data
  - Debounced for performance (300ms delay)
- **Advanced Filters**: Date ranges, tax periods, categories, review status, risk levels
- **Saved Filters**: Create, load, and delete custom filter sets
  - ℹ️ **Note**: Saved filters are stored in browser localStorage and persist across sessions
  - To clear saved filters, click the "X" icon on each saved filter tag or clear browser data

**Export Functionality:**
- **CSV Export**: Export filtered transactions to CSV format
- **Excel Export**: Export filtered transactions to Excel-compatible format (.xls)
- **Locale-Aware Formatting**: Automatically uses your regional preferences (Settings)
  - Date format: DD-MM-YYYY (EU) or MM/DD/YYYY (US)
  - Decimal separator: Comma (EU) or Period (US)
  - CSV delimiter: Semicolon (EU) or Comma (US)
- **Smart Filtering**: Exports respect all active filters, search terms, and sorting
- **Date-Stamped Files**: Files named as `transactions_YYYY-MM-DD.csv` or `.xls`

**Transaction Selection:**
- **Multiple Selection Methods**:
  - Checkboxes for individual selection
  - Shift+Click for range selection
  - Ctrl/Cmd+Click for multi-select
  - "Select All on Page" button
- **Bulk Operations**: Edit tax overrides for multiple transactions sequentially
- **Sequential Editing**: "Save & Next" and "Skip & Next" buttons for efficient multi-transaction editing

**Tax Management:**
- **Visual Tax Editor**: Quick VAT rate buttons (0%, 6%, 9%, 21%)
- **Impact Analysis**: Real-time preview of tax override changes
- **Category Assignment**: Searchable category dropdown with color indicators
- **Confidence Indicators**: Visual progress indicators for AI confidence scores

**Settings & Customization:**
- **Regional Preferences**: Configure locale-specific formatting
  - **Locale Presets**: Quick switch between Dutch/European (nl-NL) and US English (en-US)
  - **Date Format**: DD-MM-YYYY or MM/DD/YYYY
  - **Decimal Separator**: Comma (1.234,56) or Period (1,234.56)
  - **CSV Delimiter**: Semicolon (;) for European or Comma (,) for US
- **Display Preferences**:
  - Default page size (20, 50, 100, 200)
  - Show/hide statistics aggregations
  - Compact view toggle
- **Persistence**: All settings saved to browser localStorage
- **Export Impact**: Settings automatically apply to all CSV/Excel exports

### Professional System Components

1. **Configuration Management**: All settings centralized in YAML files

   - `config/settings.yaml`: Database paths, parser settings, validation rules
   - `config/categorization_rules.yaml`: Transaction categorization logic
   - Platform-specific path resolution (Windows/Linux/portable)

2. **Multi-Account Management**:

   - **Account Discovery**: Auto-detects accounts from existing transactions
   - **User-Friendly Names**: Rename accounts (e.g., "NL97..." → "Business Checking")
   - **Account Metadata**: Set account type, bank name, description, active status
   - **Statistics**: Transaction counts, balances, date ranges per account
   - **Management UI**: Navigate to `/accounts` to manage all accounts

3. **Generic Ingestion System**:

   - `TransactionIngestionManager`: Orchestrates multiple bank parsers
   - `BankParser`: Abstract base class for bank-specific CSV parsers
   - `StandardTransaction`: Unified data model for all transactions
   - Comprehensive data validation with configurable rules

4. **Rule-Based Categorization**:

   - `RulesEngine`: Configurable transaction categorization
   - Priority-based rule matching with confidence scores
   - VAT deductibility tracking and calculations

5. **Data Validation Framework**:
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

## Working with the Web Application

### Common Workflows

**Reviewing and Approving Transactions:**
1. Navigate to **Review Queue** to see pending transactions
2. Use **filters** to focus on specific periods or categories
3. Click **Edit Tax** on any transaction to modify tax amounts/rates
4. Use **Approve** button to mark transactions as reviewed
5. **Flag** transactions that need additional review

**Bulk Transaction Processing:**
1. Go to **Transactions** page
2. Select multiple transactions using:
   - Checkboxes for individual selection
   - Shift+Click for range selection
   - Ctrl/Cmd+Click for multi-select
3. Click **Edit Tax** on any selected transaction
4. Use **Save & Next** to process each transaction sequentially
5. Use **Skip & Next** to move to next without changes

**Exporting Data:**
1. Apply desired **filters** and **search** to narrow down transactions
2. Configure export format in **Settings** (optional):
   - Choose locale preset (Dutch/European or US)
   - Or customize date format, decimal separator, CSV delimiter
3. Click **Export CSV** or **Export Excel** buttons
4. Files download with your applied filters and format preferences

**Managing Filters:**
1. Use **Advanced Filters** panel to set date ranges, categories, etc.
2. Click **Save** to create a reusable filter set
3. Saved filters appear as **tags** - click to load, click **X** to delete
4. Use **Quick Periods** buttons for common date ranges (Current Quarter, YTD, etc.)

**Managing Accounts:**
1. Navigate to **Accounts** page (in sidebar menu)
2. View all your bank accounts with:
   - Account numbers (IBAN)
   - Transaction counts and balances
   - Last transaction dates
3. Click **Edit** on any account to:
   - Set a user-friendly name (e.g., "Business Checking", "Personal Savings")
   - Add account type (checking, savings, etc.)
   - Add description or notes
   - Toggle active/inactive status
4. Use **Show Inactive** switch to view archived accounts
5. Accounts are automatically discovered from imported transactions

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

## Recent Updates

### ✅ **Latest Improvements (October 2024)**

- **🏧 Multi-Account Management**: Manage multiple bank accounts with user-friendly names
  - Auto-discovery of accounts from transactions
  - Account metadata management (names, types, descriptions)
  - Per-account statistics (transaction counts, balances, date ranges)
  - Active/inactive status management
  - Navigate to `/accounts` to rename and manage your accounts
- **🚀 Modern React Frontend**: Complete React 18 + TypeScript frontend with Antd UI
- **🔧 Development Scripts**: Cross-platform PowerShell/Bash scripts for easy development
- **🎯 VSCode Integration**: Full debugging and task configurations for seamless development
- **📦 Dependency Updates**: All dependencies updated to latest stable versions and pinned exactly
  - **Backend**: DuckDB 1.4.0, FastAPI 0.116.2, Pydantic 2.11.9, pandas 2.3.2
  - **Frontend**: React 18.3.1, Antd 5.27.3, TanStack Query 4.41.0, TypeScript 5.9.2
- **💰 Tax Review System**: Advanced transaction filtering, tax override management, period-based analysis
- **🏗️ FastAPI Backend**: Complete RESTful API with tax overrides, business rules, and reporting endpoints

## TODO

### Multi-Account Support (In Progress)
- [x] Account metadata management (names, types, descriptions)
- [x] Account discovery from transactions
- [x] Account management UI page
- [ ] Account selection dashboard (landing page)
- [ ] Account context filtering in transaction views
- [ ] Account-based CSV ingestion workflow

### Features & Enhancements
- [ ] ignore VAT on international invoices/bank statements
- [ ] create tutorial
- [ ] what is the use of scheduling of the .csv is static/manual?
- [ ] visualizing with Apache Echarts
- [ ] so after ingestion, the first thing we want is validation;
  - Do we have all rows
  - What are totals debit/credit and is it the same as the yearly bank summary
- [ ] while developing, many database locks and killing of the process. This is ca be a huge risk in terms of data loss.
      has to be mitigated, maybe by make it clear the principles should be to be always to delete the database.

### Completed
- [x] remove all sql code from @storage\duckdb_manager.py into sql files
- [x] all requirements.txt to newest version and pin versions from now on and update
- [x] Modern React frontend with tax review interface
- [x] FastAPI backend with comprehensive endpoints
- [x] Development automation scripts and VSCode integration
