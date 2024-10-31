import React, { useState, useMemo } from 'react';
import { Typography, Card, Space, Statistic, Row, Col, Modal, Layout, message, Segmented } from 'antd';
import { CheckCircleOutlined, ClockCircleOutlined, FlagOutlined, UnorderedListOutlined } from '@ant-design/icons';
import { useTransactions } from '@/hooks/useTransactions';
import { useFilterStore } from '@/stores/filterStore';
import { useUserStore } from '@/stores/userStore';
import TransactionTable from '@/components/transactions/TransactionTable';
import TaxEditor from '@/components/transactions/TaxEditor';
import FilterPanel from '@/components/common/FilterPanel';
import type { Transaction, PaginationParams, TransactionFilters } from '@/types/api';
import { transactionApi } from '@/lib/api';

const { Sider, Content } = Layout;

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
  const { filters } = useFilterStore();
  const { preferences } = useUserStore();
  const [pagination, setPagination] = useState<PaginationParams>({
    page: 1,
    limit: preferences.defaultPageSize,
    sort_by: preferences.defaultSortBy,
    sort_order: preferences.defaultSortOrder,
  });
  const [selectedTransaction, setSelectedTransaction] = useState<Transaction | null>(null);
  const [taxEditorVisible, setTaxEditorVisible] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string>(defaultStatusFilter);

  // Apply status filter
  const transactionFilters = useMemo(() => {
    const baseFilters = { ...filters };

    // If fixedReviewStatus is provided, always use it (for ReviewQueue)
    if (fixedReviewStatus) {
      baseFilters.review_status = fixedReviewStatus;
    } else if (showStatusFilter) {
      // Otherwise apply dynamic status filter (for Transactions page)
      if (statusFilter === 'approved') {
        baseFilters.review_status = ['approved'];
      } else if (statusFilter === 'pending') {
        baseFilters.review_status = ['pending', 'flagged', 'reviewing'];
      } else if (statusFilter === 'flagged') {
        baseFilters.review_status = ['flagged'];
      }
      // 'all' means no status filter
    }

    return baseFilters;
  }, [filters, statusFilter, showStatusFilter, fixedReviewStatus]);

  const {
    data: response,
    isLoading,
    refetch,
  } = useTransactions(transactionFilters, pagination);

  const handlePageChange = (page: number, pageSize: number) => {
    setPagination((prev) => ({ ...prev, page, limit: pageSize }));
  };

  const handleEditTax = (transaction: Transaction) => {
    setSelectedTransaction(transaction);
    setTaxEditorVisible(true);
  };

  const handleTaxEditorClose = () => {
    setTaxEditorVisible(false);
    setSelectedTransaction(null);
  };

  const handleTaxEditorSuccess = () => {
    refetch();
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
    setPagination((prev) => ({ ...prev, page: 1 }));
  };

  const handleSortChange = (sortBy: string, sortOrder: 'asc' | 'desc') => {
    setPagination((prev) => ({ ...prev, sort_by: sortBy, sort_order: sortOrder, page: 1 }));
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

  // Calculate counts for different statuses
  const statusCounts = useMemo(() => {
    if (!response?.aggregations) return { pending: 0, approved: 0, flagged: 0, total: 0 };

    const agg = response.aggregations;
    return {
      pending: agg.pending_count || 0,
      approved: (agg.transaction_count || 0) - (agg.pending_count || 0),
      flagged: 0, // TODO: Add flagged count to aggregations
      total: agg.transaction_count || 0,
    };
  }, [response]);

  return (
    <div>
      <Typography.Title level={2}>{title}</Typography.Title>

      {/* Status Filter Buttons - Only show if enabled */}
      {showStatusFilter && (
        <Card style={{ marginBottom: 16 }}>
          <Segmented
            value={statusFilter}
            onChange={(value) => {
              setStatusFilter(value.toString());
              setPagination((prev) => ({ ...prev, page: 1 }));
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
                        title="Total Amount"
                        value={response.aggregations.total_amount || 0}
                        precision={2}
                        prefix="€"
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
              transactions={response?.data || []}
              loading={isLoading}
              pagination={response?.pagination}
              sortBy={pagination.sort_by}
              sortOrder={pagination.sort_order}
              onPageChange={handlePageChange}
              onSortChange={handleSortChange}
              onViewDetails={handleViewDetails}
              onEditTax={handleEditTax}
              onViewHistory={handleViewHistory}
              onApprove={handleApprove}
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
      />
    </div>
  );
};

export default TransactionListView;
