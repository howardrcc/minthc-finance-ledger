# Multi-Account Support Specification

## Overview

This document outlines the multi-account architecture for the Finance Ledger application, enabling users to manage multiple bank accounts within a single system.

## ✅ Implementation Status

### Phase 1: Account Management Foundation (COMPLETED)

#### Database Layer ✅
- **File**: `sql/schema/07_accounts.sql`
- **Table**: `accounts`
- **Features**:
  - Account metadata storage (number, name, type, bank, currency)
  - Auto-discovery from transactions via `_sync_accounts_from_transactions()`
  - Computed statistics (transaction counts, balance, date ranges)
  - Active/inactive status management

#### Backend API ✅
- **Files Modified**:
  - `src/api/models.py` - Added account data models
  - `src/api/services.py` - Added `AccountService` class
  - `src/api/endpoints.py` - Added account management endpoints

- **Endpoints**:
  ```
  GET    /api/v1/accounts                    # List all accounts
  GET    /api/v1/accounts/{account_number}   # Get account details
  POST   /api/v1/accounts                    # Create account
  PUT    /api/v1/accounts/{account_number}   # Update account
  GET    /api/v1/accounts/{account_number}/stats  # Get account statistics
  ```

- **Key Features**:
  - Auto-discovery: Syncs accounts from `asn_transactie.rekening_nr_self`
  - Default names: Auto-generates "Account {last-4-digits}" for new accounts
  - Statistics computation: Transaction counts, balances, date ranges, review status

#### Frontend UI ✅
- **Files Created/Modified**:
  - `frontend/src/types/api.ts` - Added account TypeScript interfaces
  - `frontend/src/lib/api.ts` - Added `AccountAPI` class
  - `frontend/src/pages/AccountManagement.tsx` - Account management page
  - `frontend/src/App.tsx` - Added `/accounts` route
  - `frontend/src/components/layout/AppSidebar.tsx` - Added "Accounts" menu item

- **Account Management Page** (`/accounts`):
  - ✅ List all accounts with summary (number, name, type, bank, transactions, balance)
  - ✅ Edit account names and metadata
  - ✅ Active/inactive status toggle
  - ✅ View-only transaction counts and balances
  - ✅ "Show Inactive" accounts toggle

- **Features**:
  - **User-Friendly Names**: Edit account display name (e.g., "NL97..." → "Business Checking")
  - **Account Types**: Optional categorization (checking, savings, etc.)
  - **Status Management**: Activate/deactivate accounts
  - **Statistics Display**: See transaction count and current balance

---

## 🔄 Next Phase: Account Context & Selection

### Phase 2: Account Selection Dashboard (PENDING)

#### Landing Page Design
- **Route**: `/` (replace current landing with account selector when multiple accounts exist)
- **Component**: `frontend/src/pages/AccountDashboard.tsx`

**UI Layout**:
```
┌──────────────────────────────────────────────┐
│  Finance Ledger - Select Account             │
├──────────────────────────────────────────────┤
│                                              │
│  ┌────────────────┐  ┌────────────────┐     │
│  │ 💳 Business    │  │ 💳 Personal    │     │
│  │ NL97ASNB...    │  │ NL45RABO...    │     │
│  │                │  │                │     │
│  │ 93 trans       │  │ 245 trans      │     │
│  │ €12,345.67     │  │ €45,678.90     │     │
│  │ 2023-2025      │  │ 2022-2025      │     │
│  │ [View →]       │  │ [View →]       │     │
│  └────────────────┘  └────────────────┘     │
│                                              │
│  [View All Accounts Combined]                │
└──────────────────────────────────────────────┘
```

**Logic**:
- If 1 account: Auto-redirect to `/transactions`
- If 2+ accounts: Show dashboard with account cards
- Click account → Navigate to `/transactions?account={number}`
- "View All" → Navigate to `/transactions` (shows all accounts)

---

### Phase 3: Account Context in Transaction Views (PENDING)

