import React from 'react';
import { Typography, Card } from 'antd';

const { Title, Paragraph } = Typography;

const Transactions: React.FC = () => {
  return (
    <div>
      <Title level={2}>All Transactions</Title>
      <Card>
        <Paragraph>
          Search and filter all transactions with advanced filtering capabilities.
        </Paragraph>
        <Paragraph type="secondary">
          Transaction search interface will be implemented here.
        </Paragraph>
      </Card>
    </div>
  );
};

export default Transactions;