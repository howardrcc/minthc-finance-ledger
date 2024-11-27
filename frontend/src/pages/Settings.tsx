import React from 'react';
import { Typography, Card, Form, Select, Switch, InputNumber, Button, Space, App, Divider } from 'antd';
import { useUserStore } from '@/stores/userStore';

const { Title, Text } = Typography;

const Settings: React.FC = () => {
  const { message } = App.useApp();
  const { preferences, updatePreferences } = useUserStore();
  const [form] = Form.useForm();

  const handleSave = (values: any) => {
    updatePreferences(values);
    message.success('Settings saved successfully');
  };

  const handleReset = () => {
    form.resetFields();
    message.info('Form reset to current settings');
  };

  const handleLocaleChange = (locale: 'nl-NL' | 'en-US') => {
    // Update related fields based on locale preset
    if (locale === 'nl-NL') {
      form.setFieldsValue({
        locale,
        dateFormat: 'DD-MM-YYYY',
        decimalSeparator: ',',
        csvDelimiter: ';',
      });
    } else {
      form.setFieldsValue({
        locale,
        dateFormat: 'MM/DD/YYYY',
        decimalSeparator: '.',
        csvDelimiter: ',',
      });
    }
  };

  return (
    <div>
      <Title level={2}>Settings</Title>

      <Card title="Regional & Export Settings" style={{ marginBottom: 16 }}>
        <Form
          form={form}
          layout="vertical"
          initialValues={preferences}
          onFinish={handleSave}
        >
          <Form.Item
            name="locale"
            label="Locale Preset"
            tooltip="Quick preset for regional formatting"
          >
            <Select onChange={handleLocaleChange}>
              <Select.Option value="nl-NL">🇳🇱 Dutch/European (NL)</Select.Option>
              <Select.Option value="en-US">🇺🇸 US English (US)</Select.Option>
            </Select>
          </Form.Item>

          <Divider>Export Format Settings</Divider>

          <Form.Item
            name="dateFormat"
            label="Date Format"
            tooltip="Format used when exporting dates to CSV/Excel"
          >
            <Select>
              <Select.Option value="DD-MM-YYYY">DD-MM-YYYY (31-12-2024)</Select.Option>
              <Select.Option value="MM/DD/YYYY">MM/DD/YYYY (12/31/2024)</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="decimalSeparator"
            label="Decimal Separator"
            tooltip="Character used for decimal separation in numbers"
          >
            <Select>
              <Select.Option value=",">Comma (1.234,56)</Select.Option>
              <Select.Option value=".">Period (1,234.56)</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="csvDelimiter"
            label="CSV Delimiter"
            tooltip="Column separator for CSV export files"
          >
            <Select>
              <Select.Option value=";">Semicolon (;) - European standard</Select.Option>
              <Select.Option value=",">Comma (,) - US standard</Select.Option>
            </Select>
          </Form.Item>

          <Divider>Display Settings</Divider>

          <Form.Item
            name="defaultPageSize"
            label="Default Page Size"
            tooltip="Number of transactions shown per page"
          >
            <Select>
              <Select.Option value={20}>20</Select.Option>
              <Select.Option value={50}>50</Select.Option>
              <Select.Option value={100}>100</Select.Option>
              <Select.Option value={200}>200</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="showAggregations"
            label="Show Statistics"
            valuePropName="checked"
            tooltip="Display aggregated statistics at the top of transaction lists"
          >
            <Switch />
          </Form.Item>

          <Form.Item
            name="compactView"
            label="Compact View"
            valuePropName="checked"
            tooltip="Use a more compact layout for transaction tables"
          >
            <Switch />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Save Settings
              </Button>
              <Button onClick={handleReset}>
                Reset Form
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      <Card title="About Export Formats" type="inner">
        <Space direction="vertical" style={{ width: '100%' }}>
          <Text strong>European Format (nl-NL):</Text>
          <Text type="secondary">
            • Dates: 31-12-2024<br />
            • Numbers: 1.234,56<br />
            • CSV Delimiter: Semicolon (;)
          </Text>

          <Text strong style={{ marginTop: 16, display: 'block' }}>US Format (en-US):</Text>
          <Text type="secondary">
            • Dates: 12/31/2024<br />
            • Numbers: 1,234.56<br />
            • CSV Delimiter: Comma (,)
          </Text>
        </Space>
      </Card>
    </div>
  );
};

export default Settings;