#### Account Store
- **File**: `frontend/src/stores/accountStore.ts`
```typescript
interface AccountStore {
  selectedAccount: string | null;  // null = "all accounts"
  accounts: AccountSummary[];
  setSelectedAccount: (account: string | null) => void;
  loadAccounts: () => void;
}
```

#### Transaction Filtering by Account
- **Update**: `frontend/src/types/api.ts` - Add `account_number?: string` to `TransactionFilters`
- **Update**: `src/api/services.py` - Add account filtering to `TransactionService.list_transactions()`
- **Update**: Transaction table to show account column when viewing "all accounts"

#### UI Updates Needed
1. **AppHeader**: Add account selector dropdown (top-right)
2. **FilterPanel**: Add account filter dropdown
3. **TransactionTable**: Conditionally show account column
4. **Exports**: Include account in CSV/Excel filename and data

---

### Phase 4: CSV Ingestion for Multiple Accounts (PENDING)

#### Account Detection
- **Update**: `src/ingestion/asn_parser.py`
  - Add `detect_account()` method to extract `rekening_nr_self` from CSV
  - Return account number before full ingestion

#### Ingestion Workflow
1. User uploads CSV file
2. System detects account number from first row
3. Check if account exists in `accounts` table:
   - **Exists**: Show account name, ask for confirmation
   - **New**: Prompt user to name the account before importing
4. Import transactions with proper `rekening_nr_self` assignment

#### Optional: Upload UI
- **Component**: `frontend/src/pages/Import.tsx`
- **Features**:
  - File upload with drag-and-drop
  - Account detection preview
  - Name new account before import
  - Progress indicator
  - Validation errors display

---

## 🎯 Use Cases

### Current Capabilities (Phase 1)

**Scenario 1**: User wants to rename their account
- Navigate to **Accounts** page
- Click **Edit** on account row
- Change "Account 9706" to "Business Checking"
- Save

**Scenario 2**: User has multiple accounts and wants to see which is which
- Navigate to **Accounts** page
- See all accounts with:
  - Account number (IBAN)
  - User-friendly name
  - Transaction count
  - Current balance
  - Last transaction date

### Future Capabilities (Phase 2-4)

**Scenario 3**: User switches between accounts
- Select account from header dropdown
- All transaction views filter to that account
- Exports include only selected account data

**Scenario 4**: User imports CSV from second bank account
- Upload CSV file
- System detects new account NL45RABO...
- User prompted: "Name this account?"
- User enters "Personal Savings"
- System imports 245 transactions
- Account appears in dashboard

**Scenario 5**: Cross-account analysis
- Select "All Accounts" from header
- Transaction table shows account column
- Filters work across all accounts
- Export includes account identifier per row

---

## 🗄️ Database Schema

### Accounts Table
```sql
CREATE TABLE accounts (
    account_number VARCHAR PRIMARY KEY,       -- IBAN/account number
    account_name VARCHAR NOT NULL,            -- User-friendly name
    account_type VARCHAR,                     -- checking, savings, etc.
    bank_name VARCHAR DEFAULT 'ASN',
    currency VARCHAR DEFAULT 'EUR',
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,

    -- Audit
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR,

    -- Stats (auto-computed)
    first_transaction_date DATE,
    last_transaction_date DATE,
    total_transactions INTEGER DEFAULT 0,
    current_balance DECIMAL(12,2)
);
```

### Transaction Table (Existing)
```sql
-- Already has account support via rekening_nr_self column
CREATE TABLE asn_transactie (
    rekening_nr_self VARCHAR NOT NULL,   -- User's account (FK to accounts)
    rekening_nr VARCHAR,                  -- Counterparty account
    ...
);
```

---

## 🔧 Technical Details

### Auto-Discovery Pattern
The system automatically discovers accounts from transactions:

```python
# In AccountService._sync_accounts_from_transactions()
1. Query: SELECT DISTINCT rekening_nr_self FROM asn_transactie
2. For each account number:
   - Check if exists in accounts table
   - If not: INSERT with default name "Account {last-4-digits}"
   - Update statistics (transaction count, balance, dates)
```

