"use client"

import { useState } from 'react'
import { useInventoryItems, useProducts, useCreateProduct, useCreateInventoryItem, useUpdateInventoryItem, type InventoryItem } from '@/services/inventory'
import { useAuth } from '@/providers/auth-provider'
import { Package, Plus, X, Edit3 } from 'lucide-react'

const STATUS_MAP: Record<string, { label: string; color: string }> = {
  normal: { label: '正常', color: 'bg-green-100 text-green-700' },
  low_stock: { label: '库存偏低', color: 'bg-yellow-100 text-yellow-700' },
  out_of_stock: { label: '缺货', color: 'bg-red-100 text-red-700' },
}

export default function InventoryPage() {
  const { user } = useAuth()
  const [statusFilter, setStatusFilter] = useState('')
  const [showProductModal, setShowProductModal] = useState(false)
  const [showInvModal, setShowInvModal] = useState(false)
  const [editingItem, setEditingItem] = useState<InventoryItem | null>(null)

  const { data, isLoading } = useInventoryItems({ status: statusFilter || undefined, page: 1, page_size: 100 })
  const { data: productsData } = useProducts({ page: 1, page_size: 100 })

  const items = data?.items || []
  const products = productsData?.items || []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">库存管理</h1>
          <p className="mt-1 text-sm text-gray-500">管理自家产品库存</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowProductModal(true)} className="flex items-center gap-1 px-4 py-2 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50">
            <Plus className="h-4 w-4" /> 新增产品
          </button>
          <button onClick={() => setShowInvModal(true)} className="flex items-center gap-1 px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600">
            <Plus className="h-4 w-4" /> 添加入库
          </button>
        </div>
      </div>

      {/* 筛选 */}
      <div className="flex gap-2">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">全部状态</option>
          <option value="normal">正常</option>
          <option value="low_stock">库存偏低</option>
          <option value="out_of_stock">缺货</option>
        </select>
      </div>

      {/* 库存表格 */}
      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 space-y-3">{[...Array(5)].map((_, i) => <div key={i} className="h-12 bg-gray-100 rounded animate-pulse" />)}</div>
        ) : items.length === 0 ? (
          <div className="text-center py-12">
            <Package className="mx-auto h-12 w-12 text-gray-300" />
            <p className="mt-4 text-gray-500">暂无库存数据</p>
            <p className="text-sm text-gray-400 mt-1">点击"添加入库"开始管理库存</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">产品名称</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">SKU</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">分类</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">库存量</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">安全库存</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">仓库</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">状态</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {items.map((item: InventoryItem) => (
                <tr key={item.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">{item.product_name || '-'}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.product_id?.slice(0, 8)}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">-</td>
                  <td className="px-4 py-3 text-sm text-right font-medium text-gray-900">{item.quantity} {item.unit || '件'}</td>
                  <td className="px-4 py-3 text-sm text-right text-gray-500">{item.safety_stock}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{item.warehouse || '-'}</td>
                  <td className="px-4 py-3 text-center">
                    <span className={`inline-block px-2 py-1 text-xs rounded ${STATUS_MAP[item.status]?.color || 'bg-gray-100 text-gray-700'}`}>
                      {STATUS_MAP[item.status]?.label || item.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-center">
                    <button onClick={() => setEditingItem(item)} className="text-blue-500 hover:text-blue-700">
                      <Edit3 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* 新增产品弹窗 */}
      {showProductModal && <ProductModal products={products} onClose={() => setShowProductModal(false)} />}

      {/* 添加入库弹窗 */}
      {showInvModal && <InventoryModal products={products} onClose={() => setShowInvModal(false)} />}

      {/* 编辑库存弹窗 */}
      {editingItem && <EditInventoryModal item={editingItem} onClose={() => setEditingItem(null)} />}
    </div>
  )
}

