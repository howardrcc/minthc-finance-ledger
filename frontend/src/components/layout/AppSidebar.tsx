import React, { useState } from 'react';
import { Layout, Menu } from 'antd';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  CheckCircleOutlined,
  TableOutlined,
  BarChartOutlined,
  SettingOutlined,
  RobotOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  BugOutlined,
  BankOutlined,
} from '@ant-design/icons';

const { Sider } = Layout;

const menuItems = [
  {
    key: '/review',
    icon: <CheckCircleOutlined />,
    label: 'Review Queue',
  },
  {
    key: '/transactions',
    icon: <TableOutlined />,
    label: 'All Transactions',
  },
  {
    key: '/analytics',
    icon: <BarChartOutlined />,
    label: 'Analytics',
  },
  {
    key: '/rules',
    icon: <RobotOutlined />,
    label: 'Business Rules',
  },
  {
    key: '/accounts',
    icon: <BankOutlined />,
    label: 'Accounts',
  },
  {
    key: '/settings',
    icon: <SettingOutlined />,
    label: 'Settings',
  },
  {
    key: '/debug',
    icon: <BugOutlined />,
    label: 'Debug',
  },
];

const AppSidebar: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key);
  };

  const selectedKey = location.pathname === '/' ? '/review' : location.pathname;

  return (
    <Sider
      collapsible
      collapsed={collapsed}
      onCollapse={setCollapsed}
      width={250}
      style={{
        background: '#fff',
        borderRight: '1px solid #f0f0f0',
      }}
      trigger={
        collapsed ? (
          <MenuUnfoldOutlined style={{ fontSize: 16 }} />
        ) : (
          <MenuFoldOutlined style={{ fontSize: 16 }} />
        )
      }
    >
      <div
        style={{
          height: 64,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          borderBottom: '1px solid #f0f0f0',
          fontSize: collapsed ? 20 : 16,
          fontWeight: 'bold',
          color: '#1677ff',
        }}
      >
        {collapsed ? 'FL' : 'Finance Ledger'}
      </div>

      <Menu
        mode="inline"
        selectedKeys={[selectedKey]}
        items={menuItems}
        onClick={handleMenuClick}
        style={{
          border: 'none',
          height: 'calc(100vh - 64px)',
        }}
      />
    </Sider>
  );
};

export default AppSidebar;