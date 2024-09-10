import { useQuery } from '@tanstack/react-query';
import { reportingApi } from '@/lib/api';

// Query keys
export const reportingKeys = {
  all: ['reporting'] as const,
  taxSummary: (year?: number, quarter?: number) =>
    [...reportingKeys.all, 'tax-summary', { year, quarter }] as const,
  periodComparison: (period: string) =>
    [...reportingKeys.all, 'period-comparison', period] as const,
};

// Get tax summary
export const useTaxSummary = (year?: number, quarter?: number, enabled: boolean = true) => {
  return useQuery({
    queryKey: reportingKeys.taxSummary(year, quarter),
    queryFn: () => reportingApi.getTaxSummary(year, quarter),
    enabled,
    staleTime: 10 * 60 * 1000, // 10 minutes for reporting data
  });
};

// Get period comparison
export const usePeriodComparison = (period: string, enabled: boolean = true) => {
  return useQuery({
    queryKey: reportingKeys.periodComparison(period),
    queryFn: () => reportingApi.getPeriodComparison(period),
    enabled: enabled && !!period,
    staleTime: 10 * 60 * 1000, // 10 minutes for reporting data
  });
};