import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export interface Relationship {
  id: string
  requester_id: string
  responder_id: string
  status: string
  requested_at: string
  responded_at?: string
  requester_note?: string
  responder_note?: string
  requester_name?: string
  responder_name?: string
  created_at: string
}

export interface Tenant {
  id: string
  name: string
  short_name?: string
  industry?: string
  contact_phone?: string
  contact_email?: string
  address?: string
  status: string
  created_at: string
}

export function useRelationships(params?: { direction?: string; status?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['relationships', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/relationships', { params })
      return data
    },
  })
}

export function useCreateInvitation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { responder_id: string; note?: string }) => {
      const { data } = await apiClient.post('/api/v1/relationships', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['relationships'] }),
  })
}

export function useAcceptInvitation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/relationships/${id}/accept`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['relationships'] }),
  })
}

export function useRejectInvitation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/relationships/${id}/reject`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['relationships'] }),
  })
}

export function useBlockRelationship() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await apiClient.post(`/api/v1/relationships/${id}/block`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['relationships'] }),
  })
}

export function useCheckFriend(tenantId: string | null) {
  return useQuery({
    queryKey: ['check-friend', tenantId],
    queryFn: async () => {
      if (!tenantId) return null
      const { data } = await apiClient.get(`/api/v1/relationships/check/${tenantId}`)
      return data
    },
    enabled: !!tenantId,
  })
}

export function useTenants(params?: { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['tenants', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/tenants', { params })
      return data
    },
  })
}
