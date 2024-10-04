import React from 'react';
import {
  Modal,
  Timeline,
  Typography,
  Card,
  Row,
  Col,
  Tag,
  Space,
  Empty,
} from 'antd';
import {
  ClockCircleOutlined,
  UserOutlined,
  EditOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { Transaction } from '@/types/api';

const { Title, Text } = Typography;

interface TaxChange {
  id: number;
  transaction_id: number;
  old_amount: number;
  new_amount: number;
  old_rate: number;
  new_rate: number;
  changed_by: string;
  changed_at: string;
  change_reason: string;
  change_type: 'create' | 'update' | 'delete';
}

interface TaxHistoryModalProps {
  visible: boolean;
  transaction: Transaction | null;
  taxHistory: TaxChange[];
  onClose: () => void;
}

const TaxHistoryModal: React.FC<TaxHistoryModalProps> = ({
  visible,
  transaction,
  taxHistory,
  onClose,
}) => {
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const getChangeTypeColor = (type: string) => {
    switch (type) {
      case 'create':
        return 'green';
      case 'update':
        return 'blue';
      case 'delete':
        return 'red';
      default:
        return 'default';
    }
  };

  const getChangeTypeIcon = (type: string) => {
    switch (type) {
      case 'create':
        return <EditOutlined style={{ color: '#52c41a' }} />;
      case 'update':
        return <EditOutlined style={{ color: '#1890ff' }} />;
      case 'delete':
        return <DeleteOutlined style={{ color: '#ff4d4f' }} />;
      default:
        return <ClockCircleOutlined />;
    }
  };

  const renderTimelineItem = (change: TaxChange) => {
    const amountChange = change.new_amount - change.old_amount;
    const rateChange = change.new_rate - change.old_rate;

    return (
      <Timeline.Item
        key={change.id}
        dot={getChangeTypeIcon(change.change_type)}
      >
        <Card size="small" style={{ marginBottom: 8 }}>
          <Row gutter={[16, 8]}>
            <Col span={24}>
              <Space>
                <Tag color={getChangeTypeColor(change.change_type)}>
                  {change.change_type.toUpperCase()}
                </Tag>
                <Text type="secondary">{formatDate(change.changed_at)}</Text>
                <Text type="secondary">
                  <UserOutlined /> {change.changed_by}
                </Text>
              </Space>
            </Col>

            <Col span={12}>
              <div style={{ marginBottom: 4 }}>
                <Text strong>Tax Amount:</Text>
              </div>
              <div>
                <Text delete={change.change_type === 'delete'}>
                  {formatCurrency(change.old_amount)}
                </Text>
                {change.change_type !== 'delete' && (
                  <>
                    <Text> → </Text>
                    <Text strong style={{ color: amountChange >= 0 ? '#cf1322' : '#389e0d' }}>
                      {formatCurrency(change.new_amount)}
                    </Text>
                  </>
                )}
              </div>
              {Math.abs(amountChange) > 0.01 && change.change_type !== 'delete' && (
                <div>
                  <Text type="secondary" style={{ fontSize: '12px' }}>
                    Change: {amountChange >= 0 ? '+' : ''}{formatCurrency(amountChange)}
                  </Text>
                </div>
              )}
            </Col>

            <Col span={12}>
              <div style={{ marginBottom: 4 }}>
                <Text strong>Tax Rate:</Text>
              </div>
              <div>
                <Text delete={change.change_type === 'delete'}>
                  {(change.old_rate * 100).toFixed(2)}%
                </Text>
                {change.change_type !== 'delete' && (
                  <>
                    <Text> → </Text>
                    <Text strong style={{ color: rateChange >= 0 ? '#cf1322' : '#389e0d' }}>
                      {(change.new_rate * 100).toFixed(2)}%
                    </Text>
                  </>
                )}
              </div>
              {Math.abs(rateChange) > 0.0001 && change.change_type !== 'delete' && (
                <div>
                  <Text type="secondary" style={{ fontSize: '12px' }}>
                    Change: {rateChange >= 0 ? '+' : ''}{(rateChange * 100).toFixed(2)}%
                  </Text>
                </div>
              )}
            </Col>

            {change.change_reason && (
              <Col span={24}>
                <div style={{ marginTop: 8, padding: '8px 12px', backgroundColor: '#f5f5f5', borderRadius: 4 }}>
                  <Text type="secondary" style={{ fontSize: '12px' }}>Reason:</Text>
                  <br />
                  <Text style={{ fontSize: '13px' }}>{change.change_reason}</Text>
                </div>
              </Col>
            )}
          </Row>
        </Card>
      </Timeline.Item>
    );
  };

  if (!transaction) return null;

  return (
    <Modal
      title={
        <Space>
          <ClockCircleOutlined />
          Tax Change History
        </Space>
      }
      open={visible}
      onCancel={onClose}
      footer={null}
      width={700}
    >
      <Card size="small" style={{ marginBottom: 16 }}>
        <Row gutter={16}>
          <Col span={12}>
            <Text strong>Transaction: </Text>
            <Text>{transaction.omschrijving}</Text>
          </Col>
          <Col span={12}>
            <Text strong>Date: </Text>
            <Text>{new Date(transaction.boekings_datum).toLocaleDateString()}</Text>
          </Col>
          <Col span={12} style={{ marginTop: 8 }}>
            <Text strong>Amount: </Text>
            <Text>{formatCurrency(transaction.bedrag)}</Text>
          </Col>
          <Col span={12} style={{ marginTop: 8 }}>
            <Text strong>Current Tax: </Text>
            <Text>{formatCurrency(transaction.final_tax_amount)}</Text>
          </Col>
        </Row>
      </Card>

      <Title level={5}>Change History</Title>

      {taxHistory.length === 0 ? (
        <Empty
          description="No tax changes recorded"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        />
      ) : (
        <Timeline mode="left" style={{ marginTop: 16 }}>
          {taxHistory
            .sort((a, b) => new Date(b.changed_at).getTime() - new Date(a.changed_at).getTime())
            .map(renderTimelineItem)}
        </Timeline>
      )}
    </Modal>
  );
};

export default TaxHistoryModal;