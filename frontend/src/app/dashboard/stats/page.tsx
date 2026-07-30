"use client"

import { useDealTrend, useDealStats, useInventoryStats, useOrderStats } from '@/services/stats'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, Legend } from 'recharts'
import { Package, AlertTriangle, DollarSign, TrendingUp } from 'lucide-react'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#6366f1', '#14b8a6']

export default function StatsPage() {
  const { data: trend, isLoading: loadingTrend } = useDealTrend(12)
  const { data: partnerStats, isLoading: loadingPartner } = useDealStats({ group_by: 'partner' })
  const { data: categoryStats, isLoading: loadingCategory } = useDealStats({ group_by: 'category' })
  const { data: invStats, isLoading: loadingInv } = useInventoryStats()
  const { data: orderStats } = useOrderStats()

  const trendData = (trend || []).map((t: any) => ({ month: t.month, count: t.count, amount: t.amount }))
  const partnerData = (partnerStats || []).map((p: any) => ({ name: p.partner_name, count: p.count }))
  const categoryData = (categoryStats || []).map((c: any) => ({ name: c.category, value: c.count }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">统计看板</h1>
        <p className="mt-1 text-sm text-gray-500">数据洞察与业务分析</p>
      </div>

      {/* 库存概览卡片 */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="产品总数" value={invStats?.total_products || 0} icon={Package} color="bg-blue-500" loading={loadingInv} />
        <StatCard label="库存总量" value={invStats?.total_quantity || 0} icon={Package} color="bg-green-500" loading={loadingInv} />
        <StatCard label="低库存/缺货" value={`${invStats?.low_stock_count || 0} / ${invStats?.out_of_stock_count || 0}`} icon={AlertTriangle} color="bg-yellow-500" loading={loadingInv} />
        <StatCard label="库存价值" value={`¥${(invStats?.total_value || 0).toLocaleString()}`} icon={DollarSign} color="bg-purple-500" loading={loadingInv} />
      </div>

      {/* 成交趋势 */}
      <div className="bg-white rounded-lg shadow border border-gray-100 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">成交趋势（近12月）</h2>
        {loadingTrend ? (
          <div className="h-64 bg-gray-100 rounded animate-pulse" />
        ) : trendData.length === 0 ? (
          <div className="h-64 flex items-center justify-center text-gray-400">暂无成交数据</div>
        ) : (
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="month" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Line type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={2} name="成交笔数" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* 客户排行 */}
        <div className="bg-white rounded-lg shadow border border-gray-100 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">客户成交排行</h2>
          {loadingPartner ? (
            <div className="h-64 bg-gray-100 rounded animate-pulse" />
          ) : partnerData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-gray-400">暂无数据</div>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={partnerData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis type="number" tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 12 }} width={80} />
                <Tooltip />
                <Bar dataKey="count" fill="#3b82f6" name="成交笔数" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* 品类占比 */}
        <div className="bg-white rounded-lg shadow border border-gray-100 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">品类成交占比</h2>
          {loadingCategory ? (
            <div className="h-64 bg-gray-100 rounded animate-pulse" />
          ) : categoryData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-gray-400">暂无数据</div>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={categoryData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {categoryData.map((_: any, i: number) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 订单状态分布 */}
      {orderStats && (
        <div className="bg-white rounded-lg shadow border border-gray-100 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">订单状态分布</h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {[
              { label: '待确认', value: orderStats.pending, color: 'bg-yellow-50 text-yellow-700 border-yellow-200' },
              { label: '已确认', value: orderStats.confirmed, color: 'bg-blue-50 text-blue-700 border-blue-200' },
              { label: '配送中', value: orderStats.shipping, color: 'bg-purple-50 text-purple-700 border-purple-200' },
              { label: '已完成', value: orderStats.completed, color: 'bg-green-50 text-green-700 border-green-200' },
              { label: '已取消', value: orderStats.cancelled, color: 'bg-gray-50 text-gray-700 border-gray-200' },
            ].map((item) => (
              <div key={item.label} className={`rounded-lg p-4 text-center border ${item.color}`}>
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

function StatCard({ label, value, icon: Icon, color, loading }: { label: string; value: any; icon: any; color: string; loading?: boolean }) {
  return (
    <div className="bg-white rounded-lg shadow p-5 border border-gray-100">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{label}</p>
          {loading ? <div className="mt-2 h-8 w-20 bg-gray-200 rounded animate-pulse" /> : <p className="mt-2 text-2xl font-bold text-gray-900">{value}</p>}
        </div>
        <div className={`p-3 rounded-lg ${color}`}><Icon className="h-6 w-6 text-white" /></div>
      </div>
    </div>
  )
}
