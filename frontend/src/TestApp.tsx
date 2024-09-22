import React from 'react';

function TestApp() {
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
    </div>
  );
}

export default TestApp;