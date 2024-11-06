import { useQuery } from '@tanstack/react-query';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export interface Category {
  id: number;
  name: string;
  description?: string;
  color?: string;
  icon?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  created_by: string;
}

export const useCategories = (includeInactive: boolean = false) => {
  return useQuery<Category[]>({
    queryKey: ['categories', includeInactive],
    queryFn: async () => {
      const response = await fetch(
        `${API_BASE_URL}/categories?include_inactive=${includeInactive}`
      );
      if (!response.ok) {
        throw new Error('Failed to fetch categories');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
  });
};
