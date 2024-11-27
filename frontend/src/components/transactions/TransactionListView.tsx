import React, { useState, useMemo, useEffect } from 'react';
import { Typography, Card, Space, Statistic, Row, Col, Modal, Layout, App, Segmented, AutoComplete, Input, Tag, Select, Button } from 'antd';
import { CheckCircleOutlined, ClockCircleOutlined, FlagOutlined, UnorderedListOutlined, SearchOutlined, CloseCircleOutlined, DownloadOutlined, FileExcelOutlined } from '@ant-design/icons';
import { useTransactions } from '@/hooks/useTransactions';
import { useFilterStore } from '@/stores/filterStore';
import { useUserStore } from '@/stores/userStore';
import { useTransactionStore } from '@/stores/transactionStore';
import TransactionTable from '@/components/transactions/TransactionTable';
import TaxEditor from '@/components/transactions/TaxEditor';
import FilterPanel from '@/components/common/FilterPanel';
import type { Transaction, PaginationParams, TransactionFilters } from '@/types/api';
import { transactionApi } from '@/lib/api';

const { Sider, Content } = Layout;
const { Text } = Typography;

interface TransactionListViewProps {
  title: string;
  defaultStatusFilter?: string;
  showStatusFilter?: boolean;
  showBulkSelection?: boolean;
  fixedReviewStatus?: string[];
  statsConfig?: 'default' | 'reviewQueue';
}