**Benefits**:
- Zero setup required for existing data
- New accounts appear automatically on first transaction import
- User can rename later via Account Management page

### Account Filtering Pattern
```python
# Backend filtering
filters = {
    'account_number': 'NL97ASNB8831419706',  # Optional
    'date_from': '2024-01-01',
    ...
}

# Query
WHERE rekening_nr_self = ? AND boekings_datum >= ?
```

### URL State Management
```
/transactions?account=NL97ASNB8831419706     # Single account
/transactions                                 # All accounts
/transactions?account=NL97ASNB8831419706&date_from=2024-01-01
```

---

## 🎨 UI/UX Decisions

### Account Name Defaults
- **Pattern**: "Account {last-4-digits}"
- **Example**: "Account 9706" for NL97ASNB8831419706
- **Rationale**: Recognizable but not overwhelming for first-time setup

### Show/Hide Account Column
- **Single Account Selected**: Hide account column (redundant)
- **All Accounts View**: Show account column for clarity
- **Responsive**: Account column added dynamically via table config

### Active/Inactive Accounts
- **Default View**: Active accounts only
- **Toggle**: "Show Inactive" switch on Account Management page
- **Use Case**: Archive old accounts without deleting data

---

## 📊 Migration Strategy

### Backwards Compatibility
✅ **No breaking changes**:
- Existing single-account users see no difference
- All URLs continue to work
- No data migration required
- Account table auto-populates from transactions

### Rollout Plan
1. ✅ Deploy backend API (already done)
2. ✅ Deploy Account Management page (already done)
3. Test with existing single account
4. Build Account Dashboard (Phase 2)
5. Add account context to transaction views (Phase 3)
6. Implement CSV upload for new accounts (Phase 4)

---

## 🧪 Testing Checklist

### Phase 1 (Completed) ✅
- [x] Accounts table created successfully
- [x] Auto-discovery syncs existing account from transactions
- [x] API endpoints return correct data
- [x] Account Management page displays accounts
- [x] Edit account name and save successfully
- [x] Toggle active/inactive status
- [x] Statistics computed correctly (balance, transaction count)

### Phase 2 (Pending)
- [ ] Account dashboard shows all accounts
- [ ] Click account card navigates to filtered transactions
- [ ] Single account auto-redirects to transactions
- [ ] "View All" shows combined view

### Phase 3 (Pending)
- [ ] Account selector in header works
- [ ] Selected account filters all transaction views
- [ ] Account column shows/hides correctly
- [ ] URL state persists account selection
- [ ] Exports include account context

### Phase 4 (Pending)
- [ ] CSV upload detects account number
- [ ] New account prompts for name
- [ ] Existing account shows current name
- [ ] Import assigns transactions to correct account
- [ ] Account statistics update after import

---

## 🔮 Future Enhancements

### Multi-Currency Support
- Extend `accounts.currency` field
- Currency conversion for cross-account analysis
- Per-account currency display in UI

### Account Groups
- Group accounts (e.g., "Business Accounts", "Personal")
- Aggregate statistics per group
- Group-level filtering

### Account Permissions
- Multi-user support
- Per-account access control
- Shared vs. private accounts

### Account-Level Settings
- Default tax rates per account
- Account-specific categorization rules
- Custom export templates per account

---

## 📝 Current State Summary

**What Works Now**:
✅ Account metadata management (names, types, bank info)
✅ View all accounts with statistics
✅ Edit account display names
✅ Auto-discovery of accounts from transactions
✅ Active/inactive status management

**What's Next**:
🔄 Account selection dashboard (landing page)
🔄 Account context in transaction filters
🔄 Account-based CSV import workflow
🔄 Cross-account analysis and reporting

**For Users**:
Navigate to **Accounts** in the sidebar to rename your account(s) and manage metadata. The system has automatically created accounts from your existing transactions.
