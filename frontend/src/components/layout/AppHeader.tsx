import React from 'react';
import { Layout, Typography, Space, Button, Dropdown } from 'antd';
import { UserOutlined, SettingOutlined, LogoutOutlined } from '@ant-design/icons';
import type { MenuProps } from 'antd';

const { Header } = Layout;
const { Title } = Typography;

const userMenuItems: MenuProps['items'] = [
  {
    key: 'profile',
    label: 'Profile',
    icon: <UserOutlined />,
  },
  {
    key: 'settings',
    label: 'Settings',
    icon: <SettingOutlined />,
  },
  {
    type: 'divider',
  },
  {
    key: 'logout',
    label: 'Sign Out',
    icon: <LogoutOutlined />,
  },
];

const AppHeader: React.FC = () => {
  const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
    switch (key) {
      case 'settings':
        // Navigate to settings
        break;
      case 'logout':
        // Handle logout
        break;
      default:
        break;
    }
  };

  return (
    <Header
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: '#fff',
        borderBottom: '1px solid #f0f0f0',
        padding: '0 24px',
      }}
    >
      <Title level={3} style={{ margin: 0, color: '#1677ff' }}>
        Finance Ledger
      </Title>

      <Space>
        <Dropdown
          menu={{
            items: userMenuItems,
            onClick: handleMenuClick,
          }}
          placement="bottomRight"
        >
          <Button type="text" icon={<UserOutlined />}>
            Tax Reviewer
          </Button>
        </Dropdown>
      </Space>
    </Header>
  );
};

export default AppHeader;