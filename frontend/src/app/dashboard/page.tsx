"use client"

import { useQuery } from '@tanstack/react-query'
import { useAuth } from '@/providers/auth-provider'
import { apiClient } from '@/lib/api-client'
import Link from 'next/link'
import { Package, Users, Bell, ShoppingBag, ArrowRight, TrendingUp } from 'lucide-react'

export default function DashboardPage() {
  const { user } = useAuth()

  const { data: orderStats, isLoading: loadingOrders } = useQuery({
    queryKey: ['order-stats'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/stats/orders')
      return data
    },
  })

  const { data: unreadData, isLoading: loadingUnread } = useQuery({
    queryKey: ['unread-count'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/notifications/unread-count')
      return data
    },
    refetchInterval: 30000,
  })

  const { data: relData, isLoading: loadingRel } = useQuery({
    queryKey: ['relationships-dashboard'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/relationships', { params: { status: 'accepted' } })
      return data
    },
  })

  const pendingCount = orderStats?.pending || 0
  const totalOrders = orderStats ? Object.values(orderStats).reduce((a: number, b: any) => a + b, 0) : 0
  const unreadCount = unreadData?.unread_count || 0
  const friendCount = relData?.total || 0

  const cards = [
    { label: '订单总数', value: totalOrders, icon: ShoppingBag, color: 'bg-blue-500', loading: loadingOrders },
    { label: '待处理订单', value: pendingCount, icon: Package, color: 'bg-yellow-500', loading: loadingOrders },
    { label: '未读消息', value: unreadCount, icon: Bell, color: 'bg-red-500', loading: loadingUnread },
    { label: '好友企业', value: friendCount, icon: Users, color: 'bg-green-500', loading: loadingRel },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          欢迎回来，{user?.display_name || user?.username}
        </h1>
        <p className="mt-1 text-sm text-gray-500">五金供应链平台 · 仪表盘</p>
      </div>

      {/* 概览卡片 */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon
          return (
            <div key={card.label} className="bg-white rounded-lg shadow p-5 border border-gray-100">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-500">{card.label}</p>
                  {card.loading ? (
                    <div className="mt-2 h-8 w-16 bg-gray-200 rounded animate-pulse" />
                  ) : (
                    <p className="mt-2 text-3xl font-bold text-gray-900">{card.value}</p>
                  )}
                </div>
                <div className={`p-3 rounded-lg ${card.color}`}>
                  <Icon className="h-6 w-6 text-white" />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* 快捷操作 */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-100">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">快捷操作</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Link
            href="/dashboard/orders/new"
            className="flex items-center justify-between p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:bg-blue-50 transition-colors group"
          >
            <div className="flex items-center gap-3">
              <ShoppingBag className="h-5 w-5 text-blue-500" />
              <span className="font-medium text-gray-700">新建订单</span>
            </div>
            <ArrowRight className="h-4 w-4 text-gray-400 group-hover:text-blue-500" />
          </Link>
          <Link
            href="/dashboard/relationships"
            className="flex items-center justify-between p-4 rounded-lg border border-gray-200 hover:border-green-500 hover:bg-green-50 transition-colors group"
          >
            <div className="flex items-center gap-3">
              <Users className="h-5 w-5 text-green-500" />
              <span className="font-medium text-gray-700">查看好友</span>
            </div>
            <ArrowRight className="h-4 w-4 text-gray-400 group-hover:text-green-500" />
          </Link>
          <Link
            href="/dashboard/deals"
            className="flex items-center justify-between p-4 rounded-lg border border-gray-200 hover:border-purple-500 hover:bg-purple-50 transition-colors group"
          >
            <div className="flex items-center gap-3">
              <TrendingUp className="h-5 w-5 text-purple-500" />
              <span className="font-medium text-gray-700">成交记录</span>
            </div>
            <ArrowRight className="h-4 w-4 text-gray-400 group-hover:text-purple-500" />
          </Link>
        </div>
      </div>

      {/* 订单状态分布 */}
      {orderStats && (
        <div className="bg-white rounded-lg shadow p-6 border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">订单状态分布</h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {[
              { label: '待确认', value: orderStats.pending, color: 'bg-yellow-100 text-yellow-800' },
              { label: '已确认', value: orderStats.confirmed, color: 'bg-blue-100 text-blue-800' },
              { label: '配送中', value: orderStats.shipping, color: 'bg-purple-100 text-purple-800' },
              { label: '已完成', value: orderStats.completed, color: 'bg-green-100 text-green-800' },
              { label: '已取消', value: orderStats.cancelled, color: 'bg-gray-100 text-gray-800' },
            ].map((item) => (
              <div key={item.label} className={`rounded-lg p-4 text-center ${item.color}`}>
                <p className="text-2xl font-bold">{item.value}</p>
                <p className="text-sm mt-1">{item.label}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
