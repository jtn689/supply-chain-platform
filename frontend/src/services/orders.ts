import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export interface OrderItem {
  id: string
  product_id: string
  product_name?: string
  quantity: number
  unit_price?: number
  note?: string
}

export interface Order {
  id: string
  order_no: string
  buyer_tenant_id: string
  buyer_name?: string
  seller_tenant_id: string
  seller_name?: string
  status: string
  total_amount?: number
  note?: string
  parent_order_id?: string
  is_bom_split: boolean
  created_by: string
  completed_at?: string
  created_at: string
  items: OrderItem[]
}

export function useOrders(params?: { direction?: string; status?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['orders', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/orders', { params })
      return data
    },
  })
}

export function useOrder(id: string | null) {
  return useQuery({
    queryKey: ['order', id],
    queryFn: async () => {
      if (!id) return null
      const { data } = await apiClient.get(`/api/v1/orders/${id}`)
      return data
    },
    enabled: !!id,
  })
}

export function useCreateOrder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { seller_tenant_id: string; items: { product_id: string; quantity: number }[]; note?: string }) => {
      const { data } = await apiClient.post('/api/v1/orders/', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }),
  })
}

export function useConfirmOrder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/orders/${id}/confirm`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }),
  })
}

export function useCompleteOrder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/orders/${id}/complete`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }),
  })
}

export function useCancelOrder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, note }: { id: string; note?: string }) => {
      const { data } = await apiClient.post(`/api/v1/orders/${id}/cancel`, { note })
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }),
  })
}
