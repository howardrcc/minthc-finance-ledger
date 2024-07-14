# Finance Ledger SQL Schema

This directory contains all SQL schema definitions and database views for the Finance Ledger system. The SQL files are separated from the Python code to make them easily configurable and maintainable.

## Directory Structure

```
sql/
├── schema/           # Database schema files (tables, indexes, sequences)
│   ├── 01_staging_table.sql
│   ├── 02_sequences.sql
│   ├── 03_integration_table.sql
│   └── 04_indexes.sql
├── views/            # Database views for business logic
│   ├── business_view.sql
│   ├── review_queue.sql
│   ├── review_stats.sql
│   ├── tax_adjustments.sql
│   └── analytics_views.sql
└── README.md         # This file
```

## Schema Files

### 01_staging_table.sql
- Creates the `asn_transactie_stg` table
- Raw ingestion layer for CSV data
- All fields stored as VARCHAR for maximum flexibility
- Includes data quality flags and processing status

### 02_sequences.sql
- Creates auto-increment sequences
- `asn_transactie_id_seq` for transaction IDs

### 03_integration_table.sql
- Creates the `asn_transactie` table
- Main transaction table with proper data types
- Includes enrichment fields (categorization, VAT)
- **Review workflow fields** (status, priority, notes)
- **Tax override tracking** (amount, rate, reason)
- Audit trail capabilities

### 04_indexes.sql
- Performance indexes for efficient queries
- Covers staging table, integration table, and review workflow
- Optimized for common query patterns

## View Files

### business_view.sql
- `vw_asn_transactie` - Main business view
- User-friendly transaction data with calculated fields
- VAT calculations and date extractions
- Used by reporting and analytics

### review_queue.sql
- `vw_review_queue` - Prioritized review queue
- Risk assessment and urgency scoring
- Filters transactions needing manual attention
- Core view for review workflow

### review_stats.sql
- `vw_review_stats` - Dashboard statistics
- Review performance metrics
- Status breakdown and financial impact
- Used by web dashboard and reports

### tax_adjustments.sql
- `vw_tax_adjustments` - Tax override tracking
- Audit trail for manual tax adjustments
- Impact analysis and compliance reporting
- Essential for tax compliance

### analytics_views.sql
- `vw_monthly_summary` - Monthly reporting
- `vw_vendor_analysis` - Vendor performance
- `vw_category_performance` - Category insights
- Advanced analytics and business intelligence

## Management

### Using the Schema Manager

```bash
# Initialize fresh schema
python manage_schema.py --init

# Validate current schema
python manage_schema.py --validate

# Recreate views after schema changes
python manage_schema.py --recreate-views

# Show schema file information
python manage_schema.py --info

# Reset database (DANGEROUS - deletes all data!)
python manage_schema.py --reset
```

### Manual SQL Operations

You can also run SQL files manually:

```python
from src.storage.sql_schema_manager import SQLSchemaManager
from src.storage.duckdb_manager import DuckDBManager

# Create managers
db = DuckDBManager()
sql_manager = SQLSchemaManager()

# Initialize schema
sql_manager.initialize_database(db.connect())

# Execute specific file
sql_manager.execute_sql_file(Path("sql/views/business_view.sql"), db.connect())
```

## Key Features

### 🔄 Review Workflow
- **Status tracking**: pending → flagged → reviewing → approved/rejected
- **Priority system**: 1=urgent, 5=normal, 9=low
- **Smart flagging**: Automatic detection of transactions needing review
- **Risk assessment**: HIGH/MEDIUM/LOW based on amount, confidence, flags

### 💰 Tax Management
- **Override capability**: Manual tax amount adjustments
- **Rate flexibility**: Support for different VAT rates
- **Audit trail**: Complete history of tax changes
- **Compliance ready**: Full documentation for tax authorities

### 📊 Analytics Ready
- **Performance metrics**: Review efficiency and accuracy
- **Financial insights**: Category analysis and vendor performance
- **Trend analysis**: Monthly summaries and growth tracking
- **Business intelligence**: Advanced reporting capabilities

## Configuration

### Table Names
Table names are configurable in the DuckDB manager:
- `staging_table = "asn_transactie_stg"`
- `integration_table = "asn_transactie"`
- `business_view = "vw_asn_transactie"`

### Extension Points
- Add new schema files in numbered order (05_*, 06_*, etc.)
- Create additional views in the views/ directory
- Modify existing SQL files to adjust business logic
- All changes are automatically picked up by the schema manager

## Best Practices

### Schema Changes
1. **Always backup** before making changes
2. **Test in development** before production
3. **Use migrations** for data changes
4. **Update version numbers** in schema comments

### View Modifications
1. Views can be modified safely (no data loss)
2. Use `--recreate-views` to apply changes
3. Test view performance with real data
4. Document business logic in comments

### Performance
- Indexes are automatically created for common queries
- Monitor query performance with `EXPLAIN`
- Add new indexes in `04_indexes.sql` as needed
- Consider partitioning for very large datasets

## Troubleshooting

### Common Issues

**Schema already exists**: Use `--reset` to start fresh (data loss!)
**View creation fails**: Check for syntax errors in view SQL
**Permission errors**: Ensure database file is not locked
**Import errors**: Check that all required tables exist first

### Validation
Always run validation after changes:
```bash
python manage_schema.py --validate
```

This checks that all tables, views, and sequences exist and are accessible.

## Integration

The SQL schema integrates with:
- **DuckDB Manager**: Primary database interface
- **Review Workflow**: Web dashboard and Jupyter notebooks
- **Categorization Engine**: Smart transaction processing
- **Analytics System**: Reporting and insights
- **Export Tools**: Excel and CSV generation

All schema changes are automatically reflected in the entire system without code modifications.