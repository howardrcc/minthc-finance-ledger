import React, { useState } from 'react';
import { Card, Button, Space, Typography, Descriptions, Tag, Alert, Spin, Table } from 'antd';
import { ReloadOutlined, DatabaseOutlined, ApiOutlined, CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons';

const { Title, Text } = Typography;

interface DatabaseStats {
  staging_layer?: {
    total_records: number;
    processed_records: number;
    error_records: number;
  };
  integration_layer?: {
    current_records: number;
    total_records: number;
  };
  business_layer?: {
    total_transactions: number;
  };
}

const Debug: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState<'unknown' | 'online' | 'offline'>('unknown');
  const [dbStats, setDbStats] = useState<DatabaseStats | null>(null);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

  const checkApiHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL.replace('/api/v1', '/api')}/health`);
      if (response.ok) {
        setApiStatus('online');
        const data = await response.json();
        console.log('Health check:', data);
      } else {
        setApiStatus('offline');
        setError(`API returned status ${response.status}`);
      }
    } catch (err) {
      setApiStatus('offline');
      setError(err instanceof Error ? err.message : 'Failed to connect to API');
    } finally {
      setLoading(false);
    }
  };

  const checkDatabaseStats = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/stats/database`);
      if (response.ok) {
        const data = await response.json();
        setDbStats(data);
        console.log('Database stats:', data);
      } else {
        setError(`Database stats API returned status ${response.status}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch database stats');
    } finally {
      setLoading(false);
    }
  };

  const fetchSampleTransactions = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/transactions?limit=10`);
      if (response.ok) {
        const data = await response.json();
        setTransactions(data.items || []);
        console.log('Sample transactions:', data);
      } else {
        setError(`Transactions API returned status ${response.status}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch transactions');
    } finally {
      setLoading(false);
    }
  };

  const runAllChecks = async () => {
    await checkApiHealth();
    await checkDatabaseStats();
    await fetchSampleTransactions();
  };

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: 'Date',
      dataIndex: 'boekings_datum',
      key: 'boekings_datum',
      width: 120,
    },
    {
      title: 'Description',
      dataIndex: 'omschrijving',
      key: 'omschrijving',
      ellipsis: true,
    },
    {
      title: 'Amount',
      dataIndex: 'bedrag',
      key: 'bedrag',
      width: 120,
      render: (val: number) => `€${val.toFixed(2)}`,
    },
    {
      title: 'Category',
      dataIndex: 'category',
      key: 'category',
      width: 150,
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Title level={2}>Debug & System Status</Title>

      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <Card>
          <Space>
            <Button
              type="primary"
              icon={<ReloadOutlined />}
              onClick={runAllChecks}
              loading={loading}
            >
              Run All Checks
            </Button>
            <Button icon={<ApiOutlined />} onClick={checkApiHealth} loading={loading}>
              Check API
            </Button>
            <Button icon={<DatabaseOutlined />} onClick={checkDatabaseStats} loading={loading}>
              Check Database
            </Button>
            <Button onClick={fetchSampleTransactions} loading={loading}>
              Fetch Transactions
            </Button>
          </Space>
        </Card>

        {error && (
          <Alert message="Error" description={error} type="error" showIcon closable />
        )}

        <Card title="API Status" extra={apiStatus === 'online' ? <CheckCircleOutlined style={{ color: '#52c41a', fontSize: 24 }} /> : apiStatus === 'offline' ? <CloseCircleOutlined style={{ color: '#ff4d4f', fontSize: 24 }} /> : null}>
          <Descriptions column={2}>
            <Descriptions.Item label="Base URL">{API_BASE_URL}</Descriptions.Item>
            <Descriptions.Item label="Status">
              {apiStatus === 'online' && <Tag color="success">Online</Tag>}
              {apiStatus === 'offline' && <Tag color="error">Offline</Tag>}
              {apiStatus === 'unknown' && <Tag>Unknown</Tag>}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {dbStats && (
          <Card title="Database Statistics">
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Descriptions title="Staging Layer" column={2} bordered>
                <Descriptions.Item label="Total Records">{dbStats.staging_layer?.total_records || 0}</Descriptions.Item>
                <Descriptions.Item label="Processed">{dbStats.staging_layer?.processed_records || 0}</Descriptions.Item>
                <Descriptions.Item label="Errors">{dbStats.staging_layer?.error_records || 0}</Descriptions.Item>
              </Descriptions>

              <Descriptions title="Integration Layer" column={2} bordered>
                <Descriptions.Item label="Current Records">{dbStats.integration_layer?.current_records || 0}</Descriptions.Item>
                <Descriptions.Item label="Total Records">{dbStats.integration_layer?.total_records || 0}</Descriptions.Item>
              </Descriptions>

              <Descriptions title="Business Layer" column={2} bordered>
                <Descriptions.Item label="Total Transactions">{dbStats.business_layer?.total_transactions || 0}</Descriptions.Item>
              </Descriptions>
            </Space>
          </Card>
        )}

        {transactions.length > 0 && (
          <Card title={`Sample Transactions (${transactions.length})`}>
            <Table
              columns={columns}
              dataSource={transactions}
              rowKey="id"
              pagination={false}
              size="small"
            />
          </Card>
        )}

        {loading && !error && !apiStatus && (
          <Card>
            <Spin tip="Running checks...">
              <div style={{ padding: 50 }} />
            </Spin>
          </Card>
        )}
      </Space>
    </div>
  );
};

export default Debug;
