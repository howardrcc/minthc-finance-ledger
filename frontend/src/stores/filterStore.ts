import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import type { FilterStore, SavedFilter } from '@/types/store';
import type { TransactionFilters } from '@/types/api';

const defaultFilters: TransactionFilters = {
  search: undefined,
  tax_year: undefined,
  tax_quarter: undefined,
  categories: undefined,
  amount_range: undefined,
  tax_status: undefined,
  counterparties: undefined,
  review_status: undefined,
  tax_deductible: undefined,
  risk_level: undefined,
  date_range: undefined,
  tax_period: undefined,
};

export const useFilterStore = create<FilterStore>()(
  devtools(
    persist(
      (set, get) => ({
        filters: { ...defaultFilters },
        savedFilters: [],

        setFilters: (newFilters: Partial<TransactionFilters>) =>
          set(
            (state) => ({
              filters: { ...state.filters, ...newFilters },
            }),
            false,
            'setFilters'
          ),

        resetFilters: () =>
          set(
            { filters: { ...defaultFilters } },
            false,
            'resetFilters'
          ),

        saveFilter: (name: string, filters: TransactionFilters) => {
          const filter: SavedFilter = {
            id: Date.now().toString(),
            name,
            filters,
            created_at: new Date().toISOString(),
          };
          set(
            (state) => ({
              savedFilters: [...state.savedFilters, filter],
            }),
            false,
            'saveFilter'
          );
        },

        loadFilter: (id: string) => {
          const savedFilter = get().savedFilters.find((f) => f.id === id);
          if (savedFilter) {
            set(
              { filters: { ...savedFilter.filters } },
              false,
              'loadFilter'
            );
          }
        },

        deleteFilter: (id: string) =>
          set(
            (state) => ({
              savedFilters: state.savedFilters.filter((f) => f.id !== id),
            }),
            false,
            'deleteFilter'
          ),
      }),
      {
        name: 'filter-store',
        partialize: (state) => ({
          savedFilters: state.savedFilters,
        }),
      }
    ),
    {
      name: 'filter-store',
    }
  )
);