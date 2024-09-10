import { useQuery } from '@tanstack/react-query';
import { filtersApi } from '@/lib/api';

// Query keys
export const filterKeys = {
  all: ['filters'] as const,
  fields: () => [...filterKeys.all, 'fields'] as const,
};

// Get available filter fields
export const useFilterFields = (enabled: boolean = true) => {
  return useQuery({
    queryKey: filterKeys.fields(),
    queryFn: () => filtersApi.getFilterFields(),
    enabled,
    staleTime: 30 * 60 * 1000, // 30 minutes - filter options don't change often
  });
};