import React, { useState } from 'react';
import { Table, Tag, Typography, Button, Space, Tooltip, Checkbox } from 'antd';
import { EyeOutlined, EditOutlined, HistoryOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import { useTransactionStore } from '@/stores/transactionStore';
import type { Transaction, PaginationMeta } from '@/types/api';

const { Text } = Typography;

interface TransactionTableProps {
  transactions: Transaction[];
  loading?: boolean;
  pagination?: PaginationMeta;
  onPageChange?: (page: number, pageSize: number) => void;
  onViewDetails?: (transaction: Transaction) => void;
  onEditTax?: (transaction: Transaction) => void;
  onViewHistory?: (transaction: Transaction) => void;
  showSelection?: boolean;
}

const TransactionTable: React.FC<TransactionTableProps> = ({
  transactions,
  loading = false,
  pagination,
  onPageChange,
  onViewDetails,
  onEditTax,
  onViewHistory,
  showSelection = false,
}) => {
  const { selectedTransactions, toggleTransaction, setSelectedTransactions } = useTransactionStore();

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'error';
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
    ...(showSelection
      ? [
          {
            title: (
              <Checkbox
                indeterminate={
                  selectedTransactions.length > 0 &&
                  selectedTransactions.length < transactions.length
                }
                checked={
                  transactions.length > 0 && selectedTransactions.length === transactions.length
                }
                onChange={(e) => {
                  if (e.target.checked) {
                    setSelectedTransactions(transactions.map((t) => t.id));
                  } else {
                    setSelectedTransactions([]);
                  }
                }}
              />
            ),
            dataIndex: 'id',
            width: 50,
            render: (_: any, record: Transaction) => (
              <Checkbox
                checked={selectedTransactions.includes(record.id)}
                onChange={() => toggleTransaction(record.id)}
              />
            ),
          },
        ]
      : []),
    {
      title: 'Date',
      dataIndex: 'boekings_datum',
      key: 'date',
      width: 120,
      render: (date: string) => dayjs(date).format('DD/MM/YYYY'),
      sorter: true,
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
        <Tag color={getConfidenceColor(confidence)}>
          {(confidence * 100).toFixed(0)}%
        </Tag>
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
      width: 120,
      fixed: 'right',
      render: (_: any, record: Transaction) => (
        <Space size="small">
          <Tooltip title="View Details">
            <Button
              type="text"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => onViewDetails?.(record)}
            />
          </Tooltip>
          <Tooltip title="Edit Tax">
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              onClick={() => onEditTax?.(record)}
            />
          </Tooltip>
          <Tooltip title="View History">
            <Button
              type="text"
              size="small"
              icon={<HistoryOutlined />}
              onClick={() => onViewHistory?.(record)}
            />
          </Tooltip>
        </Space>
      ),
    },
  ];

  return (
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
              onChange: onPageChange,
            }
          : false
      }
      rowSelection={
        showSelection
          ? {
              selectedRowKeys: selectedTransactions,
              onChange: (keys) => setSelectedTransactions(keys as number[]),
            }
          : undefined
      }
      size="small"
    />
  );
};

export default TransactionTable;