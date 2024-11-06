import React, { useState } from 'react';
import {
  Modal,
  Form,
  InputNumber,
  Input,
  Button,
  Space,
  Typography,
  Table,
  Card,
  Row,
  Col,
  Alert,
  Progress,
  Statistic,
  Select,
  Checkbox,
} from 'antd';
import {
  SaveOutlined,
  CalculatorOutlined,
  EditTwoTone,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import { useCreateTaxOverride } from '@/hooks/useTransactions';
import { useUserStore } from '@/stores/userStore';
import { useCategories } from '@/hooks/useCategories';
import { transactionApi } from '@/lib/api';
import type { Transaction, TaxOverrideRequest } from '@/types/api';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Option } = Select;

interface BulkTaxEditorProps {
  visible: boolean;
  selectedTransactions: Transaction[];
  onClose: () => void;
  onSuccess?: () => void;
}

interface BulkOperation {
  type: 'set_rate' | 'set_amount' | 'adjust_percentage' | 'apply_rule';
  value: number;
  reason: string;
  category: string;
  applyToAll: boolean;
  selectedIds?: number[];
}

const BulkTaxEditor: React.FC<BulkTaxEditorProps> = ({
  visible,
  selectedTransactions,
  onClose,
  onSuccess,
}) => {
  const [form] = Form.useForm();
  const [operation, setOperation] = useState<BulkOperation>({
    type: 'set_rate',
    value: 21,
    reason: '',
    category: '',
    applyToAll: true,
    selectedIds: [],
  });
  const [preview, setPreview] = useState<{
    transaction: Transaction;
    newAmount: number;
    newRate: number;
    change: number;
  }[]>([]);
  const [showPreview, setShowPreview] = useState(false);

  const { username } = useUserStore();
  const { data: categories, isLoading: categoriesLoading } = useCategories(false);
  const createOverride = useCreateTaxOverride();

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const calculateNewValues = (transaction: Transaction, op: BulkOperation) => {
    let newRate = transaction.final_tax_rate;
    let newAmount = transaction.final_tax_amount;

    switch (op.type) {
      case 'set_rate':
        newRate = op.value / 100;
        newAmount = Math.abs(transaction.bedrag) * newRate;
        break;
      case 'set_amount':
        newAmount = op.value;
        newRate = Math.abs(transaction.bedrag) > 0 ? newAmount / Math.abs(transaction.bedrag) : 0;
        break;
      case 'adjust_percentage':
        newAmount = transaction.final_tax_amount * (1 + op.value / 100);
        newRate = Math.abs(transaction.bedrag) > 0 ? newAmount / Math.abs(transaction.bedrag) : 0;
        break;
    }

    return { newRate, newAmount };
  };

  const generatePreview = () => {
    const previewData = selectedTransactions.map(transaction => {
      const { newRate, newAmount } = calculateNewValues(transaction, operation);
      const change = newAmount - transaction.final_tax_amount;

      return {
        transaction,
        newAmount,
        newRate,
        change,
      };
    });

    setPreview(previewData);
    setShowPreview(true);
  };

  const handleSubmit = async () => {
    if (!operation.reason.trim()) {
      return;
    }

    try {
      // Apply tax overrides
      const overridePromises = preview.map(({ transaction, newAmount, newRate }) => {
        const overrideData: TaxOverrideRequest = {
          override_amount: newAmount,
          override_rate: newRate,
          override_reason: operation.reason,
          created_by: username,
          category: operation.category || null,
        };

        return createOverride.mutateAsync({
          transactionId: transaction.id,
          data: overrideData,
        });
      });

      await Promise.all(overridePromises);

      // Approve all transactions after saving tax overrides
      const approvePromises = preview.map(({ transaction }) =>
        transactionApi.approveTransaction(transaction.id, username)
      );

      await Promise.all(approvePromises);

      onSuccess?.();
      onClose();
    } catch (error) {
      console.error('Failed to apply bulk tax overrides:', error);
    }
  };

  const totalImpact = preview.reduce((sum, item) => sum + item.change, 0);
  const positiveChanges = preview.filter(item => item.change > 0).length;
  const negativeChanges = preview.filter(item => item.change < 0).length;

  const previewColumns = [
    {
      title: 'Description',
      dataIndex: ['transaction', 'omschrijving'],
      key: 'description',
      width: 200,
      ellipsis: true,
    },
    {
      title: 'Amount',
      dataIndex: ['transaction', 'bedrag'],
      key: 'amount',
      render: (amount: number) => formatCurrency(amount),
      width: 100,
    },
    {
      title: 'Current Tax',
      dataIndex: ['transaction', 'final_tax_amount'],
      key: 'currentTax',
      render: (amount: number) => formatCurrency(amount),
      width: 100,
    },
    {
      title: 'New Tax',
      dataIndex: 'newAmount',
      key: 'newTax',
      render: (amount: number) => formatCurrency(amount),
      width: 100,
    },
    {
      title: 'Change',
      dataIndex: 'change',
      key: 'change',
      render: (change: number) => (
        <Text style={{ color: change >= 0 ? '#cf1322' : '#389e0d' }}>
          {change >= 0 ? '+' : ''}{formatCurrency(change)}
        </Text>
      ),
      width: 100,
    },
    {
      title: 'New Rate',
      dataIndex: 'newRate',
      key: 'newRate',
      render: (rate: number) => `${(rate * 100).toFixed(2)}%`,
      width: 80,
    },
  ];

  return (
    <Modal
      title={
        <Space>
          <EditTwoTone />
          Bulk Tax Override ({selectedTransactions.length} transactions)
        </Space>
      }
      open={visible}
      onCancel={onClose}
      width={1000}
      footer={null}
    >
      <Row gutter={[24, 16]}>
        <Col span={24}>
          <Alert
            message="Bulk Tax Operation"
            description="Apply tax overrides to multiple transactions simultaneously. All changes will be logged for audit purposes."
            type="info"
            showIcon
            style={{ marginBottom: 16 }}
          />
        </Col>

        <Col span={12}>
          <Card title="Operation Configuration" size="small">
            <Form form={form} layout="vertical">
              <Form.Item label="Operation Type">
                <Select
                  value={operation.type}
                  onChange={(value) => setOperation({ ...operation, type: value })}
                >
                  <Option value="set_rate">Set Tax Rate</Option>
                  <Option value="set_amount">Set Fixed Amount</Option>
                  <Option value="adjust_percentage">Adjust by Percentage</Option>
                </Select>
              </Form.Item>

              <Form.Item
                label={
                  operation.type === 'set_rate' ? 'Tax Rate (%)' :
                  operation.type === 'set_amount' ? 'Tax Amount (€)' :
                  'Adjustment (%)'
                }
              >
                <InputNumber
                  style={{ width: '100%' }}
                  value={operation.value}
                  onChange={(value) => setOperation({ ...operation, value: value || 0 })}
                  precision={operation.type === 'set_rate' ? 2 : operation.type === 'set_amount' ? 2 : 1}
                  min={operation.type === 'adjust_percentage' ? -100 : 0}
                  max={operation.type === 'set_rate' ? 100 : undefined}
                  addonAfter={
                    operation.type === 'set_rate' ? '%' :
                    operation.type === 'set_amount' ? '€' : '%'
                  }
                />
              </Form.Item>

              {operation.type === 'set_rate' && (
                <Row gutter={8}>
                  <Col span={6}>
                    <Button size="small" onClick={() => setOperation({ ...operation, value: 21 })}>
                      21%
                    </Button>
                  </Col>
                  <Col span={6}>
                    <Button size="small" onClick={() => setOperation({ ...operation, value: 9 })}>
                      9%
                    </Button>
                  </Col>
                  <Col span={6}>
                    <Button size="small" onClick={() => setOperation({ ...operation, value: 6 })}>
                      6%
                    </Button>
                  </Col>
                  <Col span={6}>
                    <Button size="small" onClick={() => setOperation({ ...operation, value: 0 })}>
                      0%
                    </Button>
                  </Col>
                </Row>
              )}

              <Form.Item label="Category">
                <Select
                  value={operation.category}
                  onChange={(value) => setOperation({ ...operation, category: value })}
                  placeholder="Select a category (optional)"
                  allowClear
                  showSearch
                  loading={categoriesLoading}
                  optionFilterProp="children"
                >
                  {categories?.map(cat => (
                    <Option key={cat.id} value={cat.name}>
                      <Space>
                        {cat.color && (
                          <div
                            style={{
                              width: 10,
                              height: 10,
                              borderRadius: '50%',
                              backgroundColor: cat.color,
                              display: 'inline-block',
                            }}
                          />
                        )}
                        {cat.icon && <span>{cat.icon}</span>}
                        {cat.name}
                      </Space>
                    </Option>
                  ))}
                </Select>
              </Form.Item>

              <Form.Item
                label="Reason for Change"
                rules={[{ required: true, message: 'Please provide a reason' }]}
              >
                <TextArea
                  rows={3}
                  value={operation.reason}
                  onChange={(e) => setOperation({ ...operation, reason: e.target.value })}
                  placeholder="Explain the reason for this bulk tax override..."
                />
              </Form.Item>

              <Space>
                <Button
                  icon={<CalculatorOutlined />}
                  onClick={generatePreview}
                  disabled={!operation.reason.trim()}
                >
                  Generate Preview
                </Button>
              </Space>
            </Form>
          </Card>
        </Col>

        {showPreview && (
          <Col span={12}>
            <Card title="Impact Summary" size="small">
              <Row gutter={16}>
                <Col span={12}>
                  <Statistic
                    title="Total Impact"
                    value={totalImpact}
                    precision={2}
                    prefix="€"
                    valueStyle={{ color: totalImpact >= 0 ? '#cf1322' : '#389e0d' }}
                  />
                </Col>
                <Col span={12}>
                  <Statistic
                    title="Transactions"
                    value={preview.length}
                    suffix="affected"
                  />
                </Col>
                <Col span={12} style={{ marginTop: 16 }}>
                  <div>
                    <Text type="secondary">Increases: </Text>
                    <Text style={{ color: '#cf1322' }}>{positiveChanges}</Text>
                  </div>
                </Col>
                <Col span={12} style={{ marginTop: 16 }}>
                  <div>
                    <Text type="secondary">Decreases: </Text>
                    <Text style={{ color: '#389e0d' }}>{negativeChanges}</Text>
                  </div>
                </Col>
              </Row>
            </Card>
          </Col>
        )}

        {showPreview && (
          <Col span={24}>
            <Card title="Preview Changes" size="small">
              <Table
                columns={previewColumns}
                dataSource={preview}
                pagination={false}
                scroll={{ y: 300 }}
                size="small"
                rowKey={(record) => record.transaction.id}
              />
            </Card>
          </Col>
        )}

        {showPreview && (
          <Col span={24}>
            <Space style={{ width: '100%', justifyContent: 'flex-end' }}>
              <Button onClick={onClose}>
                Cancel
              </Button>
              <Button
                type="primary"
                icon={<SaveOutlined />}
                onClick={handleSubmit}
                loading={createOverride.isPending}
                disabled={!operation.reason.trim()}
              >
                Apply to {preview.length} Transactions
              </Button>
            </Space>
          </Col>
        )}
      </Row>
    </Modal>
  );
};

export default BulkTaxEditor;