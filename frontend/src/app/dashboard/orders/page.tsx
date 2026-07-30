"use client"

import { useState } from 'react'
import { useOrders, useOrder, useConfirmOrder, useCompleteOrder, useCancelOrder, type Order } from '@/services/orders'
import { useAuth } from '@/providers/auth-provider'
import { ORDER_STATUS_MAP } from '@/lib/constants'
import { formatDate } from '@/lib/utils'
import { X, Package } from 'lucide-react'

export default function OrdersPage() {
  const { user } = useAuth()
  const [direction, setDirection] = useState<string>('')
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedOrder, setSelectedOrder] = useState<string | null>(null)

  const { data, isLoading } = useOrders({ direction: direction || undefined, status: statusFilter || undefined, page: 1 })
  const orders = data?.items || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">订单管理</h1>
        <p className="mt-1 text-sm text-gray-500">管理采购和销售订单</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="flex gap-1 border border-gray-200 rounded-lg p-1">
          {[
            { v: '', l: '全部' },
            { v: 'outbound', l: '我发出的' },
            { v: 'inbound', l: '我收到的' },
          ].map((t) => (
            <button key={t.v} onClick={() => setDirection(t.v)}
              className={`px-3 py-1 text-sm rounded ${direction === t.v ? 'bg-blue-500 text-white' : 'text-gray-600 hover:bg-gray-100'}`}>
              {t.l}
            </button>
          ))}
        </div>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg text-sm">
          <option value="">全部状态</option>
          {Object.entries(ORDER_STATUS_MAP).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
        </select>
      </div>

      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 space-y-3">{[...Array(5)].map((_, i) => <div key={i} className="h-12 bg-gray-100 rounded animate-pulse" />)}</div>
        ) : orders.length === 0 ? (
          <div className="text-center py-12">
            <Package className="mx-auto h-12 w-12 text-gray-300" />
            <p className="mt-4 text-gray-500">暂无订单</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">订单号</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">对方企业</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">方向</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">状态</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">产品</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">创建时间</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {orders.map((order: Order) => {
                const isBuyer = order.buyer_tenant_id === user?.tenant_id
                const partnerName = isBuyer ? order.seller_name : order.buyer_name
                return (
                  <tr key={order.id} className="hover:bg-gray-50 cursor-pointer" onClick={() => setSelectedOrder(order.id)}>
                    <td className="px-4 py-3 text-sm font-medium text-blue-600">{order.order_no}</td>
                    <td className="px-4 py-3 text-sm text-gray-900">{partnerName || '-'}</td>
                    <td className="px-4 py-3 text-sm">
                      <span className={`px-2 py-0.5 text-xs rounded ${isBuyer ? 'bg-blue-100 text-blue-700' : 'bg-green-100 text-green-700'}`}>
                        {isBuyer ? '采购' : '销售'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span className={`inline-block px-2 py-1 text-xs rounded ${ORDER_STATUS_MAP[order.status]?.color || 'bg-gray-100'}`}>
                        {ORDER_STATUS_MAP[order.status]?.label || order.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500 max-w-xs truncate">
                      {order.items?.map((i: any) => `${i.product_name || i.product_id?.slice(0, 6)} x${i.quantity}`).join(', ') || '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500">{formatDate(order.created_at)}</td>
                    <td className="px-4 py-3 text-center" onClick={(e) => e.stopPropagation()}>
                      <OrderActions order={order} isBuyer={isBuyer} />
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {selectedOrder && <OrderDetailModal orderId={selectedOrder} onClose={() => setSelectedOrder(null)} />}
    </div>
  )
}

function OrderActions({ order, isBuyer }: { order: Order; isBuyer: boolean }) {
  const confirmMut = useConfirmOrder()
  const completeMut = useCompleteOrder()
  const cancelMut = useCancelOrder()

  return (
    <div className="flex justify-center gap-1">
      {!isBuyer && order.status === 'pending' && (
        <button onClick={() => confirmMut.mutate(order.id)} disabled={confirmMut.isPending}
          className="px-2 py-1 text-xs bg-green-500 text-white rounded hover:bg-green-600 disabled:opacity-50">
          确认
        </button>
      )}
      {!isBuyer && order.status === 'confirmed' && (
        <button onClick={() => completeMut.mutate(order.id)} disabled={completeMut.isPending}
          className="px-2 py-1 text-xs bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50">
          完成
        </button>
      )}
      {order.status !== 'completed' && order.status !== 'cancelled' && (
        <button onClick={() => { if (confirm('确定取消该订单？')) cancelMut.mutate({ id: order.id }) }}
          className="px-2 py-1 text-xs bg-red-100 text-red-600 rounded hover:bg-red-200">
          取消
        </button>
      )}
    </div>
  )
}

function OrderDetailModal({ orderId, onClose }: { orderId: string; onClose: () => void }) {
  const { data: order, isLoading } = useOrder(orderId)

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-lg mx-4 p-6 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">订单详情</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded"><X className="h-4 w-4 text-gray-500" /></button>
        </div>
        {isLoading || !order ? (
          <div className="space-y-3">{[...Array(4)].map((_, i) => <div key={i} className="h-8 bg-gray-100 rounded animate-pulse" />)}</div>
        ) : (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><span className="text-gray-500">订单号:</span> <span className="font-medium">{order.order_no}</span></div>
              <div><span className="text-gray-500">状态:</span> <span className={`px-2 py-0.5 text-xs rounded ${ORDER_STATUS_MAP[order.status]?.color}`}>{ORDER_STATUS_MAP[order.status]?.label}</span></div>
              <div><span className="text-gray-500">买方:</span> {order.buyer_name || '-'}</div>
              <div><span className="text-gray-500">卖方:</span> {order.seller_name || '-'}</div>
              <div><span className="text-gray-500">创建时间:</span> {formatDate(order.created_at)}</div>
              <div><span className="text-gray-500">完成时间:</span> {order.completed_at ? formatDate(order.completed_at) : '-'}</div>
              {order.is_bom_split && <div className="col-span-2"><span className="text-xs px-2 py-0.5 bg-purple-100 text-purple-700 rounded">BOM 自动拆单</span></div>}
            </div>
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-2">产品明细</h3>
              <table className="w-full text-sm border border-gray-200 rounded">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-3 py-2 text-left">产品</th>
                    <th className="px-3 py-2 text-right">数量</th>
                  </tr>
                </thead>
                <tbody>
                  {order.items?.map((item: any) => (
                    <tr key={item.id} className="border-t border-gray-100">
                      <td className="px-3 py-2">{item.product_name || item.product_id?.slice(0, 8)}</td>
                      <td className="px-3 py-2 text-right">{item.quantity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {order.note && <div className="text-sm"><span className="text-gray-500">备注:</span> {order.note}</div>}
          </div>
        )}
      </div>
    </div>
  )
}
