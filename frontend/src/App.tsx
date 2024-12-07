import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout, App as AntApp } from 'antd';
import AppHeader from './components/layout/AppHeader';
import AppSidebar from './components/layout/AppSidebar';
import ReviewQueue from './pages/ReviewQueue';
import Transactions from './pages/Transactions';
import Analytics from './pages/Analytics';
import Rules from './pages/Rules';
import Settings from './pages/Settings';
import AccountManagement from './pages/AccountManagement';
import Debug from './pages/Debug';

const { Content } = Layout;

function App() {
  return (
    <AntApp>
      <Layout>
        <AppSidebar />
        <Layout>
          <AppHeader />
          <Content>
            <Routes>
              <Route path="/" element={<ReviewQueue />} />
              <Route path="/review" element={<ReviewQueue />} />
              <Route path="/transactions" element={<Transactions />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/rules" element={<Rules />} />
              <Route path="/accounts" element={<AccountManagement />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/debug" element={<Debug />} />
            </Routes>
          </Content>
        </Layout>
      </Layout>
    </AntApp>
  );
}

export default App;