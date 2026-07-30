"use client"

import { useState } from 'react'
import { useDeals, usePinDeal, useUnpinDeal } from '@/services/deals'
import { formatDate } from '@/lib/utils'
import { Pin, PinOff, TrendingUp, X } from 'lucide-react'

export default function DealsPage() {
  const [direction, setDirection] = useState('')
  const [pinModal, setPinModal] = useState<string | null>(null)

  const { data, isLoading } = useDeals({ direction: direction || undefined, page: 1, page_size: 100 })
  const deals = data?.items || []
  const pinned = deals.filter((d: any) => d.is_pinned)
  const unpinned = deals.filter((d: any) => !d.is_pinned)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">成交记录</h1>
        <p className="mt-1 text-sm text-gray-500">最新成交自动排位第一，可置顶 10 条</p>
      </div>

      <div className="flex gap-1 border border-gray-200 rounded-lg p-1 w-fit">
        {[
          { v: '', l: '全部' },
          { v: 'buy', l: '采购记录' },
          { v: 'sell', l: '销售记录' },
        ].map((t) => (
          <button key={t.v} onClick={() => setDirection(t.v)}
            className={`px-3 py-1 text-sm rounded ${direction === t.v ? 'bg-blue-500 text-white' : 'text-gray-600 hover:bg-gray-100'}`}>
            {t.l}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="space-y-3">{[...Array(5)].map((_, i) => <div key={i} className="h-20 bg-gray-100 rounded-lg animate-pulse" />)}</div>
      ) : deals.length === 0 ? (
        <div className="text-center py-12">
          <TrendingUp className="mx-auto h-12 w-12 text-gray-300" />
          <p className="mt-4 text-gray-500">暂无成交记录</p>
          <p className="text-sm text-gray-400 mt-1">完成订单后会自动生成成交记录</p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* 置顶区域 */}
          {pinned.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-1">
                <Pin className="h-4 w-4 text-blue-500" /> 置顶记录 ({pinned.length}/10)
              </h3>
              <div className="space-y-2">
                {pinned.sort((a: any, b: any) => (a.pin_order || 0) - (b.pin_order || 0)).map((deal: any) => (
                  <DealCard key={deal.id} deal={deal} pinned onUnpin={() => {}} onPin={() => setPinModal(deal.id)} />
                ))}
              </div>
            </div>
          )}

          {/* 普通区域 */}
          <div>
            {pinned.length > 0 && <h3 className="text-sm font-medium text-gray-700 mb-3">最近成交</h3>}
            <div className="space-y-2">
              {unpinned.map((deal: any) => (
                <DealCard key={deal.id} deal={deal} onPin={() => setPinModal(deal.id)} onUnpin={() => {}} />
              ))}
            </div>
          </div>
        </div>
      )}

      {pinModal && <PinModal dealId={pinModal} onClose={() => setPinModal(null)} />}
    </div>
  )
}

function DealCard({ deal, pinned, onPin, onUnpin }: { deal: any; pinned?: boolean; onPin: () => void; onUnpin: () => void }) {
  const unpinMut = useUnpinDeal()
  return (
    <div className={`bg-white border rounded-lg p-4 flex items-center justify-between ${pinned ? 'border-blue-300 bg-blue-50/30' : 'border-gray-200'}`}>
      <div className="flex items-center gap-3">
        {pinned && (
          <span className="flex items-center justify-center h-8 w-8 rounded-full bg-blue-100 text-blue-600 text-xs font-bold">
            {deal.pin_order}
          </span>
        )}
        <div>
          <div className="flex items-center gap-2">
            <span className={`px-2 py-0.5 text-xs rounded ${deal.direction === 'buy' ? 'bg-blue-100 text-blue-700' : 'bg-green-100 text-green-700'}`}>
              {deal.direction === 'buy' ? '采购' : '销售'}
            </span>
            <span className="text-sm font-medium text-gray-900">{deal.partner_name || '未知企业'}</span>
            <span className="text-xs text-gray-400">{deal.order_no}</span>
          </div>
          <p className="text-sm text-gray-500 mt-1">{deal.product_summary || '-'}</p>
          <p className="text-xs text-gray-400 mt-1">{formatDate(deal.completed_at)}</p>
        </div>
      </div>
      <div>
        {pinned ? (
          <button onClick={() => unpinMut.mutate(deal.id)} disabled={unpinMut.isPending}
            className="flex items-center gap-1 px-2 py-1 text-xs text-red-500 hover:bg-red-50 rounded">
            <PinOff className="h-3 w-3" /> 取消置顶
          </button>
        ) : (
          <button onClick={onPin}
            className="flex items-center gap-1 px-2 py-1 text-xs text-blue-500 hover:bg-blue-50 rounded">
            <Pin className="h-3 w-3" /> 置顶
          </button>
        )}
      </div>
    </div>
  )
}

function PinModal({ dealId, onClose }: { dealId: string; onClose: () => void }) {
  const [pinOrder, setPinOrder] = useState(1)
  const pinMut = usePinDeal()

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-sm mx-4 p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">设置置顶序号</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded"><X className="h-4 w-4 text-gray-500" /></button>
        </div>
        <p className="text-sm text-gray-500 mb-3">置顶序号 1~10，序号越小排越前</p>
        <select value={pinOrder} onChange={(e) => setPinOrder(Number(e.target.value))}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg mb-4">
          {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => <option key={n} value={n}>第 {n} 位</option>)}
        </select>
        <div className="flex justify-end gap-2">
          <button onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          <button onClick={() => pinMut.mutate({ id: dealId, pin_order: pinOrder }, { onSuccess: onClose })}
            disabled={pinMut.isPending}
            className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {pinMut.isPending ? '设置中...' : '确认置顶'}
          </button>
        </div>
      </div>
    </div>
  )
}
