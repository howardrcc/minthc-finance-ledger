import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { transactionApi } from '@/lib/api';
import type {
  TransactionFilters,
  PaginationParams,
  TaxOverrideRequest,
  BulkUpdateRequest,
} from '@/types/api';

// Query keys
export const transactionKeys = {
  all: ['transactions'] as const,
  lists: () => [...transactionKeys.all, 'list'] as const,
  list: (filters: TransactionFilters, pagination: PaginationParams) =>
    [...transactionKeys.lists(), { filters, pagination }] as const,
  reviewQueue: (filters: TransactionFilters, pagination: PaginationParams) =>
    [...transactionKeys.all, 'review-queue', { filters, pagination }] as const,
  byPeriod: (period: string, pagination: PaginationParams) =>
    [...transactionKeys.all, 'by-period', period, pagination] as const,
  history: (id: number) => [...transactionKeys.all, 'history', id] as const,
};

// Get transactions with filters and pagination
export const useTransactions = (
  filters: TransactionFilters = {},
  pagination: PaginationParams = { page: 1, limit: 50 },
  enabled: boolean = true
) => {
  return useQuery({
    queryKey: transactionKeys.list(filters, pagination),
    queryFn: () => transactionApi.getTransactions(filters, pagination),
    enabled,
    keepPreviousData: true,
  });
};

// Get review queue
export const useReviewQueue = (
  filters: TransactionFilters = {},
  pagination: PaginationParams = { page: 1, limit: 50 },
  enabled: boolean = true
) => {
  return useQuery({
    queryKey: transactionKeys.reviewQueue(filters, pagination),
    queryFn: () => transactionApi.getReviewQueue(filters, pagination),
    enabled,
    keepPreviousData: true,
  });
};

// Get transactions by period
export const useTransactionsByPeriod = (
  period: string,
  pagination: PaginationParams = { page: 1, limit: 50 },
  enabled: boolean = true
) => {
  return useQuery({
    queryKey: transactionKeys.byPeriod(period, pagination),
    queryFn: () => transactionApi.getTransactionsByPeriod(period, pagination),
    enabled: enabled && !!period,
    keepPreviousData: true,
  });
};

// Get transaction history
export const useTransactionHistory = (transactionId: number, enabled: boolean = true) => {
  return useQuery({
    queryKey: transactionKeys.history(transactionId),
    queryFn: () => transactionApi.getTransactionHistory(transactionId),
    enabled: enabled && !!transactionId,
  });
};

// Create tax override mutation
export const useCreateTaxOverride = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ transactionId, data }: { transactionId: number; data: TaxOverrideRequest }) =>
      transactionApi.createTaxOverride(transactionId, data),
    onSuccess: () => {
      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: transactionKeys.all });
    },
  });
};

// Delete tax override mutation
export const useDeleteTaxOverride = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ transactionId, deletedBy }: { transactionId: number; deletedBy: string }) =>
      transactionApi.deleteTaxOverride(transactionId, deletedBy),
    onSuccess: () => {
      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: transactionKeys.all });
    },
  });
};

// Bulk update mutation
export const useBulkUpdate = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (request: BulkUpdateRequest) => transactionApi.bulkUpdate(request),
    onSuccess: () => {
      // Invalidate all transaction queries
      queryClient.invalidateQueries({ queryKey: transactionKeys.all });
    },
  });
};