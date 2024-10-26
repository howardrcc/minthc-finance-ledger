import React, { useState, useMemo } from 'react';
import { Typography, Card, Space, Statistic, Row, Col, Modal, Layout, message } from 'antd';
import { useReviewQueue } from '@/hooks/useTransactions';
import { useFilterStore } from '@/stores/filterStore';
import { useUserStore } from '@/stores/userStore';
import TransactionTable from '@/components/transactions/TransactionTable';
import TaxEditor from '@/components/transactions/TaxEditor';
import FilterPanel from '@/components/common/FilterPanel';
import type { Transaction, PaginationParams, TransactionFilters } from '@/types/api';
import { transactionApi } from '@/lib/api';

const { Sider, Content } = Layout;

const { Title } = Typography;

const ReviewQueue: React.FC = () => {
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

  // Override filters for review queue (only pending/flagged/reviewing)
  const reviewFilters = useMemo(() => ({
    ...filters,
    review_status: ['pending', 'flagged', 'reviewing'],
  }), [filters]);

  const {
    data: response,
    isLoading,
    refetch,
  } = useReviewQueue(reviewFilters, pagination);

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
      refetch(); // Refresh the list
    } catch (error) {
      message.error(`Failed to approve transaction: ${error}`);
    }
  };

  return (
    <div>
      <Title level={2}>Tax Review Queue</Title>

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
          {response && (
            <Card style={{ marginBottom: 16 }}>
              <Row gutter={16}>
                <Col span={6}>
                  <Statistic
                    title="Pending Review"
                    value={response.aggregations.pending_count}
                    precision={0}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="Total Transactions"
                    value={response.aggregations.transaction_count}
                    precision={0}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="Manual Overrides"
                    value={response.aggregations.override_count}
                    precision={0}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="Avg Confidence"
                    value={response.aggregations.avg_confidence * 100}
                    precision={1}
                    suffix="%"
                  />
                </Col>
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
              showSelection={true}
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

export default ReviewQueue;