import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export function useNotificationConfigs() {
  return useQuery({
    queryKey: ['notification-configs'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/notifications/configs')
      return data
    },
  })
}

export function useCreateNotificationConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { event_type: string; channel: string; receiver_user_id: string; receiver_role_label?: string; is_active?: boolean }) => {
      const { data } = await apiClient.post('/api/v1/notifications/configs', payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notification-configs'] }),
  })
}

export function useDeleteNotificationConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/api/v1/notifications/configs/${id}`)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notification-configs'] }),
  })
}

export function useMessages(params?: { unread_only?: boolean; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['messages', params],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/notifications/messages', { params })
      return data
    },
    refetchInterval: 10000,
  })
}

export function useUnreadCount() {
  return useQuery({
    queryKey: ['unread-count'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/notifications/unread-count')
      return data
    },
    refetchInterval: 15000,
  })
}

export function useMarkRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.post(`/api/v1/notifications/messages/${id}/read`)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['messages'] })
      qc.invalidateQueries({ queryKey: ['unread-count'] })
    },
  })
}

export function useMarkAllRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      await apiClient.post('/api/v1/notifications/messages/read-all')
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['messages'] })
      qc.invalidateQueries({ queryKey: ['unread-count'] })
    },
  })
}
