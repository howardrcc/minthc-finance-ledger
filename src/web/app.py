#!/usr/bin/env python3
"""
Web-based transaction review dashboard.
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_paginate import Pagination, get_page_parameter
from storage.duckdb_manager import DuckDBManager
from storage.connection_manager import DuckDBConnectionManager
from categorization.rules_engine import RulesEngine
from config import get_config

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'finance-ledger-review-dashboard'  # Change in production

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize components
config = get_config()

# Initialize singleton connection manager first
connection_manager = None
db_manager = None
rules_engine = None

try:
    # Test database connection first
    connection_manager = DuckDBConnectionManager()
    test_conn = connection_manager.get_connection()
    test_conn.execute("SELECT 1")  # Simple test query

    # If connection works, initialize managers
    db_manager = DuckDBManager()
    rules_engine = RulesEngine()
    logger.info("Successfully initialized database components")

except Exception as e:
    logger.error(f"Failed to initialize database: {e}")
    if "already open" in str(e) or "being used by another process" in str(e):
        logger.error("Database is locked by another process. Please run 'python fix_database_lock.py'")
    db_manager = None
    rules_engine = None

@app.route('/')
def dashboard():
    """Main dashboard with review statistics."""
    if db_manager is None:
        flash("Database not available. Please check database connection.", 'error')
        return render_template('error.html',
                             error="Database connection failed. Please check if the database file is locked by another process.")

    try:
        # Initialize review views if they don't exist
        db_manager.create_review_views()

        # Get review statistics
        stats = db_manager.get_review_statistics()

        # Get urgent reviews count
        urgent_reviews = db_manager.get_review_queue(priority=1, limit=5)
        flagged_reviews = db_manager.get_review_queue(status='flagged', limit=10)

        return render_template('dashboard.html',
                             stats=stats,
                             urgent_reviews=urgent_reviews.to_dict('records'),
                             flagged_reviews=flagged_reviews.to_dict('records'))

    except Exception as e:
        logger.error(f"Dashboard error: {e}")

        # Check if it's a database lock issue
        if "already open" in str(e) or "being used by another process" in str(e):
            error_msg = (
                "Database is locked by another process. "
                "Please close any Jupyter notebooks or Python scripts using the database, "
                "or use the diagnostic tool to identify and close the blocking process."
            )
        else:
            error_msg = f"Error loading dashboard: {str(e)}"

        flash(error_msg, 'error')
        return render_template('error.html', error=error_msg)

@app.route('/review_queue')
def review_queue():
    """Transaction review queue with filtering and pagination."""
    if db_manager is None:
        flash("Database not available. Please check connection.", 'error')
        return redirect(url_for('dashboard'))

    try:
        # Get filter parameters
        status = request.args.get('status', 'pending')
        priority = request.args.get('priority', type=int)
        risk_level = request.args.get('risk_level')
        page = request.args.get(get_page_parameter(), type=int, default=1)
        per_page = 20

        # Get filtered transactions
        transactions_df = db_manager.get_review_queue(
            status=status,
            priority=priority,
            risk_level=risk_level,
            limit=per_page * 10  # Get more for pagination
        )

        # Debug logging
        logger.info(f"Review queue query result: type={type(transactions_df)}, is_none={transactions_df is None}")
        if transactions_df is not None and hasattr(transactions_df, 'shape'):
            logger.info(f"DataFrame shape: {transactions_df.shape}")

        logger.info("About to process transactions_df...")
        # Convert to records and paginate
        if transactions_df is None:
            logger.error("transactions_df is None - this should not happen!")
            transactions = []
        else:
            logger.info("Converting DataFrame to records...")
            try:
                transactions = transactions_df.to_dict('records')
                logger.info(f"Converted to {len(transactions)} records")
            except Exception as convert_error:
                logger.error(f"Error converting DataFrame to records: {convert_error}")
                logger.error(f"DataFrame type: {type(transactions_df)}")
                logger.error(f"DataFrame columns: {list(transactions_df.columns) if hasattr(transactions_df, 'columns') else 'No columns'}")
                raise convert_error

        total = len(transactions)
        logger.info(f"Total transactions: {total}")

        # Simple pagination
        start = (page - 1) * per_page
        end = start + per_page
        paginated_transactions = transactions[start:end]
        logger.info(f"Paginated transactions: {len(paginated_transactions)} (page {page})")

        logger.info("Creating pagination object...")
        pagination = Pagination(page=page, per_page=per_page, total=total,
                              css_framework='bootstrap4')
        logger.info("Pagination created successfully")

        logger.info("Rendering template...")
        return render_template('review_queue.html',
                             transactions=paginated_transactions,
                             pagination=pagination,
                             current_status=status,
                             current_priority=priority,
                             current_risk_level=risk_level)

    except Exception as e:
        import traceback
        logger.error(f"Review queue error: {e}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        flash(f"Error loading review queue: {str(e)}", 'error')
        return redirect(url_for('dashboard'))

@app.route('/transaction/<int:transaction_id>')
def transaction_detail(transaction_id: int):
    """Detailed view of a single transaction."""
    try:
        # Get transaction details
        transaction_df = db_manager.query_transactions(
            query=f"""
                SELECT * FROM asn_transactie
                WHERE id = {transaction_id} AND is_current = TRUE
            """,
            layer='integration'
        )

        if transaction_df.empty:
            flash('Transaction not found', 'error')
            return redirect(url_for('review_queue'))

        transaction = transaction_df.iloc[0].to_dict()

        # Get similar transactions for context
        similar_df = db_manager.query_transactions(
            query=f"""
                SELECT * FROM asn_transactie
                WHERE naam_rekening = '{transaction['naam_rekening']}'
                    AND id != {transaction_id}
                    AND is_current = TRUE
                ORDER BY boekings_datum DESC
                LIMIT 5
            """,
            layer='integration'
        )

        similar_transactions = similar_df.to_dict('records') if not similar_df.empty else []

        return render_template('transaction_detail.html',
                             transaction=transaction,
                             similar_transactions=similar_transactions)

    except Exception as e:
        logger.error(f"Transaction detail error: {e}")
        flash(f"Error loading transaction: {str(e)}", 'error')
        return redirect(url_for('review_queue'))

@app.route('/api/update_review_status', methods=['POST'])
def update_review_status():
    """API endpoint to update transaction review status."""
    try:
        data = request.get_json()
        transaction_id = data.get('transaction_id')
        status = data.get('status')
        notes = data.get('notes', '')
        reviewed_by = data.get('reviewed_by', 'web_user')

        if not transaction_id or not status:
            return jsonify({'error': 'Missing required fields'}), 400

        db_manager.update_review_status(
            transaction_id=transaction_id,
            status=status,
            reviewed_by=reviewed_by,
            notes=notes
        )

        return jsonify({'success': True, 'message': f'Status updated to {status}'})

    except Exception as e:
        logger.error(f"Update status error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/apply_tax_override', methods=['POST'])
def apply_tax_override():
    """API endpoint to apply tax override."""
    try:
        data = request.get_json()
        transaction_id = data.get('transaction_id')
        tax_amount = data.get('tax_amount', type=float)
        tax_rate = data.get('tax_rate', type=float)
        reason = data.get('reason', '')
        reviewed_by = data.get('reviewed_by', 'web_user')

        if not transaction_id or tax_amount is None:
            return jsonify({'error': 'Missing required fields'}), 400

        db_manager.apply_tax_override(
            transaction_id=transaction_id,
            tax_amount=tax_amount,
            tax_rate=tax_rate,
            reason=reason,
            reviewed_by=reviewed_by
        )

        return jsonify({'success': True, 'message': 'Tax override applied'})

    except Exception as e:
        logger.error(f"Tax override error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/bulk_approve', methods=['POST'])
def bulk_approve():
    """API endpoint for bulk approval of transactions."""
    try:
        data = request.get_json()
        transaction_ids = data.get('transaction_ids', [])
        reviewed_by = data.get('reviewed_by', 'web_user')
        notes = data.get('notes', 'Bulk approval via web interface')

        if not transaction_ids:
            return jsonify({'error': 'No transactions selected'}), 400

        db_manager.bulk_approve_transactions(
            transaction_ids=transaction_ids,
            reviewed_by=reviewed_by,
            notes=notes
        )

        return jsonify({'success': True,
                       'message': f'Approved {len(transaction_ids)} transactions'})

    except Exception as e:
        logger.error(f"Bulk approve error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/flag_transaction', methods=['POST'])
def flag_transaction():
    """API endpoint to flag a transaction for review."""
    try:
        data = request.get_json()
        transaction_id = data.get('transaction_id')
        priority = data.get('priority', 2)
        flags = data.get('flags', [])
        reason = data.get('reason', '')

        if not transaction_id:
            return jsonify({'error': 'Missing transaction ID'}), 400

        db_manager.flag_transaction_for_review(
            transaction_id=transaction_id,
            priority=priority,
            flags=flags,
            reason=reason
        )

        return jsonify({'success': True, 'message': 'Transaction flagged for review'})

    except Exception as e:
        logger.error(f"Flag transaction error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/tax_adjustments')
def tax_adjustments():
    """View all tax adjustments and their audit trail."""
    try:
        adjustments_df = db_manager.query_transactions(
            query="SELECT * FROM vw_tax_adjustments ORDER BY reviewed_at DESC",
            layer='integration'
        )

        adjustments = adjustments_df.to_dict('records') if not adjustments_df.empty else []

        return render_template('tax_adjustments.html', adjustments=adjustments)

    except Exception as e:
        logger.error(f"Tax adjustments error: {e}")
        flash(f"Error loading tax adjustments: {str(e)}", 'error')
        return redirect(url_for('dashboard'))

@app.route('/analytics')
def analytics():
    """Analytics and reporting dashboard."""
    try:
        # Get review performance metrics
        stats = db_manager.get_review_statistics()

        # Get category breakdown
        category_summary = db_manager.get_category_summary()

        # Get monthly review trends (simplified)
        trends_df = db_manager.query_transactions(
            query="""
                SELECT
                    DATE_TRUNC('month', reviewed_at) as review_month,
                    review_status,
                    COUNT(*) as count
                FROM asn_transactie
                WHERE reviewed_at IS NOT NULL
                    AND is_current = TRUE
                    AND reviewed_at >= CURRENT_DATE - INTERVAL '12 months'
                GROUP BY DATE_TRUNC('month', reviewed_at), review_status
                ORDER BY review_month DESC
            """,
            layer='integration'
        )

        trends = trends_df.to_dict('records') if not trends_df.empty else []

        return render_template('analytics.html',
                             stats=stats,
                             category_summary=category_summary.to_dict('records'),
                             trends=trends)

    except Exception as e:
        logger.error(f"Analytics error: {e}")
        flash(f"Error loading analytics: {str(e)}", 'error')
        return redirect(url_for('dashboard'))

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return render_template('error.html',
                         error="Page not found",
                         error_code=404), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return render_template('error.html',
                         error="Internal server error",
                         error_code=500), 500

def cleanup_on_exit():
    """Cleanup function called on app shutdown."""
    logger.info("Shutting down web application...")
    if connection_manager:
        try:
            connection_manager.close_connection()
            logger.info("Database connection closed")
        except Exception as e:
            logger.warning(f"Error closing database connection: {e}")

if __name__ == '__main__':
    import atexit

    # Register cleanup function
    atexit.register(cleanup_on_exit)

    # Initialize database schema and views
    if db_manager:
        try:
            result = db_manager.initialize_schema()
            if result['schema_created'] and result['views_created']:
                logger.info("Database initialized successfully")
                logger.info("Web dashboard ready at http://localhost:5000")
            else:
                logger.warning("Database initialization had issues - some features may not work")
                logger.info("Run 'python manage_schema.py --init' to fix schema issues")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            logger.info("You can run 'python manage_schema.py --init' to initialize the schema")
    else:
        logger.error("Database manager not available - check database connection")
        logger.error("Run 'python fix_database_lock.py' to resolve connection issues")

    try:
        # Run development server
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
    except KeyboardInterrupt:
        logger.info("Web server stopped by user")
    except Exception as e:
        logger.error(f"Web server error: {e}")
    finally:
        cleanup_on_exit()