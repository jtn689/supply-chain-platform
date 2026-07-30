"use client"

import { useState, useEffect } from 'react'
import { useSearchParams, useRouter } from 'next/navigation'
import { useCreateOrder } from '@/services/orders'
import { useRelationships } from '@/services/relationships'
import { useFriendInventory } from '@/services/inventory'
import { useAuth } from '@/providers/auth-provider'
import { Plus, Trash2, ShoppingCart } from 'lucide-react'

interface OrderLine {
  product_id: string
  product_name: string
  quantity: number
}

export default function NewOrderPage() {
  const { user } = useAuth()
  const router = useRouter()
  const searchParams = useSearchParams()
  const preselectedProduct = searchParams.get('product')
  const preselectedSeller = searchParams.get('seller')

  const { data: relData } = useRelationships({ status: 'accepted', page: 1, page_size: 100 })
  const friends = (relData?.items || []).map((r: any) => {
    const isResponder = r.responder_id === user?.tenant_id
    return {
      id: isResponder ? r.requester_id : r.responder_id,
      name: isResponder ? r.requester_name : r.responder_name,
    }
  })

  const [sellerId, setSellerId] = useState(preselectedSeller || '')
  const [lines, setLines] = useState<OrderLine[]>([])
  const [note, setNote] = useState('')
  const createMut = useCreateOrder()

  const { data: friendInv } = useFriendInventory(sellerId || null)
  const availableProducts = friendInv?.items || []

  useEffect(() => {
    if (preselectedProduct && availableProducts.length > 0) {
      const p = availableProducts.find((item: any) => item.product_id === preselectedProduct)
      if (p && !lines.find((l) => l.product_id === p.product_id)) {
        setLines([{ product_id: p.product_id, product_name: p.product_name, quantity: 1 }])
      }
    }
  }, [preselectedProduct, availableProducts])

  const addLine = (productId: string) => {
    const p = availableProducts.find((item: any) => item.product_id === productId)
    if (!p) return
    if (lines.find((l) => l.product_id === productId)) return
    setLines([...lines, { product_id: p.product_id, product_name: p.product_name, quantity: 1 }])
  }

  const updateQty = (productId: string, qty: number) => {
    setLines(lines.map((l) => l.product_id === productId ? { ...l, quantity: qty } : l))
  }

  const removeLine = (productId: string) => {
    setLines(lines.filter((l) => l.product_id !== productId))
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!sellerId || lines.length === 0) return
    createMut.mutate({
      seller_tenant_id: sellerId,
      items: lines.map((l) => ({ product_id: l.product_id, quantity: l.quantity })),
      note,
    }, {
      onSuccess: () => {
        alert('订单创建成功！已通知对方企业。')
        router.push('/dashboard/orders')
      },
    })
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">新建订单</h1>
        <p className="mt-1 text-sm text-gray-500">向好友企业下单采购</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* 选择卖方 */}
        <div className="bg-white rounded-lg shadow border border-gray-100 p-5">
          <label className="block text-sm font-medium text-gray-700 mb-2">选择供货方 *</label>
          <select value={sellerId} onChange={(e) => { setSellerId(e.target.value); setLines([]) }}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            required>
            <option value="">请选择好友企业</option>
            {friends.map((f: any) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        </div>

        {/* 选择产品 */}
        {sellerId && (
          <div className="bg-white rounded-lg shadow border border-gray-100 p-5">
            <label className="block text-sm font-medium text-gray-700 mb-2">添加产品</label>
            {availableProducts.length === 0 ? (
              <p className="text-sm text-gray-400">对方暂无可见库存</p>
            ) : (
              <select value="" onChange={(e) => { if (e.target.value) addLine(e.target.value); e.target.value = '' }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg">
                <option value="">选择产品添加到订单...</option>
                {availableProducts.map((p: any) => (
                  <option key={p.product_id} value={p.product_id} disabled={!!lines.find(l => l.product_id === p.product_id)}>
                    {p.product_name} (库存: {p.quantity} {p.unit || '件'})
                  </option>
                ))}
              </select>
            )}

            {/* 订单行 */}
            {lines.length > 0 && (
              <div className="mt-4 space-y-2">
                {lines.map((line) => (
                  <div key={line.product_id} className="flex items-center gap-3 p-2 bg-gray-50 rounded">
                    <span className="flex-1 text-sm font-medium text-gray-900">{line.product_name}</span>
                    <input type="number" min={1} value={line.quantity}
                      onChange={(e) => updateQty(line.product_id, Number(e.target.value))}
                      className="w-20 px-2 py-1 border border-gray-300 rounded text-sm text-center" />
                    <button type="button" onClick={() => removeLine(line.product_id)}
                      className="p-1 text-red-500 hover:bg-red-50 rounded">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 备注 */}
        <div className="bg-white rounded-lg shadow border border-gray-100 p-5">
          <label className="block text-sm font-medium text-gray-700 mb-2">订单备注</label>
          <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="可填写特殊要求或说明..." />
        </div>

        {/* 提交 */}
        <div className="flex justify-end gap-2">
          <button type="button" onClick={() => router.back()}
            className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          <button type="submit" disabled={!sellerId || lines.length === 0 || createMut.isPending}
            className="flex items-center gap-1 px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            <ShoppingCart className="h-4 w-4" />
            {createMut.isPending ? '提交中...' : '提交订单'}
          </button>
        </div>
      </form>
    </div>
  )
}
