import React, { useState } from 'react';
import { Typography, Card, Table, Button, Space, Modal, Form, Input, Switch, App, Tag, Descriptions } from 'antd';
import { PlusOutlined, EditOutlined, BankOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useUserStore } from '@/stores/userStore';
import { accountApi } from '@/lib/api';
import type { AccountSummary, AccountRequest } from '@/types/api';

const { Title, Text } = Typography;

const AccountManagement: React.FC = () => {
  const { message } = App.useApp();
  const [form] = Form.useForm();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingAccount, setEditingAccount] = useState<AccountSummary | null>(null);
  const [includeInactive, setIncludeInactive] = useState(false);
  const { username } = useUserStore();
  const queryClient = useQueryClient();

  // Fetch accounts
  const { data: accounts, isLoading } = useQuery<AccountSummary[]>({
    queryKey: ['accounts', includeInactive],
    queryFn: () => accountApi.listAccounts(includeInactive),
  });

  // Update account mutation
  const updateAccount = useMutation({
    mutationFn: async (data: { accountNumber: string; accountData: AccountRequest }) => {
      return accountApi.updateAccount(data.accountNumber, data.accountData);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['accounts'] });
      message.success('Account updated successfully');
      setModalVisible(false);
      setEditingAccount(null);
      form.resetFields();
    },
    onError: (error: Error) => {
      message.error(error.message);
    },
  });

  const handleEdit = (account: AccountSummary) => {
    setEditingAccount(account);
    form.setFieldsValue({
      account_name: account.account_name,
      account_type: account.account_type,
      bank_name: account.bank_name,
      is_active: account.is_active,
    });
    setModalVisible(true);
  };

  const handleSubmit = (values: any) => {
    if (editingAccount) {
      updateAccount.mutate({
        accountNumber: editingAccount.account_number,
        accountData: {
          account_number: editingAccount.account_number,
          account_name: values.account_name,
          account_type: values.account_type,
          bank_name: values.bank_name,
          is_active: values.is_active,
          created_by: username,
        },
      });
    }
  };

  const handleCancel = () => {
    setModalVisible(false);
    setEditingAccount(null);
    form.resetFields();
  };

  const columns = [
    {
      title: 'Account Number',
      dataIndex: 'account_number',
      key: 'account_number',
      render: (text: string) => (
        <Text strong>
          <BankOutlined style={{ marginRight: 8 }} />
          {text}
        </Text>
      ),
    },
    {
      title: 'Account Name',
      dataIndex: 'account_name',
      key: 'account_name',
    },
    {
      title: 'Type',
      dataIndex: 'account_type',
      key: 'account_type',
      render: (type: string | undefined) => type || <Text type="secondary">Not specified</Text>,
    },
    {
      title: 'Bank',
      dataIndex: 'bank_name',
      key: 'bank_name',
    },
    {
      title: 'Status',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive: boolean) => (
        <Tag color={isActive ? 'green' : 'red'}>
          {isActive ? 'Active' : 'Inactive'}
        </Tag>
      ),
    },
    {
      title: 'Transactions',
      dataIndex: 'total_transactions',
      key: 'total_transactions',
      align: 'right' as const,
      render: (count: number) => count.toLocaleString(),
    },
    {
      title: 'Balance',
      dataIndex: 'current_balance',
      key: 'current_balance',
      align: 'right' as const,
      render: (balance: number | undefined) =>
        balance !== undefined && balance !== null
          ? `€${balance.toLocaleString('nl-NL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
          : <Text type="secondary">—</Text>,
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: AccountSummary) => (
        <Space>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          >
            Edit
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2}>Account Management</Title>
        <Space>
          <Switch
            checked={includeInactive}
            onChange={setIncludeInactive}
            checkedChildren="Show Inactive"
            unCheckedChildren="Active Only"
          />
        </Space>
      </div>

      <Card>
        <Table
          columns={columns}
          dataSource={accounts}
          rowKey="account_number"
          loading={isLoading}
          pagination={{
            pageSize: 20,
            showSizeChanger: false,
            showTotal: (total) => `Total ${total} accounts`,
          }}
        />
      </Card>

      <Modal
        title={`Edit Account - ${editingAccount?.account_number}`}
        open={modalVisible}
        onCancel={handleCancel}
        onOk={() => form.submit()}
        confirmLoading={updateAccount.isPending}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          <Form.Item
            name="account_name"
            label="Account Name"
            rules={[{ required: true, message: 'Please enter account name' }]}
            tooltip="User-friendly display name for this account"
          >
            <Input placeholder="e.g., Business Checking, Personal Savings" />
          </Form.Item>

          <Form.Item
            name="account_type"
            label="Account Type"
            tooltip="Type of account (optional)"
          >
            <Input placeholder="e.g., checking, savings, credit" />
          </Form.Item>

          <Form.Item
            name="bank_name"
            label="Bank Name"
          >
            <Input placeholder="Bank name" />
          </Form.Item>

          <Form.Item
            name="is_active"
            label="Active"
            valuePropName="checked"
          >
            <Switch />
          </Form.Item>
        </Form>

        {editingAccount && (
          <Card size="small" style={{ marginTop: 16, background: '#fafafa' }}>
            <Descriptions size="small" column={2}>
              <Descriptions.Item label="Transactions">{editingAccount.total_transactions}</Descriptions.Item>
              <Descriptions.Item label="Balance">
                {editingAccount.current_balance !== undefined && editingAccount.current_balance !== null
                  ? `€${editingAccount.current_balance.toLocaleString('nl-NL', { minimumFractionDigits: 2 })}`
                  : '—'}
              </Descriptions.Item>
              <Descriptions.Item label="Last Transaction">
                {editingAccount.last_transaction_date || '—'}
              </Descriptions.Item>
            </Descriptions>
          </Card>
        )}
      </Modal>
    </div>
  );
};

export default AccountManagement;
