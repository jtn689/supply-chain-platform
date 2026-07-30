import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export interface Product {
  id: string
  tenant_id: string
  name: string
  sku: string
  category?: string
  spec?: string
  unit?: string
  is_bom_root: boolean
  description?: string
  created_at: string
}

export interface InventoryItem {
  id: string
  tenant_id: string
  product_id: string
  product_name?: string
  quantity: number
  safety_stock: number
  warehouse?: string
  location?: string
  status: string
  unit?: string
  created_at: string
}

export interface FriendInventoryItem {
  product_id: string
  product_name: string
  sku: string
  category?: string
  spec?: string
  unit?: string
  quantity: number
  warehouse?: string
}

export function useInventoryItems(params?: { status?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['inventory-items', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/inventory/items', { params })
      return data
    },
  })
}

export function useCreateInventoryItem() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { product_id: string; quantity: number; safety_stock?: number; warehouse?: string; location?: string }) => {
      const { data } = await apiClient.post('/api/v1/inventory/items', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['inventory-items'] }),
  })
}

export function useUpdateInventoryItem() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...payload }: { id: string; quantity?: number; safety_stock?: number; warehouse?: string; location?: string; status?: string }) => {
      const { data } = await apiClient.put(`/api/v1/inventory/items/${id}`, payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['inventory-items'] }),
  })
}

export function useProducts(params?: { category?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['products', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/inventory/products', { params })
      return data
    },
  })
}

export function useCreateProduct() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { name: string; sku: string; category?: string; spec?: string; unit?: string; is_bom_root?: boolean; description?: string }) => {
      const { data } = await apiClient.post('/api/v1/inventory/products', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['products'] }),
  })
}

export function useFriendInventory(friendTenantId: string | null) {
  return useQuery({
    queryKey: ['friend-inventory', friendTenantId],
    queryFn: async () => {
      if (!friendTenantId) return null
      const { data } = await apiClient.get(`/api/v1/inventory/friends/${friendTenantId}`)
      return data
    },
    enabled: !!friendTenantId,
  })
}
