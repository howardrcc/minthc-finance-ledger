import { TransactionFilters } from './api';

export interface TransactionStore {
  selectedTransactions: number[];
  bulkActionVisible: boolean;
  setSelectedTransactions: (ids: number[]) => void;
  toggleTransaction: (id: number) => void;
  clearSelection: () => void;
  setBulkActionVisible: (visible: boolean) => void;
}

export interface FilterStore {
  filters: TransactionFilters;
  savedFilters: SavedFilter[];
  setFilters: (filters: Partial<TransactionFilters>) => void;
  resetFilters: () => void;
  saveFilter: (name: string, filters: TransactionFilters) => void;
  loadFilter: (id: string) => void;
  deleteFilter: (id: string) => void;
}

export interface SavedFilter {
  id: string;
  name: string;
  filters: TransactionFilters;
  created_at: string;
}

export interface UserStore {
  username: string;
  preferences: UserPreferences;
  setUsername: (username: string) => void;
  updatePreferences: (preferences: Partial<UserPreferences>) => void;
}

export interface UserPreferences {
  defaultPageSize: number;
  defaultSortBy: string;
  defaultSortOrder: 'asc' | 'desc';
  autoRefreshInterval: number;
  showAggregations: boolean;
  compactView: boolean;
  theme: 'light' | 'dark' | 'auto';
  locale: 'nl-NL' | 'en-US';
  dateFormat: 'DD-MM-YYYY' | 'MM/DD/YYYY';
  decimalSeparator: ',' | '.';
  csvDelimiter: ';' | ',';
}