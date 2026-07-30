import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export function useDealStats(params?: { group_by?: string; from_date?: string; to_date?: string }) {
  return useQuery({
    queryKey: ['deal-stats', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/stats/deals', { params })
      return data
    },
  })
}

export function useDealTrend(months = 12) {
  return useQuery({
    queryKey: ['deal-trend', months],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/stats/deals/trend', { params: { months } })
      return data
    },
  })
}

export function useInventoryStats() {
  return useQuery({
    queryKey: ['inventory-stats'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/stats/inventory')
      return data
    },
  })
}

export function useOrderStats() {
  return useQuery({
    queryKey: ['order-stats'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/stats/orders')
      return data
    },
  })
}