const TransactionListView: React.FC<TransactionListViewProps> = ({
  title,
  defaultStatusFilter = 'all',
  showStatusFilter = true,
  showBulkSelection = false,
  fixedReviewStatus,
  statsConfig = 'default',
}) => {
  const { message } = App.useApp();
  const { filters } = useFilterStore();
  const { preferences } = useUserStore();
  const { selectedTransactions } = useTransactionStore();
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(preferences.defaultPageSize);
  const [sortBy, setSortBy] = useState<string | undefined>(preferences.defaultSortBy);
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>(preferences.defaultSortOrder || 'desc');
  const [selectedTransaction, setSelectedTransaction] = useState<Transaction | null>(null);
  const [taxEditorVisible, setTaxEditorVisible] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string>(defaultStatusFilter);
  const [editQueueIndex, setEditQueueIndex] = useState<number>(0);
  const [editQueue, setEditQueue] = useState<Transaction[]>([]);
  const [searchText, setSearchText] = useState<string>('');
  const [debouncedSearchText, setDebouncedSearchText] = useState<string>('');
  const [searchField, setSearchField] = useState<'all' | 'counterparty' | 'description' | 'category'>('all');

  // Debounce search text (300ms delay)
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearchText(searchText);
    }, 300);

    return () => clearTimeout(timer);
  }, [searchText]);

  // Backend filters (for date ranges, categories, etc.)
  const backendFilters = useMemo(() => {
    const baseFilters = { ...filters };

    // If fixedReviewStatus is provided, fetch only those (for ReviewQueue)
    if (fixedReviewStatus) {
      baseFilters.review_status = fixedReviewStatus;
    }
    // For Transactions page, fetch ALL transactions (no review_status filter)

    return baseFilters;
  }, [filters, fixedReviewStatus]);

  // Fetch all transactions with a large limit
  const {
    data: response,
    isLoading,
    refetch,
  } = useTransactions(backendFilters, { page: 1, limit: 10000, sort_by: sortBy, sort_order: sortOrder });

  // Generate autocomplete options based on current data
  const searchOptions = useMemo(() => {
    if (!response?.data || !debouncedSearchText.trim()) return [];

    const searchLower = debouncedSearchText.toLowerCase();
    const suggestions = new Set<string>();

    response.data.forEach(t => {
      if (searchField === 'all' || searchField === 'counterparty') {
        if (t.naam_rekening?.toLowerCase().includes(searchLower)) {
          suggestions.add(t.naam_rekening);
        }
      }
      if (searchField === 'all' || searchField === 'description') {
        if (t.omschrijving?.toLowerCase().includes(searchLower)) {
          suggestions.add(t.omschrijving);
        }
      }
      if (searchField === 'all' || searchField === 'category') {
        if (t.category?.toLowerCase().includes(searchLower)) {
          suggestions.add(t.category);
        }
      }
    });

    return Array.from(suggestions).slice(0, 10).map(value => ({
      value,
      label: (
        <div>
          <Text>{value}</Text>
        </div>
      ),
    }));
  }, [response?.data, debouncedSearchText, searchField]);

  // Client-side filtering by status and search
  const filteredTransactions = useMemo(() => {
    if (!response?.data) return [];

    let filtered = response.data;

    // Apply status filter client-side (for Transactions page)
    if (showStatusFilter && statusFilter !== 'all') {
      if (statusFilter === 'approved') {
        filtered = filtered.filter(t => t.review_status === 'approved');
      } else if (statusFilter === 'pending') {
        filtered = filtered.filter(t => ['pending', 'flagged', 'reviewing'].includes(t.review_status));
      } else if (statusFilter === 'flagged') {
        filtered = filtered.filter(t => t.review_status === 'flagged');
      }
    }

    // Apply search filter (debounced)
    if (debouncedSearchText.trim()) {
      const searchLower = debouncedSearchText.toLowerCase().trim();
      filtered = filtered.filter(t => {
        switch (searchField) {
          case 'counterparty':
            return t.naam_rekening?.toLowerCase().includes(searchLower);
          case 'description':
            return t.omschrijving?.toLowerCase().includes(searchLower);
          case 'category':
            return t.category?.toLowerCase().includes(searchLower);
          case 'all':
          default:
            return (
              t.naam_rekening?.toLowerCase().includes(searchLower) ||
              t.omschrijving?.toLowerCase().includes(searchLower) ||
              t.category?.toLowerCase().includes(searchLower)
            );
        }
      });
    }

    return filtered;
  }, [response?.data, statusFilter, showStatusFilter, debouncedSearchText, searchField]);

  // Client-side sorting
  const sortedTransactions = useMemo(() => {
    if (!sortBy) return filteredTransactions;

    const sorted = [...filteredTransactions];
    sorted.sort((a, b) => {
      let aVal: any;
      let bVal: any;

      // Map sortBy to actual field names
      if (sortBy === 'boekings_datum') {
        aVal = new Date(a.boekings_datum).getTime();
        bVal = new Date(b.boekings_datum).getTime();
      } else if (sortBy === 'omschrijving') {
        aVal = (a.omschrijving || '').toLowerCase();
        bVal = (b.omschrijving || '').toLowerCase();
      } else if (sortBy === 'naam_rekening') {
        aVal = (a.naam_rekening || '').toLowerCase();
        bVal = (b.naam_rekening || '').toLowerCase();
      } else if (sortBy === 'bedrag') {
        aVal = Number(a.bedrag);
        bVal = Number(b.bedrag);
      } else {
        return 0;
      }

      if (aVal < bVal) return sortOrder === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortOrder === 'asc' ? 1 : -1;
      return 0;
    });

    return sorted;
  }, [filteredTransactions, sortBy, sortOrder]);

  // Client-side pagination
  const paginatedTransactions = useMemo(() => {
    const startIndex = (currentPage - 1) * pageSize;
    const endIndex = startIndex + pageSize;
    return sortedTransactions.slice(startIndex, endIndex);
  }, [sortedTransactions, currentPage, pageSize]);

  // Calculate client-side pagination metadata
  const paginationMeta = useMemo(() => {
    const totalItems = sortedTransactions.length;
    const totalPages = Math.ceil(totalItems / pageSize);

    return {
      current_page: currentPage,
      per_page: pageSize,
      total_items: totalItems,
      total_pages: totalPages,
      has_next: currentPage < totalPages,
      has_prev: currentPage > 1,
    };
  }, [sortedTransactions.length, currentPage, pageSize]);

  const handlePageChange = (page: number, newPageSize: number) => {
    // Only update if values actually changed to avoid unnecessary re-renders
    if (newPageSize !== pageSize) {
      setPageSize(newPageSize);
      setCurrentPage(1);
    } else if (page !== currentPage) {
      setCurrentPage(page);
    }
  };

  const handleEditTax = (transaction: Transaction) => {
    // If multiple transactions are selected, create an edit queue
    if (selectedTransactions.length > 1) {
      // Get all selected transaction objects
      const queue = response?.data?.filter(t => selectedTransactions.includes(t.id)) || [];
      // Find the index of the clicked transaction
      const startIndex = queue.findIndex(t => t.id === transaction.id);

      if (startIndex !== -1) {
        // Reorder queue to start with the clicked transaction
        const reorderedQueue = [...queue.slice(startIndex), ...queue.slice(0, startIndex)];
        setEditQueue(reorderedQueue);
        setEditQueueIndex(0);
        setSelectedTransaction(reorderedQueue[0]);
      }
    } else {
      // Single transaction edit
      setEditQueue([]);
      setEditQueueIndex(0);
      setSelectedTransaction(transaction);
    }
    setTaxEditorVisible(true);
  };

  const handleTaxEditorClose = () => {
    setTaxEditorVisible(false);
    setSelectedTransaction(null);
    setEditQueue([]);
    setEditQueueIndex(0);
  };

  const handleTaxEditorSuccess = () => {
    refetch();
  };

  const handleNext = () => {
    const nextIndex = editQueueIndex + 1;
    if (nextIndex < editQueue.length) {
      setEditQueueIndex(nextIndex);
      setSelectedTransaction(editQueue[nextIndex]);
    } else {
      // Finished editing all transactions
      handleTaxEditorClose();
      message.success('Finished editing all selected transactions');
    }
  };

  const handleSkip = () => {
    handleNext();
  };

  const handleExportCSV = () => {
    try {
      const { dateFormat, decimalSeparator, csvDelimiter } = preferences;

      // Helper function to format date based on user preference
      const formatDate = (dateStr: string) => {
        const date = new Date(dateStr);
        const day = String(date.getDate()).padStart(2, '0');
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const year = date.getFullYear();

        return dateFormat === 'DD-MM-YYYY'
          ? `${day}-${month}-${year}`
          : `${month}/${day}/${year}`;
      };

      // Helper function to format number based on user preference
      const formatNumber = (num: number | null | undefined) => {
        if (num === null || num === undefined || isNaN(num)) {
          return decimalSeparator === ',' ? '0,00' : '0.00';
        }
        const formatted = Number(num).toFixed(2);
        return decimalSeparator === ',' ? formatted.replace('.', ',') : formatted;
      };

      // Create CSV content from sorted transactions
      const headers = [
        'Date',
        'Description',
        'Counterparty',
        'Amount',
        'Category',
        'Tax Amount',
        'Tax Rate',
        'Tax Source',
        'Review Status',
        'Confidence'
      ];

      const csvRows = [
        headers.join(csvDelimiter),
        ...sortedTransactions.map(t => [
          formatDate(t.boekings_datum),
          `"${(t.omschrijving || '').replace(/"/g, '""')}"`,
          `"${(t.naam_rekening || '').replace(/"/g, '""')}"`,
          formatNumber(t.bedrag),
          `"${(t.category || '').replace(/"/g, '""')}"`,
          formatNumber(t.final_tax_amount),
          formatNumber(t.final_tax_rate * 100) + '%',
          t.tax_source,
          t.review_status,
          formatNumber(t.confidence * 100) + '%'
        ].join(csvDelimiter))
      ];

      const csvContent = csvRows.join('\n');
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
      const link = document.createElement('a');
      const url = URL.createObjectURL(blob);

      link.setAttribute('href', url);
      link.setAttribute('download', `transactions_${new Date().toISOString().split('T')[0]}.csv`);
      link.style.visibility = 'hidden';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      message.success(`Exported ${sortedTransactions.length} transactions to CSV`);
    } catch (error) {
      message.error('Failed to export CSV');
      console.error('CSV export error:', error);
    }
  };

  const handleExportExcel = () => {
    try {
      const { dateFormat, decimalSeparator } = preferences;

      // Helper function to format date based on user preference
      const formatDate = (dateStr: string) => {
        const date = new Date(dateStr);
        const day = String(date.getDate()).padStart(2, '0');
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const year = date.getFullYear();

        return dateFormat === 'DD-MM-YYYY'
          ? `${day}-${month}-${year}`
          : `${month}/${day}/${year}`;
      };

      // Helper function to format number based on user preference
      const formatNumber = (num: number | null | undefined) => {
        if (num === null || num === undefined || isNaN(num)) {
          return decimalSeparator === ',' ? '0,00' : '0.00';
        }
        const formatted = Number(num).toFixed(2);
        return decimalSeparator === ',' ? formatted.replace('.', ',') : formatted;
      };

      // Create HTML table for Excel
      const headers = [
        'Date',
        'Description',
        'Counterparty',
        'Amount',
        'Category',
        'Tax Amount',
        'Tax Rate',
        'Tax Source',
        'Review Status',
        'Confidence'
      ];

      let html = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">';
      html += '<head><meta charset="UTF-8"><!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet>';
      html += '<x:Name>Transactions</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet>';
      html += '</x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]--></head><body>';
      html += '<table border="1"><thead><tr>';

      headers.forEach(h => {
        html += `<th>${h}</th>`;
      });
      html += '</tr></thead><tbody>';

      sortedTransactions.forEach(t => {
        html += '<tr>';
        html += `<td>${formatDate(t.boekings_datum)}</td>`;
        html += `<td>${(t.omschrijving || '').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</td>`;
        html += `<td>${(t.naam_rekening || '').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</td>`;
        html += `<td>${formatNumber(t.bedrag)}</td>`;
        html += `<td>${(t.category || '').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</td>`;
        html += `<td>${formatNumber(t.final_tax_amount)}</td>`;
        html += `<td>${formatNumber(t.final_tax_rate * 100)}%</td>`;
        html += `<td>${t.tax_source}</td>`;
        html += `<td>${t.review_status}</td>`;
        html += `<td>${formatNumber(t.confidence * 100)}%</td>`;
        html += '</tr>';
      });

      html += '</tbody></table></body></html>';

      const blob = new Blob([html], { type: 'application/vnd.ms-excel' });
      const link = document.createElement('a');
      const url = URL.createObjectURL(blob);

      link.setAttribute('href', url);
      link.setAttribute('download', `transactions_${new Date().toISOString().split('T')[0]}.xls`);
      link.style.visibility = 'hidden';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      message.success(`Exported ${sortedTransactions.length} transactions to Excel`);
    } catch (error) {
      message.error('Failed to export Excel');
      console.error('Excel export error:', error);
    }
  };

  const handleViewDetails = (transaction: Transaction) => {
    Modal.info({
      title: 'Transaction Details',
      width: 600,
      content: (
        <div>
          <p><strong>Date:</strong> {new Date(transaction.boekings_datum).toLocaleDateString()}</p>
          <p><strong>Amount:</strong> €{Number(transaction.bedrag).toFixed(2)}</p>
          <p><strong>Description:</strong> {transaction.omschrijving}</p>
          <p><strong>Counterparty:</strong> {transaction.naam_rekening}</p>
          <p><strong>Category:</strong> {transaction.category || 'Uncategorized'}</p>
          <p><strong>Tax Amount:</strong> €{Number(transaction.final_tax_amount).toFixed(2)}</p>
          <p><strong>Tax Rate:</strong> {(Number(transaction.final_tax_rate) * 100).toFixed(2)}%</p>
          <p><strong>Tax Source:</strong> {transaction.tax_source}</p>
          <p><strong>Review Status:</strong> {transaction.review_status}</p>
          <p><strong>Confidence:</strong> {(Number(transaction.confidence) * 100).toFixed(0)}%</p>
        </div>
      ),
    });
  };

  const handleViewHistory = (transaction: Transaction) => {
    // TODO: Implement history modal
    console.log('View history for transaction:', transaction.id);
  };

  const handleFiltersChange = (newFilters: TransactionFilters) => {
    // Reset pagination when filters change
    setCurrentPage(1);
  };

  const handleSortChange = (newSortBy: string, newSortOrder: 'asc' | 'desc') => {
    setSortBy(newSortBy);
    setSortOrder(newSortOrder);
    setCurrentPage(1);
  };

  const handleApprove = async (transaction: Transaction) => {
    try {
      await transactionApi.approveTransaction(transaction.id, 'User'); // TODO: Get actual user name
      message.success(`Transaction approved successfully`);
      refetch();
    } catch (error) {
      message.error(`Failed to approve transaction: ${error}`);
    }
  };

  const handleFlag = async (transaction: Transaction) => {
    try {
      await transactionApi.flagTransaction(transaction.id, 'User'); // TODO: Get actual user name
      message.warning(`Transaction flagged for review`);
      refetch();
    } catch (error) {
      message.error(`Failed to flag transaction: ${error}`);
    }
  };

  // Calculate counts for different statuses (client-side from all data)
  const statusCounts = useMemo(() => {
    if (!response?.data) {
      return { pending: 0, approved: 0, flagged: 0, total: 0 };
    }

    const allTransactions = response.data;
    const pending = allTransactions.filter(t => ['pending', 'flagged', 'reviewing'].includes(t.review_status)).length;
    const approved = allTransactions.filter(t => t.review_status === 'approved').length;
    const flagged = allTransactions.filter(t => t.review_status === 'flagged').length;

    return {
      pending,
      approved,
      flagged,
      total: allTransactions.length,
    };
  }, [response?.data]);

  return (
    <div>
      <Typography.Title level={2}>{title}</Typography.Title>

      {/* Fancy Search Bar */}
      <Card style={{ marginBottom: 16 }}>
        <Space.Compact style={{ width: '100%' }}>
          <Select
            value={searchField}
            onChange={(value) => {
              setSearchField(value);
              setCurrentPage(1);
            }}
            style={{ width: 150 }}
          >
            <Select.Option value="all">
              <SearchOutlined /> All Fields
            </Select.Option>
            <Select.Option value="counterparty">Counterparty</Select.Option>
            <Select.Option value="description">Description</Select.Option>
            <Select.Option value="category">Category</Select.Option>
          </Select>
          <AutoComplete
            style={{ width: '100%' }}
            options={searchOptions}
            value={searchText}
            onChange={(value) => {
              setSearchText(value);
              setCurrentPage(1);
            }}
            onSelect={(value) => {
              setSearchText(value);
              setCurrentPage(1);
            }}
            filterOption={false}
          >
            <Input
              size="large"
              placeholder={
                searchField === 'all'
                  ? 'Search by counterparty, description, or category...'
                  : `Search by ${searchField}...`
              }
              prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
              suffix={
                searchText ? (
                  <CloseCircleOutlined
                    style={{ color: '#bfbfbf', cursor: 'pointer' }}
                    onClick={() => {
                      setSearchText('');
                      setCurrentPage(1);
                    }}
                  />
                ) : null
              }
              allowClear
            />
          </AutoComplete>
        </Space.Compact>
        <Row justify="space-between" align="middle" style={{ marginTop: 12 }}>
          <Col>
            {searchText && (
              <Text type="secondary">
                Showing {sortedTransactions.length} result{sortedTransactions.length !== 1 ? 's' : ''} for "{searchText}"
                {searchField !== 'all' && ` in ${searchField}`}
              </Text>
            )}
          </Col>
          <Col>
            <Space>
              <Button
                icon={<DownloadOutlined />}
                onClick={handleExportCSV}
                disabled={sortedTransactions.length === 0}
              >
                Export CSV
              </Button>
              <Button
                icon={<FileExcelOutlined />}
                onClick={handleExportExcel}
                disabled={sortedTransactions.length === 0}
                type="primary"
              >
                Export Excel
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      {/* Status Filter Buttons - Only show if enabled */}
      {showStatusFilter && (
        <Card style={{ marginBottom: 16 }}>
          <Segmented
            value={statusFilter}
            onChange={(value) => {
              setStatusFilter(value.toString());
              setCurrentPage(1);
            }}
            options={[
              {
                label: (
                  <Space>
                    <UnorderedListOutlined />
                    All ({statusCounts.total})
                  </Space>
                ),
                value: 'all',
              },
              {
                label: (
                  <Space>
                    <ClockCircleOutlined />
                    Pending Review ({statusCounts.pending})
                  </Space>
                ),
                value: 'pending',
              },
              {
                label: (
                  <Space>
                    <CheckCircleOutlined />
                    Approved ({statusCounts.approved})
                  </Space>
                ),
                value: 'approved',
              },
              {
                label: (
                  <Space>
                    <FlagOutlined />
                    Flagged
                  </Space>
                ),
                value: 'flagged',
              },
            ]}
            block
          />
        </Card>
      )}

      <Layout style={{ background: 'transparent' }}>
        <Sider width={350} style={{ background: 'transparent', marginRight: 16 }}>
          <FilterPanel
            onFiltersChange={handleFiltersChange}
            showPeriodPresets={true}
            showSavedFilters={true}
          />
        </Sider>
        <Content>
          {/* Summary Statistics */}
          {response?.aggregations && (
            <Card style={{ marginBottom: 16 }}>
              <Row gutter={16}>
                {statsConfig === 'reviewQueue' ? (
                  <>
                    <Col span={6}>
                      <Statistic
                        title="Pending Review"
                        value={response.aggregations.pending_count || 0}
                        precision={0}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Total Transactions"
                        value={response.aggregations.transaction_count || 0}
                        precision={0}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Manual Overrides"
                        value={response.aggregations.override_count || 0}
                        precision={0}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Avg Confidence"
                        value={(response.aggregations.avg_confidence || 0) * 100}
                        precision={1}
                        suffix="%"
                      />
                    </Col>
                  </>
                ) : (
                  <>
                    <Col span={6}>
                      <Statistic
                        title="Total Transactions"
                        value={response.aggregations.transaction_count || 0}
                        precision={0}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Total Incoming"
                        value={response.aggregations.total_income || 0}
                        precision={2}
                        prefix="€"
                        valueStyle={{ color: '#52c41a' }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Total Outgoing"
                        value={Math.abs(response.aggregations.total_expenses || 0)}
                        precision={2}
                        prefix="€"
                        valueStyle={{ color: '#ff4d4f' }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Net Amount"
                        value={(response.aggregations.total_income || 0) + (response.aggregations.total_expenses || 0)}
                        precision={2}
                        prefix="€"
                        valueStyle={{
                          color: ((response.aggregations.total_income || 0) + (response.aggregations.total_expenses || 0)) >= 0 ? '#52c41a' : '#ff4d4f'
                        }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Total Tax"
                        value={response.aggregations.total_tax || 0}
                        precision={2}
                        prefix="€"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="Manual Overrides"
                        value={response.aggregations.override_count || 0}
                        precision={0}
                      />
                    </Col>
                  </>
                )}
              </Row>
            </Card>
          )}

          {/* Transaction Table */}
          <Card>
            <TransactionTable
              transactions={paginatedTransactions}
              loading={isLoading}
              pagination={paginationMeta}
              sortBy={sortBy}
              sortOrder={sortOrder}
              onPageChange={handlePageChange}
              onSortChange={handleSortChange}
              onViewDetails={handleViewDetails}
              onEditTax={handleEditTax}
              onViewHistory={handleViewHistory}
              onApprove={handleApprove}
              onFlag={handleFlag}
              showSelection={showBulkSelection}
            />
          </Card>
        </Content>
      </Layout>

      {/* Tax Editor Modal */}
      <TaxEditor
        visible={taxEditorVisible}
        transaction={selectedTransaction}
        onClose={handleTaxEditorClose}
        onSuccess={handleTaxEditorSuccess}
        onNext={editQueue.length > 0 ? handleNext : undefined}
        onSkip={editQueue.length > 0 ? handleSkip : undefined}
        hasNext={editQueue.length > 0 && editQueueIndex < editQueue.length - 1}
        currentIndex={editQueue.length > 0 ? editQueueIndex : undefined}
        totalCount={editQueue.length > 0 ? editQueue.length : undefined}
      />
    </div>
  );
};

export default TransactionListView;
