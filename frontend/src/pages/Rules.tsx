import React from 'react';
import { Typography, Card } from 'antd';

const { Title, Paragraph } = Typography;

const Rules: React.FC = () => {
  return (
    <div>
      <Title level={2}>Business Rules</Title>
      <Card>
        <Paragraph>
          Create and manage business rules for automatic transaction categorization and tax calculation.
        </Paragraph>
        <Paragraph type="secondary">
          Rules management interface will be implemented here.
        </Paragraph>
      </Card>
    </div>
  );
};

export default Rules;