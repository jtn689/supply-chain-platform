import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export function useDeals(params?: { direction?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['deals', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/deals', { params })
      return data
    },
  })
}

export function usePinDeal() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, pin_order }: { id: string; pin_order: number }) => {
      const { data } = await apiClient.post(`/api/v1/deals/${id}/pin`, { pin_order })
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['deals'] }),
  })
}

export function useUnpinDeal() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/deals/${id}/unpin`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['deals'] }),
  })
}
