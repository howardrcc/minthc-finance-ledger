import React from 'react';
import TransactionListView from '@/components/transactions/TransactionListView';

const ReviewQueue: React.FC = () => {
  return (
    <TransactionListView
      title="Tax Review Queue"
      showStatusFilter={true}
      defaultStatusFilter="pending"
      showBulkSelection={true}
      statsConfig="reviewQueue"
    />
  );
};

export default ReviewQueue;