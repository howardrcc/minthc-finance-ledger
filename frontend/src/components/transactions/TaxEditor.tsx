import React, { useState, useEffect } from 'react';
import {
  Modal,
  Form,
  InputNumber,
  Input,
  Button,
  Space,
  Typography,
  Divider,
  Alert,
  Card,
  Row,
  Col,
  Progress,
  Badge,
  Tooltip,
  Steps,
  Slider,
  Statistic,
  Select,
} from 'antd';
import {
  CalculatorOutlined,
  SaveOutlined,
  ExclamationCircleOutlined,
  CheckCircleOutlined,
  InfoCircleOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import { useCreateTaxOverride, useDeleteTaxOverride } from '@/hooks/useTransactions';
import { useUserStore } from '@/stores/userStore';
import { transactionApi } from '@/lib/api';
import type { Transaction, TaxOverrideRequest } from '@/types/api';

const { Title, Text } = Typography;
const { TextArea } = Input;

interface TaxEditorProps {
  visible: boolean;
  transaction: Transaction | null;
  onClose: () => void;
  onSuccess?: () => void;
}

const TaxEditor: React.FC<TaxEditorProps> = ({
  visible,
  transaction,
  onClose,
  onSuccess,
}) => {
  const [form] = Form.useForm();
  const [calculatedAmount, setCalculatedAmount] = useState<number>(0);
  const [currentRate, setCurrentRate] = useState<number>(0);
  const [impactAnalysis, setImpactAnalysis] = useState<{
    amountDiff: number;
    rateDiff: number;
    percentageChange: number;
  } | null>(null);
  const { username } = useUserStore();

  const createOverride = useCreateTaxOverride();
  const deleteOverride = useDeleteTaxOverride();

  useEffect(() => {
    if (transaction && visible) {
      // Set initial form values
      const rate = (transaction.manual_tax_rate || transaction.calculated_tax_rate) * 100;
      form.setFieldsValue({
        override_amount: transaction.manual_tax_amount || transaction.calculated_tax_amount,
        override_rate: rate,
        override_reason: transaction.override_reason || '',
        category: transaction.category || '',
      });

      // Calculate initial amount based on current rate
      const amount = Math.abs(Number(transaction.bedrag)) * (rate / 100);
      setCalculatedAmount(amount);
      setCurrentRate(rate);
    }
  }, [transaction, visible, form]);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return '#52c41a'; // green
    if (confidence >= 0.6) return '#faad14'; // orange
    return '#ff4d4f'; // red
  };

  const getConfidenceStatus = (confidence: number) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'exception';
  };

  const calculateImpact = (newAmount: number, newRate: number) => {
    if (!transaction) return;

    const originalAmount = Number(transaction.final_tax_amount);
    const originalRate = Number(transaction.final_tax_rate);

    const amountDiff = newAmount - originalAmount;
    const rateDiff = newRate - originalRate;
    const percentageChange = originalAmount > 0 ? (amountDiff / originalAmount) * 100 : 0;

    setImpactAnalysis({ amountDiff, rateDiff, percentageChange });
  };

  const handleRateChange = (rate: number | null) => {
    if (rate !== null && transaction) {
      const amount = Math.abs(Number(transaction.bedrag)) * (rate / 100);
      setCalculatedAmount(amount);
      setCurrentRate(rate);
      form.setFieldsValue({
        override_rate: rate,
        override_amount: amount,
      });
      calculateImpact(amount, rate / 100);
    }
  };

  const handleAmountChange = (amount: number | null) => {
    if (amount !== null && transaction) {
      const rate = (amount / Math.abs(Number(transaction.bedrag))) * 100;
      setCurrentRate(rate);
      form.setFieldValue('override_rate', rate);
      calculateImpact(amount, rate / 100);
    }
  };

  const handleSubmit = async (values: any) => {
    if (!transaction) return;

    try {
      const overrideData: TaxOverrideRequest = {
        override_amount: values.override_amount,
        override_rate: values.override_rate / 100, // Convert percentage to decimal
        override_reason: values.override_reason,
        created_by: username,
        category: values.category || null,
      };

      await createOverride.mutateAsync({
        transactionId: transaction.id,
        data: overrideData,
      });

      // Approve the transaction after saving tax override
      await transactionApi.approveTransaction(transaction.id, username);

      onSuccess?.();
      onClose();
    } catch (error) {
      console.error('Failed to create tax override:', error);
    }
  };

  const handleDeleteOverride = async () => {
    if (!transaction) return;

    try {
      await deleteOverride.mutateAsync({
        transactionId: transaction.id,
        deletedBy: username,
      });

      onSuccess?.();
      onClose();
    } catch (error) {
      console.error('Failed to delete tax override:', error);
    }
  };

  const handleReset = () => {
    if (transaction) {
      const rate = transaction.calculated_tax_rate * 100;
      form.setFieldsValue({
        override_amount: transaction.calculated_tax_amount,
        override_rate: rate,
        override_reason: '',
      });
      setCalculatedAmount(transaction.calculated_tax_amount);
      setCurrentRate(rate);
    }
  };

  if (!transaction) return null;

  const hasExistingOverride = transaction.tax_source === 'manual_override';

  return (
    <Modal
      title="Tax Override Editor"
      open={visible}
      onCancel={onClose}
      width={800}
      footer={null}
    >
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Transaction Summary */}
        <Card size="small">
          <Space direction="vertical" size="small" style={{ width: '100%' }}>
            <Row gutter={16}>
              <Col span={12}>
                <Text strong>Date: </Text>
                <Text>{new Date(transaction.boekings_datum).toLocaleDateString()}</Text>
              </Col>
              <Col span={12}>
                <Text strong>Amount: </Text>
                <Text>{formatCurrency(Number(transaction.bedrag))}</Text>
              </Col>
            </Row>
            <Row gutter={16}>
              <Col span={12}>
                <Text strong>Status: </Text>
                <Badge
                  status={transaction.review_status === 'approved' ? 'success' :
                         transaction.review_status === 'flagged' ? 'error' : 'processing'}
                  text={transaction.review_status.charAt(0).toUpperCase() + transaction.review_status.slice(1)}
                />
              </Col>
              <Col span={12}>
                <Text strong>Confidence: </Text>
                <Text>{(transaction.confidence * 100).toFixed(1)}%</Text>
                {transaction.confidence < 0.6 && (
                  <Tooltip title="Low confidence - Manual review recommended">
                    <WarningOutlined style={{ color: '#faad14', marginLeft: 8 }} />
                  </Tooltip>
                )}
                {transaction.confidence >= 0.6 && transaction.confidence < 0.8 && (
                  <Tooltip title="Medium confidence - Review suggested">
                    <ExclamationCircleOutlined style={{ color: '#1890ff', marginLeft: 8 }} />
                  </Tooltip>
                )}
                {transaction.confidence >= 0.8 && (
                  <Tooltip title="High confidence">
                    <CheckCircleOutlined style={{ color: '#52c41a', marginLeft: 8 }} />
                  </Tooltip>
                )}
              </Col>
            </Row>
            <div>
              <Text strong>Description: </Text>
              <Text>{transaction.omschrijving}</Text>
            </div>
          </Space>
        </Card>

        {/* Current Tax Calculation */}
        <Card size="small" title="Current Tax Calculation">
          <Space direction="vertical" size="small" style={{ width: '100%' }}>
            <Row gutter={16}>
              <Col span={8}>
                <Text type="secondary">Source: </Text>
                <Text strong>
                  {transaction.tax_source === 'calculated' ? 'Automatic' : 'Manual Override'}
                </Text>
              </Col>
              <Col span={8}>
                <Text type="secondary">Tax Rate: </Text>
                <Text strong>{(transaction.final_tax_rate * 100).toFixed(2)}%</Text>
              </Col>
              <Col span={8}>
                <Text type="secondary">Tax Amount: </Text>
                <Text strong>{formatCurrency(transaction.final_tax_amount)}</Text>
              </Col>
            </Row>
            {hasExistingOverride && (
              <div>
                <Text type="secondary">Override Reason: </Text>
                <Text>{transaction.override_reason || 'No reason provided'}</Text>
              </div>
            )}
          </Space>
        </Card>

        {/* New Tax Override Form */}
        <Card size="small" title="New Tax Override">
          {/* Quick Tax Calculator */}
          <Card size="small" style={{ marginBottom: 16, backgroundColor: '#f8f9fa' }}>
            <Space direction="vertical" size="small" style={{ width: '100%' }}>
              <Text type="secondary">Quick VAT Rates:</Text>
              <Space>
                <Button
                  size="small"
                  onClick={() => handleRateChange(21)}
                  type={Math.abs(currentRate - 21) < 0.01 ? 'primary' : 'default'}
                >
                  21%
                </Button>
                <Button
                  size="small"
                  onClick={() => handleRateChange(9)}
                  type={Math.abs(currentRate - 9) < 0.01 ? 'primary' : 'default'}
                >
                  9%
                </Button>
                <Button
                  size="small"
                  onClick={() => handleRateChange(6)}
                  type={Math.abs(currentRate - 6) < 0.01 ? 'primary' : 'default'}
                >
                  6%
                </Button>
                <Button
                  size="small"
                  onClick={() => handleRateChange(0)}
                  type={Math.abs(currentRate - 0) < 0.01 ? 'primary' : 'default'}
                >
                  0%
                </Button>
              </Space>
            </Space>
          </Card>

          <Form form={form} layout="vertical" onFinish={handleSubmit}>
            <Row gutter={16}>
              <Col span={12}>
                <Form.Item
                  name="override_rate"
                  label="Tax Rate (%)"
                  rules={[
                    { required: true, message: 'Tax rate is required' },
                    { type: 'number', min: 0, max: 100, message: 'Rate must be between 0% and 100%' },
                  ]}
                >
                  <InputNumber
                    style={{ width: '100%' }}
                    precision={2}
                    min={0}
                    max={100}
                    onChange={handleRateChange}
                    addonAfter="%"
                  />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item
                  name="override_amount"
                  label="Tax Amount (€)"
                  rules={[{ required: true, message: 'Tax amount is required' }]}
                >
                  <InputNumber
                    style={{ width: '100%' }}
                    precision={2}
                    min={0}
                    onChange={handleAmountChange}
                    addonBefore="€"
                  />
                </Form.Item>
              </Col>
            </Row>

            <Form.Item
              name="category"
              label="Category"
            >
              <Select
                placeholder="Select a category"
                allowClear
                showSearch
              >
                <Select.Option value="Income">Income</Select.Option>
                <Select.Option value="Expense">Expense</Select.Option>
                <Select.Option value="Office Supplies">Office Supplies</Select.Option>
                <Select.Option value="Travel">Travel</Select.Option>
                <Select.Option value="Meals & Entertainment">Meals & Entertainment</Select.Option>
                <Select.Option value="Software & Subscriptions">Software & Subscriptions</Select.Option>
                <Select.Option value="Professional Services">Professional Services</Select.Option>
                <Select.Option value="Rent & Utilities">Rent & Utilities</Select.Option>
                <Select.Option value="Equipment">Equipment</Select.Option>
                <Select.Option value="Insurance">Insurance</Select.Option>
                <Select.Option value="Marketing & Advertising">Marketing & Advertising</Select.Option>
                <Select.Option value="Bank Fees">Bank Fees</Select.Option>
                <Select.Option value="Taxes">Taxes</Select.Option>
                <Select.Option value="Other">Other</Select.Option>
              </Select>
            </Form.Item>

            <Form.Item
              name="override_reason"
              label="Reason for Override (Optional)"
              rules={[
                { max: 500, message: 'Reason must not exceed 500 characters' }
              ]}
            >
              <TextArea
                rows={3}
                placeholder="Optionally explain why this tax override is necessary..."
                showCount
                maxLength={500}
              />
            </Form.Item>

            {/* Impact Analysis */}
            {impactAnalysis && (
              <Card size="small" style={{ marginBottom: 16, backgroundColor: '#fafafa' }}>
                <Text strong>Impact Analysis</Text>
                <Row gutter={16} style={{ marginTop: 12 }}>
                  <Col span={8}>
                    <Statistic
                      title="Amount Change"
                      value={impactAnalysis.amountDiff}
                      precision={2}
                      prefix="€"
                      valueStyle={{
                        color: impactAnalysis.amountDiff >= 0 ? '#cf1322' : '#389e0d',
                        fontSize: '14px'
                      }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="Rate Change"
                      value={impactAnalysis.rateDiff * 100}
                      precision={2}
                      suffix="%"
                      valueStyle={{
                        color: impactAnalysis.rateDiff >= 0 ? '#cf1322' : '#389e0d',
                        fontSize: '14px'
                      }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="% Change"
                      value={impactAnalysis.percentageChange}
                      precision={1}
                      suffix="%"
                      valueStyle={{
                        color: Math.abs(impactAnalysis.percentageChange) > 10 ? '#cf1322' : '#389e0d',
                        fontSize: '14px'
                      }}
                    />
                  </Col>
                </Row>
              </Card>
            )}

            <Divider style={{ margin: '16px 0' }} />

            <Row gutter={16}>
              <Col span={24}>
                <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                  <Space>
                    <Button
                      icon={<CalculatorOutlined />}
                      onClick={handleReset}
                      disabled={createOverride.isPending}
                    >
                      Reset
                    </Button>
                    {hasExistingOverride && (
                      <Button
                        danger
                        onClick={handleDeleteOverride}
                        loading={deleteOverride.isPending}
                      >
                        Delete Override
                      </Button>
                    )}
                  </Space>
                  <Space>
                    <Button onClick={onClose}>Cancel</Button>
                    <Button
                      type="primary"
                      htmlType="submit"
                      icon={<SaveOutlined />}
                      loading={createOverride.isPending}
                    >
                      Save Override
                    </Button>
                  </Space>
                </Space>
              </Col>
            </Row>
          </Form>
        </Card>
      </Space>

      {(createOverride.error || deleteOverride.error) && (
        <Alert
          message="Error"
          description={
            createOverride.error?.message || deleteOverride.error?.message
          }
          type="error"
          style={{ marginTop: 16 }}
        />
      )}
    </Modal>
  );
};

export default TaxEditor;