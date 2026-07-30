import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export function useBOMNodes() {
  return useQuery({
    queryKey: ['bom-nodes'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/bom/nodes', { params: { page: 1, page_size: 100 } })
      return data
    },
  })
}

export function useBOMTree(nodeId: string | null) {
  return useQuery({
    queryKey: ['bom-tree', nodeId],
    queryFn: async () => {
      if (!nodeId) return null
      const { data } = await apiClient.get(`/api/v1/bom/nodes/${nodeId}/tree`)
      return data
    },
    enabled: !!nodeId,
  })
}

export function useCreateBOMNode() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { root_product_id: string; version?: string; description?: string }) => {
      const { data } = await apiClient.post('/api/v1/bom/nodes', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['bom-nodes'] }),
  })
}

export function useAddBOMItem() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ nodeId, ...payload }: { nodeId: string; parent_item_id?: string; component_product_id: string; quantity: number; unit?: string; is_leaf?: boolean; sort_order?: number }) => {
      const { data } = await apiClient.post(`/api/v1/bom/nodes/${nodeId}/items`, payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['bom-tree'] }),
  })
}

export function useDeleteBOMItem() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (itemId: string) => {
      await apiClient.delete(`/api/v1/bom/items/${itemId}`)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['bom-tree'] }),
  })
}

export function useSupplierMappings(productId?: string) {
  return useQuery({
    queryKey: ['supplier-mappings', productId],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/bom/supplier-mappings', { params: productId ? { product_id: productId } : {} })
      return data
    },
  })
}

export function useCreateSupplierMapping() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { product_id: string; supplier_tenant_id: string; priority?: number; quota_ratio?: number; lead_time_days?: number }) => {
      const { data } = await apiClient.post('/api/v1/bom/supplier-mappings', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['supplier-mappings'] }),
  })
}

export function useDeleteSupplierMapping() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/api/v1/bom/supplier-mappings/${id}`)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['supplier-mappings'] }),
  })
}

export function useSplitOrder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (orderId: string) => {
      const { data } = await apiClient.post(`/api/v1/bom/split/${orderId}`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orders'] }),
  })
}
