import React from 'react';
import { Typography, Card } from 'antd';

const { Title, Paragraph } = Typography;

const Analytics: React.FC = () => {
  return (
    <div>
      <Title level={2}>Tax Analytics</Title>
      <Card>
        <Paragraph>
          Quarterly and yearly tax analysis with period comparisons.
        </Paragraph>
        <Paragraph type="secondary">
          Analytics dashboard will be implemented here.
        </Paragraph>
      </Card>
    </div>
  );
};

export default Analytics;