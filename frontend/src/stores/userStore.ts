import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import type { UserStore, UserPreferences } from '@/types/store';

const defaultPreferences: UserPreferences = {
  defaultPageSize: 50,
  defaultSortBy: 'boekings_datum',
  defaultSortOrder: 'desc',
  autoRefreshInterval: 60000, // 1 minute
  showAggregations: true,
  compactView: false,
  theme: 'light',
  locale: 'nl-NL', // Default to European/Dutch locale
  dateFormat: 'DD-MM-YYYY',
  decimalSeparator: ',',
  csvDelimiter: ';',
};

export const useUserStore = create<UserStore>()(
  devtools(
    persist(
      (set) => ({
        username: 'Tax Reviewer',
        preferences: { ...defaultPreferences },

        setUsername: (username: string) =>
          set({ username }, false, 'setUsername'),

        updatePreferences: (newPreferences: Partial<UserPreferences>) =>
          set(
            (state) => ({
              preferences: { ...state.preferences, ...newPreferences },
            }),
            false,
            'updatePreferences'
          ),
      }),
      {
        name: 'user-store',
      }
    ),
    {
      name: 'user-store',
    }
  )
);