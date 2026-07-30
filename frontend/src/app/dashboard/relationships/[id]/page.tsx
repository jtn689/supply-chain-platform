"use client"

import { useParams, useRouter } from 'next/navigation'
import { useFriendInventory } from '@/services/inventory'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { ArrowLeft, ShoppingCart } from 'lucide-react'
import Link from 'next/link'

export default function FriendInventoryPage() {
  const params = useParams()
  const router = useRouter()
  const friendTenantId = params.id as string

  const { data: friendInfo } = useQuery({
    queryKey: ['tenant', friendTenantId],
    queryFn: async () => {
      const { data } = await apiClient.get(`/api/v1/tenants/${friendTenantId}`)
      return data
    },
  })

  const { data: invData, isLoading } = useFriendInventory(friendTenantId)

  const items = invData?.items || []

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link href="/dashboard/relationships" className="p-2 hover:bg-gray-100 rounded-lg">
          <ArrowLeft className="h-5 w-5 text-gray-500" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{friendInfo?.name || '好友库存'}</h1>
          <p className="mt-1 text-sm text-gray-500">{friendInfo?.industry || '五金行业'} · {friendInfo?.address || ''}</p>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 space-y-3">
            {[...Array(5)].map((_, i) => <div key={i} className="h-12 bg-gray-100 rounded animate-pulse" />)}
          </div>
        ) : items.length === 0 ? (
          <div className="text-center py-12">
            <ShoppingCart className="mx-auto h-12 w-12 text-gray-300" />
            <p className="mt-4 text-gray-500">对方暂无可见库存</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">产品名称</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">SKU</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">规格</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">分类</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">库存量</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">仓库</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {items.map((item: any, idx: number) => (
                <tr key={idx} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">{item.product_name}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.sku}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.spec || '-'}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.category || '-'}</td>
                  <td className="px-4 py-3 text-sm text-right">
                    <span className={`font-medium ${item.quantity <= 0 ? 'text-red-600' : 'text-gray-900'}`}>
                      {item.quantity} {item.unit || '件'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.warehouse || '-'}</td>
                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => router.push(`/dashboard/orders/new?product=${item.product_id}&seller=${friendTenantId}`)}
                      disabled={item.quantity <= 0}
                      className="inline-flex items-center gap-1 px-3 py-1 text-xs bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <ShoppingCart className="h-3 w-3" /> 下单
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
