import React from 'react';
import TransactionListView from '@/components/transactions/TransactionListView';

const Transactions: React.FC = () => {
  return (
    <TransactionListView
      title="All Transactions"
      showStatusFilter={true}
      showBulkSelection={false}
      defaultStatusFilter="all"
      statsConfig="default"
    />
  );
};

export default Transactions;