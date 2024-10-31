import React from 'react';
import TransactionListView from '@/components/transactions/TransactionListView';

const ReviewQueue: React.FC = () => {
  return (
    <TransactionListView
      title="Tax Review Queue"
      showStatusFilter={false}
      showBulkSelection={true}
      fixedReviewStatus={['pending', 'flagged', 'reviewing']}
      statsConfig="reviewQueue"
    />
  );
};

export default ReviewQueue;