function ProductModal({ products, onClose }: { products: any[]; onClose: () => void }) {
  const mutation = useCreateProduct()
  const [form, setForm] = useState({ name: '', sku: '', category: '', spec: '', unit: '件', is_bom_root: false, description: '' })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate(form, { onSuccess: onClose })
  }

  return (
    <Modal title="新增产品" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-3">
        <Input label="产品名称 *" value={form.name} onChange={(v) => setForm({ ...form, name: v })} required />
        <Input label="SKU 编码 *" value={form.sku} onChange={(v) => setForm({ ...form, sku: v })} required />
        <div className="grid grid-cols-2 gap-3">
          <Input label="分类" value={form.category} onChange={(v) => setForm({ ...form, category: v })} />
          <Input label="计量单位" value={form.unit} onChange={(v) => setForm({ ...form, unit: v })} />
        </div>
        <Input label="规格参数" value={form.spec} onChange={(v) => setForm({ ...form, spec: v })} />
        <div>
          <label className="flex items-center gap-2 text-sm text-gray-700">
            <input type="checkbox" checked={form.is_bom_root} onChange={(e) => setForm({ ...form, is_bom_root: e.target.checked })} className="rounded" />
            是否为 BOM 成品（可拆解为零件）
          </label>
        </div>
        <Input label="描述" value={form.description} onChange={(v) => setForm({ ...form, description: v })} />
        {mutation.isError && <p className="text-sm text-red-500">创建失败，请检查 SKU 是否重复</p>}
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          <button type="submit" disabled={mutation.isPending} className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {mutation.isPending ? '创建中...' : '创建'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

function InventoryModal({ products, onClose }: { products: any[]; onClose: () => void }) {
  const mutation = useCreateInventoryItem()
  const [form, setForm] = useState({ product_id: '', quantity: 0, safety_stock: 0, warehouse: '', location: '' })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate(form, { onSuccess: onClose })
  }

  return (
    <Modal title="添加入库" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-3">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">选择产品 *</label>
          <select value={form.product_id} onChange={(e) => setForm({ ...form, product_id: e.target.value })} required
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500">
            <option value="">请选择产品</option>
            {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
          </select>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="库存数量 *" type="number" value={String(form.quantity)} onChange={(v) => setForm({ ...form, quantity: Number(v) })} required />
          <Input label="安全库存" type="number" value={String(form.safety_stock)} onChange={(v) => setForm({ ...form, safety_stock: Number(v) })} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="仓库" value={form.warehouse} onChange={(v) => setForm({ ...form, warehouse: v })} />
          <Input label="库位" value={form.location} onChange={(v) => setForm({ ...form, location: v })} />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          <button type="submit" disabled={mutation.isPending} className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {mutation.isPending ? '添加中...' : '添加'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

function EditInventoryModal({ item, onClose }: { item: InventoryItem; onClose: () => void }) {
  const mutation = useUpdateInventoryItem()
  const [form, setForm] = useState({ quantity: item.quantity, safety_stock: item.safety_stock, warehouse: item.warehouse || '', location: item.location || '' })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate({ id: item.id, ...form }, { onSuccess: onClose })
  }

  return (
    <Modal title={`编辑库存 - ${item.product_name || ''}`} onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-3">
        <Input label="库存数量" type="number" value={String(form.quantity)} onChange={(v) => setForm({ ...form, quantity: Number(v) })} />
        <Input label="安全库存" type="number" value={String(form.safety_stock)} onChange={(v) => setForm({ ...form, safety_stock: Number(v) })} />
        <div className="grid grid-cols-2 gap-3">
          <Input label="仓库" value={form.warehouse} onChange={(v) => setForm({ ...form, warehouse: v })} />
          <Input label="库位" value={form.location} onChange={(v) => setForm({ ...form, location: v })} />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          <button type="submit" disabled={mutation.isPending} className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {mutation.isPending ? '保存中...' : '保存'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

// ─── 通用组件 ───

function Modal({ title, children, onClose }: { title: string; children: React.ReactNode; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded"><X className="h-4 w-4 text-gray-500" /></button>
        </div>
        {children}
      </div>
    </div>
  )
}

function Input({ label, value, onChange, type = 'text', required }: { label: string; value: string; onChange: (v: string) => void; type?: string; required?: boolean }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      <input type={type} value={value} onChange={(e) => onChange(e.target.value)} required={required}
        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" />
    </div>
  )
}
