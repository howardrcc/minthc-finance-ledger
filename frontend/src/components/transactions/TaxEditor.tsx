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
} from 'antd';
import { CalculatorOutlined, SaveOutlined } from '@ant-design/icons';
import { useCreateTaxOverride, useDeleteTaxOverride } from '@/hooks/useTransactions';
import { useUserStore } from '@/stores/userStore';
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
  const { username } = useUserStore();

  const createOverride = useCreateTaxOverride();
  const deleteOverride = useDeleteTaxOverride();

  useEffect(() => {
    if (transaction && visible) {
      // Set initial form values
      form.setFieldsValue({
        override_amount: transaction.manual_tax_amount || transaction.calculated_tax_amount,
        override_rate: transaction.manual_tax_rate || transaction.calculated_tax_rate,
        override_reason: transaction.override_reason || '',
      });

      // Calculate initial amount based on current rate
      const rate = transaction.manual_tax_rate || transaction.calculated_tax_rate;
      const amount = Math.abs(transaction.bedrag) * rate;
      setCalculatedAmount(amount);
    }
  }, [transaction, visible, form]);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'EUR',
    }).format(amount);
  };

  const handleRateChange = (rate: number | null) => {
    if (rate !== null && transaction) {
      const amount = Math.abs(transaction.bedrag) * (rate / 100);
      setCalculatedAmount(amount);
      form.setFieldValue('override_amount', amount);
    }
  };

  const handleAmountChange = (amount: number | null) => {
    if (amount !== null && transaction) {
      const rate = (amount / Math.abs(transaction.bedrag)) * 100;
      form.setFieldValue('override_rate', rate);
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
      };

      await createOverride.mutateAsync({
        transactionId: transaction.id,
        data: overrideData,
      });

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
      form.setFieldsValue({
        override_amount: transaction.calculated_tax_amount,
        override_rate: transaction.calculated_tax_rate * 100,
        override_reason: '',
      });
      setCalculatedAmount(transaction.calculated_tax_amount);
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
      <Row gutter={[24, 16]}>
        {/* Transaction Summary */}
        <Col span={24}>
          <Card size="small" style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={12}>
                <Text strong>Date: </Text>
                <Text>{new Date(transaction.boekings_datum).toLocaleDateString()}</Text>
              </Col>
              <Col span={12}>
                <Text strong>Amount: </Text>
                <Text>{formatCurrency(transaction.bedrag)}</Text>
              </Col>
              <Col span={24} style={{ marginTop: 8 }}>
                <Text strong>Description: </Text>
                <Text>{transaction.omschrijving}</Text>
              </Col>
            </Row>
          </Card>
        </Col>

        {/* Current vs New Comparison */}
        <Col span={12}>
          <Title level={5}>Current Tax Calculation</Title>
          <Space direction="vertical" style={{ width: '100%' }}>
            <div>
              <Text type="secondary">Source: </Text>
              <Text strong>
                {transaction.tax_source === 'calculated' ? 'Automatic' : 'Manual Override'}
              </Text>
            </div>
            <div>
              <Text type="secondary">Tax Rate: </Text>
              <Text strong>{(transaction.final_tax_rate * 100).toFixed(2)}%</Text>
            </div>
            <div>
              <Text type="secondary">Tax Amount: </Text>
              <Text strong>{formatCurrency(transaction.final_tax_amount)}</Text>
            </div>
            {hasExistingOverride && (
              <div>
                <Text type="secondary">Override Reason: </Text>
                <Text>{transaction.override_reason || 'No reason provided'}</Text>
              </div>
            )}
          </Space>
        </Col>

        <Col span={12}>
          <Title level={5}>New Tax Override</Title>
          <Form form={form} layout="vertical" onFinish={handleSubmit}>
            <Form.Item
              name="override_rate"
              label="Tax Rate (%)"
              rules={[
                { required: true, message: 'Tax rate is required' },
                { min: 0, max: 100, message: 'Rate must be between 0% and 100%' },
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

            <Form.Item
              name="override_reason"
              label="Reason for Override"
              rules={[{ required: true, message: 'Please provide a reason for the override' }]}
            >
              <TextArea
                rows={3}
                placeholder="Explain why this tax override is necessary..."
              />
            </Form.Item>

            <Divider />

            <Space style={{ width: '100%', justifyContent: 'space-between' }}>
              <Space>
                <Button
                  icon={<CalculatorOutlined />}
                  onClick={handleReset}
                  disabled={createOverride.isPending}
                >
                  Reset to Calculated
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
          </Form>
        </Col>
      </Row>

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