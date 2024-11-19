import React, { useState } from 'react';
import { Table, Tag, Typography, Button, Space, Tooltip, Checkbox, Progress, Badge } from 'antd';
import { EyeOutlined, EditOutlined, HistoryOutlined, EditTwoTone, CheckOutlined, FlagOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import { useTransactionStore } from '@/stores/transactionStore';
import type { Transaction, PaginationMeta } from '@/types/api';
import TaxHistoryModal from './TaxHistoryModal';
import BulkTaxEditor from './BulkTaxEditor';

const { Text } = Typography;

interface TransactionTableProps {
  transactions: Transaction[];
  loading?: boolean;
  pagination?: PaginationMeta;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
  onPageChange?: (page: number, pageSize: number) => void;
  onSortChange?: (sortBy: string, sortOrder: 'asc' | 'desc') => void;
  onViewDetails?: (transaction: Transaction) => void;
  onEditTax?: (transaction: Transaction) => void;
  onViewHistory?: (transaction: Transaction) => void;
  onApprove?: (transaction: Transaction) => void;
  onFlag?: (transaction: Transaction) => void;
  showSelection?: boolean;
}

const TransactionTable: React.FC<TransactionTableProps> = ({
  transactions,
  loading = false,
  pagination,
  sortBy,
  sortOrder,
  onPageChange,
  onSortChange,
  onViewDetails,
  onEditTax,
  onViewHistory,
  onApprove,
  onFlag,
  showSelection = false,
}) => {
  const { selectedTransactions, toggleTransaction, setSelectedTransactions } = useTransactionStore();
  const [historyModalVisible, setHistoryModalVisible] = useState(false);
  const [bulkEditorVisible, setBulkEditorVisible] = useState(false);
  const [selectedTransactionForHistory, setSelectedTransactionForHistory] = useState<Transaction | null>(null);
  const [taxHistory, setTaxHistory] = useState<any[]>([]);
  const [lastSelectedIndex, setLastSelectedIndex] = useState<number | null>(null);

  // Track previous sort to detect actual changes
  const [prevSort, setPrevSort] = useState<{ sortBy?: string; sortOrder?: 'asc' | 'desc' }>({
    sortBy,
    sortOrder,
  });

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return '#52c41a';
    if (confidence >= 0.6) return '#faad14';
    return '#ff4d4f';
  };

  const getConfidenceStatus = (confidence: number) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'exception';
  };

  const handleViewHistory = (transaction: Transaction) => {
    setSelectedTransactionForHistory(transaction);
    // TODO: Fetch tax history from API
    setTaxHistory([]);
    setHistoryModalVisible(true);
    onViewHistory?.(transaction);
  };

  const handleBulkEdit = () => {
    setBulkEditorVisible(true);
  };

  const handleRowClick = (record: Transaction, index: number, event: React.MouseEvent) => {
    if (!showSelection) return;

    const recordId = record.id;

    if (event.shiftKey && lastSelectedIndex !== null) {
      // Shift+Click: Select range
      const start = Math.min(lastSelectedIndex, index);
      const end = Math.max(lastSelectedIndex, index);
      const rangeIds = transactions.slice(start, end + 1).map(t => t.id);

      // Merge with existing selections
      const newSelection = Array.from(new Set([...selectedTransactions, ...rangeIds]));
      setSelectedTransactions(newSelection);
    } else if (event.ctrlKey || event.metaKey) {
      // Ctrl/Cmd+Click: Toggle individual
      if (selectedTransactions.includes(recordId)) {
        setSelectedTransactions(selectedTransactions.filter(id => id !== recordId));
      } else {
        setSelectedTransactions([...selectedTransactions, recordId]);
      }
      setLastSelectedIndex(index);
    } else {
      // Regular click: Select only this one (if checkboxes are shown)
      // Don't interfere with normal clicking
      return;
    }
  };

  const getTaxSourceTag = (source: string) => {
    switch (source) {
      case 'calculated':
        return <Tag color="green">Calculated</Tag>;
      case 'manual_override':
        return <Tag color="orange">Manual Override</Tag>;
      default:
        return <Tag color="gray">Unknown</Tag>;
    }
  };

  const getReviewStatusTag = (status: string) => {
    const statusConfig = {
      pending: { color: 'orange', text: 'Pending' },
      flagged: { color: 'red', text: 'Flagged' },
      reviewing: { color: 'blue', text: 'Reviewing' },
      approved: { color: 'green', text: 'Approved' },
      rejected: { color: 'volcano', text: 'Rejected' },
    };

    const config = statusConfig[status as keyof typeof statusConfig] || {
      color: 'default',
      text: status,
    };

    return <Tag color={config.color}>{config.text}</Tag>;
  };

  const columns: ColumnsType<Transaction> = [
    {
      title: 'Date',
      dataIndex: 'boekings_datum',
      key: 'date',
      width: 120,
      render: (date: string) => dayjs(date).format('DD/MM/YYYY'),
      sorter: true,
      sortOrder: sortBy === 'boekings_datum' ? (sortOrder === 'asc' ? 'ascend' : 'descend') : null,
    },
    {
      title: 'Description',
      dataIndex: 'omschrijving',
      key: 'description',
      ellipsis: {
        showTitle: false,
      },
      render: (text: string) => (
        <Tooltip title={text}>
          <Text style={{ maxWidth: 200 }}>{text}</Text>
        </Tooltip>
      ),
      sorter: true,
      sortOrder: sortBy === 'omschrijving' ? (sortOrder === 'asc' ? 'ascend' : 'descend') : null,
    },
    {
      title: 'Counterparty',
      dataIndex: 'naam_rekening',
      key: 'counterparty',
      width: 150,
      ellipsis: {
        showTitle: false,
      },
      render: (text: string) => (
        <Tooltip title={text}>
          <Text style={{ maxWidth: 150 }}>{text}</Text>
        </Tooltip>
      ),
      sorter: true,
      sortOrder: sortBy === 'naam_rekening' ? (sortOrder === 'asc' ? 'ascend' : 'descend') : null,
    },
    {
      title: 'Amount',
      dataIndex: 'bedrag',
      key: 'amount',
      width: 120,
      align: 'right',
      render: (amount: number) => (
        <Text strong style={{ color: amount >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {formatCurrency(amount)}
        </Text>
      ),
      sorter: true,
      sortOrder: sortBy === 'bedrag' ? (sortOrder === 'asc' ? 'ascend' : 'descend') : null,
    },
    {
      title: 'Tax Amount',
      dataIndex: 'final_tax_amount',
      key: 'tax_amount',
      width: 120,
      align: 'right',
      render: (amount: number, record: Transaction) => (
        <div>
          <Text strong className={`tax-amount ${record.tax_source}`}>
            {formatCurrency(amount)}
          </Text>
          <br />
          <Text type="secondary" style={{ fontSize: '12px' }}>
            {(record.final_tax_rate * 100).toFixed(1)}%
          </Text>
        </div>
      ),
    },
    {
      title: 'Tax Source',
      dataIndex: 'tax_source',
      key: 'tax_source',
      width: 120,
      render: (source: string) => getTaxSourceTag(source),
    },
    {
      title: 'Status',
      dataIndex: 'review_status',
      key: 'status',
      width: 100,
      render: (status: string) => getReviewStatusTag(status),
    },
    {
      title: 'Confidence',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 100,
      align: 'center',
      render: (confidence: number) => (
        <Tooltip title={`AI confidence: ${(confidence * 100).toFixed(1)}%`}>
          <Progress
            type="circle"
            percent={confidence * 100}
            size={32}
            status={getConfidenceStatus(confidence)}
            strokeColor={getConfidenceColor(confidence)}
            format={(percent) => `${percent?.toFixed(0)}%`}
          />
        </Tooltip>
      ),
    },
    {
      title: 'Category',
      dataIndex: 'category',
      key: 'category',
      width: 120,
      render: (category: string) => category && <Tag>{category}</Tag>,
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 200,
      fixed: 'right',
      render: (_: any, record: Transaction) => (
        <Space size="small">
          {onApprove && record.review_status !== 'approved' && (
            <Tooltip title="Approve">
              <Button
                type="primary"
                size="small"
                icon={<CheckOutlined />}
                onClick={() => onApprove(record)}
              />
            </Tooltip>
          )}
          {onFlag && record.review_status !== 'flagged' && (
            <Tooltip title="Flag for Review">
              <Button
                type="text"
                size="small"
                danger
                icon={<FlagOutlined />}
                onClick={() => onFlag(record)}
              />
            </Tooltip>
          )}
          <Tooltip title="Edit Tax">
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              onClick={() => onEditTax?.(record)}
            />
          </Tooltip>
          <Tooltip title="View Details">
            <Button
              type="text"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => onViewDetails?.(record)}
            />
          </Tooltip>
          <Tooltip title="View History">
            <Button
              type="text"
              size="small"
              icon={<HistoryOutlined />}
              onClick={() => handleViewHistory(record)}
            />
          </Tooltip>
        </Space>
      ),
    },
  ];

  return (
    <>
      {showSelection && (
        <div style={{ marginBottom: 16, padding: '12px 16px', backgroundColor: '#f0f2f5', borderRadius: 6 }}>
          <Space split={<span style={{ color: '#d9d9d9' }}>|</span>}>
            {selectedTransactions.length > 0 ? (
              <>
                <Text strong>{selectedTransactions.length} transaction(s) selected</Text>
                <Button
                  icon={<EditTwoTone />}
                  onClick={handleBulkEdit}
                  type="primary"
                  size="small"
                >
                  Bulk Edit Tax
                </Button>
                <Button
                  onClick={() => setSelectedTransactions([])}
                  size="small"
                >
                  Clear Selection
                </Button>
              </>
            ) : (
              <>
                <Text type="secondary">Selection mode: Click checkboxes, or use Shift+Click for ranges, Ctrl/Cmd+Click for individual items</Text>
                <Button
                  onClick={() => setSelectedTransactions(transactions.map(t => t.id))}
                  size="small"
                >
                  Select All on Page
                </Button>
              </>
            )}
          </Space>
        </div>
      )}

      <Table
      columns={columns}
      dataSource={transactions}
      loading={loading}
      rowKey="id"
      className="transaction-table"
      scroll={{ x: 1200 }}
      pagination={
        pagination
          ? {
              current: pagination.current_page,
              pageSize: pagination.per_page,
              total: pagination.total_items,
              showSizeChanger: true,
              showQuickJumper: true,
              showTotal: (total, range) =>
                `${range[0]}-${range[1]} of ${total} transactions`,
            }
          : false
      }
      rowSelection={
        showSelection
          ? {
              selectedRowKeys: selectedTransactions,
              onChange: (keys) => {
                setSelectedTransactions(keys as number[]);
                // Update last selected index when using checkboxes
                if (keys.length > 0) {
                  const lastKey = keys[keys.length - 1];
                  const index = transactions.findIndex(t => t.id === lastKey);
                  if (index !== -1) setLastSelectedIndex(index);
                }
              },
            }
          : undefined
      }
      onRow={(record, index) => ({
        onClick: (event) => {
          if (index !== undefined) {
            handleRowClick(record, index, event);
          }
        },
      })}
      onChange={(paginationParam, __, sorter: any) => {
        // Handle pagination changes
        if (paginationParam && onPageChange) {
          onPageChange(paginationParam.current || 1, paginationParam.pageSize || 50);
        }

        // Handle sorting - only if sort actually changed
        if (sorter && sorter.order && sorter.column && onSortChange) {
          // Map column keys to backend field names
          const fieldMap: Record<string, string> = {
            'date': 'boekings_datum',
            'description': 'omschrijving',
            'counterparty': 'naam_rekening',
            'amount': 'bedrag',
          };
          const newSortBy = fieldMap[sorter.columnKey] || sorter.columnKey;
          const newSortOrder = sorter.order === 'ascend' ? 'asc' : 'desc';

          // Only trigger onSortChange if sort actually changed
          if (newSortBy !== prevSort.sortBy || newSortOrder !== prevSort.sortOrder) {
            setPrevSort({ sortBy: newSortBy, sortOrder: newSortOrder });
            onSortChange(newSortBy, newSortOrder);
          }
        }
      }}
      size="small"
    />

      <TaxHistoryModal
        visible={historyModalVisible}
        transaction={selectedTransactionForHistory}
        taxHistory={taxHistory}
        onClose={() => {
          setHistoryModalVisible(false);
          setSelectedTransactionForHistory(null);
        }}
      />

      <BulkTaxEditor
        visible={bulkEditorVisible}
        selectedTransactions={transactions.filter(t => selectedTransactions.includes(t.id))}
        onClose={() => setBulkEditorVisible(false)}
        onSuccess={() => {
          setBulkEditorVisible(false);
          setSelectedTransactions([]);
          // TODO: Refresh data
        }}
      />
    </>
  );
};

export default TransactionTable;