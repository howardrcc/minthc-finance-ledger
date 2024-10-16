import React, { useState, useEffect } from 'react';

function TestApp() {
  const [apiStatus, setApiStatus] = useState<'checking' | 'connected' | 'error'>('checking');
  const [apiMessage, setApiMessage] = useState('');
  const [transactions, setTransactions] = useState<any>(null);

  useEffect(() => {
    // Test API health endpoint
    fetch('http://localhost:8000/api/health')
      .then(res => res.json())
      .then(data => {
        setApiStatus('connected');
        setApiMessage(JSON.stringify(data, null, 2));
      })
      .catch(err => {
        setApiStatus('error');
        setApiMessage(err.message);
      });

    // Test transactions endpoint
    fetch('http://localhost:8000/api/v1/transactions?page=1&limit=5')
      .then(res => res.json())
      .then(data => {
        setTransactions(data);
      })
      .catch(err => {
        console.error('Transactions error:', err);
      });
  }, []);

  return (
    <div style={{ padding: '20px', background: '#f0f0f0', minHeight: '100vh' }}>
      <h1>🎉 Finance Ledger - Test Page</h1>
      <p>If you can see this, React is working!</p>

      <div style={{ background: 'white', padding: '10px', margin: '10px 0', borderRadius: '4px' }}>
        <h2>Application Status</h2>
        <ul>
          <li>✅ React is rendering</li>
          <li>✅ CSS is loading</li>
          <li>✅ Components are working</li>
        </ul>
      </div>

      <div style={{ background: 'white', padding: '10px', margin: '10px 0', borderRadius: '4px' }}>
        <h2>API Connection Test</h2>
        <p>Status: {apiStatus === 'checking' ? '⏳ Checking...' : apiStatus === 'connected' ? '✅ Connected' : '❌ Error'}</p>
        <pre style={{ background: '#f5f5f5', padding: '10px', borderRadius: '4px', overflow: 'auto' }}>
          {apiMessage}
        </pre>
      </div>

      {transactions && (
        <div style={{ background: 'white', padding: '10px', margin: '10px 0', borderRadius: '4px' }}>
          <h2>Sample Transactions</h2>
          <p>Found {transactions.pagination?.total_items || 0} total transactions</p>
          <pre style={{ background: '#f5f5f5', padding: '10px', borderRadius: '4px', overflow: 'auto', maxHeight: '400px' }}>
            {JSON.stringify(transactions, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export default TestApp;