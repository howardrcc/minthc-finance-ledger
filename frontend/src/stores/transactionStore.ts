import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import type { TransactionStore } from '@/types/store';

export const useTransactionStore = create<TransactionStore>()(
  devtools(
    (set) => ({
      selectedTransactions: [],
      bulkActionVisible: false,

      setSelectedTransactions: (ids: number[]) =>
        set({ selectedTransactions: ids }, false, 'setSelectedTransactions'),

      toggleTransaction: (id: number) =>
        set(
          (state) => ({
            selectedTransactions: state.selectedTransactions.includes(id)
              ? state.selectedTransactions.filter((txId) => txId !== id)
              : [...state.selectedTransactions, id],
          }),
          false,
          'toggleTransaction'
        ),

      clearSelection: () =>
        set(
          { selectedTransactions: [], bulkActionVisible: false },
          false,
          'clearSelection'
        ),

      setBulkActionVisible: (visible: boolean) =>
        set({ bulkActionVisible: visible }, false, 'setBulkActionVisible'),
    }),
    {
      name: 'transaction-store',
    }
  )
);