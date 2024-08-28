import React from 'react';
import { Typography, Card } from 'antd';

const { Title, Paragraph } = Typography;

const Settings: React.FC = () => {
  return (
    <div>
      <Title level={2}>Settings</Title>
      <Card>
        <Paragraph>
          Configure application preferences and user settings.
        </Paragraph>
        <Paragraph type="secondary">
          Settings interface will be implemented here.
        </Paragraph>
      </Card>
    </div>
  );
};

export default Settings;