"use client"

import { useState } from 'react'
import { useBOMNodes, useBOMTree, useCreateBOMNode, useAddBOMItem, useDeleteBOMItem, useSupplierMappings, useCreateSupplierMapping, useDeleteSupplierMapping, useSplitOrder } from '@/services/bom'
import { useProducts } from '@/services/inventory'
import { useRelationships } from '@/services/relationships'
import { useOrders } from '@/services/orders'
import { useAuth } from '@/providers/auth-provider'
import { formatDate } from '@/lib/utils'
import { Network, Plus, Trash2, ChevronRight, Package, Link2, Split } from 'lucide-react'

export default function BOMPage() {
  const [selectedNode, setSelectedNode] = useState<string | null>(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [showAddItemModal, setShowAddItemModal] = useState(false)
  const [showMappingModal, setShowMappingModal] = useState(false)
  const [showSplitModal, setShowSplitModal] = useState(false)

  const { data: bomNodes, isLoading } = useBOMNodes()
  const nodes = bomNodes?.items || []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">BOM 管理</h1>
          <p className="mt-1 text-sm text-gray-500">物料清单与供应商映射管理</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowMappingModal(true)} className="flex items-center gap-1 px-3 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">
            <Link2 className="h-4 w-4" /> 供应商映射
          </button>
          <button onClick={() => setShowSplitModal(true)} className="flex items-center gap-1 px-3 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">
            <Split className="h-4 w-4" /> BOM 拆单
          </button>
          <button onClick={() => setShowCreateModal(true)} className="flex items-center gap-1 px-3 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600">
            <Plus className="h-4 w-4" /> 新建 BOM
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* BOM 列表 */}
        <div className="lg:col-span-1">
          <h3 className="text-sm font-medium text-gray-700 mb-3">BOM 列表</h3>
          {isLoading ? (
            <div className="space-y-2">{[...Array(3)].map((_, i) => <div key={i} className="h-16 bg-gray-100 rounded animate-pulse" />)}</div>
          ) : nodes.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              <Network className="mx-auto h-8 w-8 mb-2" />
              <p className="text-sm">暂无 BOM</p>
            </div>
          ) : (
            <div className="space-y-2">
              {nodes.map((node: any) => (
                <button key={node.id} onClick={() => setSelectedNode(node.id)}
                  className={`w-full text-left p-3 rounded-lg border transition-colors ${selectedNode === node.id ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:bg-gray-50'}`}>
                  <p className="font-medium text-sm text-gray-900">{node.root_product_name || node.root_product_id.slice(0, 8)}</p>
                  <p className="text-xs text-gray-400 mt-1">版本 {node.version} · {formatDate(node.created_at)}</p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* BOM 树 */}
        <div className="lg:col-span-2">
          {selectedNode ? (
            <BOMTreeView nodeId={selectedNode} onAddItem={() => setShowAddItemModal(true)} />
          ) : (
            <div className="bg-white rounded-lg shadow border border-gray-100 p-12 text-center">
              <Network className="mx-auto h-12 w-12 text-gray-300" />
              <p className="mt-4 text-gray-500">选择左侧 BOM 查看树结构</p>
            </div>
          )}
        </div>
      </div>

      {showCreateModal && <CreateBOMModal onClose={() => setShowCreateModal(false)} />}
      {showAddItemModal && selectedNode && <AddBOMItemModal nodeId={selectedNode} onClose={() => setShowAddItemModal(false)} />}
      {showMappingModal && <SupplierMappingModal onClose={() => setShowMappingModal(false)} />}
      {showSplitModal && <SplitOrderModal onClose={() => setShowSplitModal(false)} />}
    </div>
  )
}

function BOMTreeView({ nodeId, onAddItem }: { nodeId: string; onAddItem: () => void }) {
  const { data: tree, isLoading } = useBOMTree(nodeId)
  const deleteMut = useDeleteBOMItem()

  if (isLoading) return <div className="h-64 bg-gray-100 rounded animate-pulse" />

  const renderTree = (items: any[], depth = 0) => (
    <div className={depth > 0 ? 'ml-6 border-l-2 border-gray-100 pl-4' : ''}>
      {items.map((item: any) => (
        <div key={item.id} className="py-2">
          <div className="flex items-center gap-2 group">
            <ChevronRight className="h-4 w-4 text-gray-400" />
            <Package className={`h-4 w-4 ${item.is_leaf ? 'text-green-500' : 'text-blue-500'}`} />
            <span className="text-sm font-medium text-gray-900">{item.component_name || item.component_product_id.slice(0, 8)}</span>
            <span className="text-xs text-gray-400">× {item.quantity} {item.unit || '件'}</span>
            {item.is_leaf && <span className="text-xs px-1.5 py-0.5 bg-green-100 text-green-700 rounded">零件</span>}
            <button onClick={() => { if (confirm('删除此项？')) deleteMut.mutate(item.id) }}
              className="opacity-0 group-hover:opacity-100 p-1 text-red-400 hover:bg-red-50 rounded">
              <Trash2 className="h-3 w-3" />
            </button>
          </div>
          {item.children && item.children.length > 0 && renderTree(item.children, depth + 1)}
        </div>
      ))}
    </div>
  )

  return (
    <div className="bg-white rounded-lg shadow border border-gray-100 p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="font-semibold text-gray-900">{tree?.node?.root_product_name || 'BOM'}</h3>
          <p className="text-xs text-gray-400">版本 {tree?.node?.version} · {tree?.node?.description || '无描述'}</p>
        </div>
        <button onClick={onAddItem} className="flex items-center gap-1 px-3 py-1 text-xs bg-blue-500 text-white rounded hover:bg-blue-600">
          <Plus className="h-3 w-3" /> 添加子项
        </button>
      </div>
      {tree?.items && tree.items.length > 0 ? renderTree(tree.items) : <p className="text-sm text-gray-400 py-4 text-center">暂无子项，点击"添加子项"开始构建 BOM</p>}
    </div>
  )
}

function CreateBOMModal({ onClose }: { onClose: () => void }) {
  const { data: productsData } = useProducts({ page: 1, page_size: 100 })
  const products = (productsData?.items || []).filter((p: any) => p.is_bom_root)
  const createMut = useCreateBOMNode()
  const [form, setForm] = useState({ root_product_id: '', version: '1.0', description: '' })

  return (
    <Modal title="新建 BOM" onClose={onClose}>
      <form onSubmit={(e) => { e.preventDefault(); createMut.mutate(form, { onSuccess: onClose }) }} className="space-y-3">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">成品/组装件 *</label>
          <select value={form.root_product_id} onChange={(e) => setForm({ ...form, root_product_id: e.target.value })} required
            className="w-full px-3 py-2 border border-gray-300 rounded-lg">
            <option value="">请选择产品（需标记为 BOM 成品）</option>
            {products.map((p: any) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
          </select>
          {products.length === 0 && <p className="text-xs text-gray-400 mt-1">提示：先在库存管理中创建产品并勾选"BOM 成品"</p>}
        </div>
        <Input label="版本号" value={form.version} onChange={(v) => setForm({ ...form, version: v })} />
        <Input label="描述" value={form.description} onChange={(v) => setForm({ ...form, description: v })} />
        <FormActions onClose={onClose} loading={createMut.isPending} />
      </form>
    </Modal>
  )
}

function AddBOMItemModal({ nodeId, onClose }: { nodeId: string; onClose: () => void }) {
  const { data: tree } = useBOMTree(nodeId)
  const { data: productsData } = useProducts({ page: 1, page_size: 100 })
  const products = productsData?.items || []
  const addMut = useAddBOMItem()
  const [form, setForm] = useState({ parent_item_id: '', component_product_id: '', quantity: 1, unit: '件', is_leaf: false })

  // 获取所有 BOM 项作为父项选项
  const allItems: any[] = []
  const collect = (items: any[]) => { items.forEach((i: any) => { allItems.push(i); if (i.children) collect(i.children) }) }
  if (tree?.items) collect(tree.items)

  return (
    <Modal title="添加 BOM 子项" onClose={onClose}>
      <form onSubmit={(e) => { e.preventDefault(); addMut.mutate({ nodeId, ...form, parent_item_id: form.parent_item_id || undefined }, { onSuccess: onClose }) }} className="space-y-3">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">父级（空=根的直接子件）</label>
          <select value={form.parent_item_id} onChange={(e) => setForm({ ...form, parent_item_id: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg">
            <option value="">-- 根节点 --</option>
            {allItems.map((i: any) => <option key={i.id} value={i.id}>{'  '.repeat(i.level - 1)}{i.component_name} × {i.quantity}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">子件产品 *</label>
          <select value={form.component_product_id} onChange={(e) => setForm({ ...form, component_product_id: e.target.value })} required
            className="w-full px-3 py-2 border border-gray-300 rounded-lg">
            <option value="">请选择产品</option>
            {products.map((p: any) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
          </select>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="数量 *" type="number" value={String(form.quantity)} onChange={(v) => setForm({ ...form, quantity: Number(v) })} />
          <Input label="单位" value={form.unit} onChange={(v) => setForm({ ...form, unit: v })} />
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" checked={form.is_leaf} onChange={(e) => setForm({ ...form, is_leaf: e.target.checked })} className="rounded" />
          叶子节点（零件，绑定供应商）
        </label>
        <FormActions onClose={onClose} loading={addMut.isPending} />
      </form>
    </Modal>
  )
}

function SupplierMappingModal({ onClose }: { onClose: () => void }) {
  const { data: mappings } = useSupplierMappings()
  const { data: productsData } = useProducts({ page: 1, page_size: 100 })
  const { data: relData } = useRelationships({ status: 'accepted', page: 1, page_size: 100 })
  const { user } = useAuth()
  const createMut = useCreateSupplierMapping()
  const deleteMut = useDeleteSupplierMapping()
  const friends = (relData?.items || []).map((r: any) => ({
    id: r.responder_id === user?.tenant_id ? r.requester_id : r.responder_id,
    name: r.responder_id === user?.tenant_id ? r.requester_name : r.responder_name,
  }))
  const [form, setForm] = useState({ product_id: '', supplier_tenant_id: '', priority: 1, quota_ratio: 1.0, lead_time_days: 7 })

  return (
    <Modal title="零件-供应商映射" onClose={onClose}>
      <div className="space-y-4">
        <form onSubmit={(e) => { e.preventDefault(); createMut.mutate(form, { onSuccess: () => setForm({ product_id: '', supplier_tenant_id: '', priority: 1, quota_ratio: 1.0, lead_time_days: 7 }) }) }} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">零件产品 *</label>
            <select value={form.product_id} onChange={(e) => setForm({ ...form, product_id: e.target.value })} required className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option value="">请选择</option>
              {(productsData?.items || []).map((p: any) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">供应商 *</label>
            <select value={form.supplier_tenant_id} onChange={(e) => setForm({ ...form, supplier_tenant_id: e.target.value })} required className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option value="">请选择好友企业</option>
              {friends.map((f: any) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <Input label="优先级" type="number" value={String(form.priority)} onChange={(v) => setForm({ ...form, priority: Number(v) })} />
            <Input label="配额比例" type="number" value={String(form.quota_ratio)} onChange={(v) => setForm({ ...form, quota_ratio: Number(v) })} />
            <Input label="交期(天)" type="number" value={String(form.lead_time_days)} onChange={(v) => setForm({ ...form, lead_time_days: Number(v) })} />
          </div>
          <button type="submit" disabled={createMut.isPending} className="w-full px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {createMut.isPending ? '添加中...' : '添加映射'}
          </button>
        </form>

        <div className="border-t pt-3 max-h-48 overflow-y-auto">
          {(mappings || []).length === 0 ? <p className="text-sm text-gray-400 text-center py-2">暂无映射</p> : (
            <div className="space-y-1">
              {(mappings || []).map((m: any) => (
                <div key={m.id} className="flex items-center justify-between p-2 bg-gray-50 rounded text-sm">
                  <span>{m.product_name} → {m.supplier_name} (P{m.priority})</span>
                  <button onClick={() => deleteMut.mutate(m.id)} className="text-red-400 hover:text-red-600"><Trash2 className="h-3 w-3" /></button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Modal>
  )
}

function SplitOrderModal({ onClose }: { onClose: () => void }) {
  const { data: ordersData } = useOrders({ direction: 'inbound', status: 'pending', page: 1, page_size: 50 })
  const splitMut = useSplitOrder()
  const [result, setResult] = useState<any>(null)
  const orders = (ordersData?.items || []).filter((o: any) => o.is_bom_split === false)

  return (
    <Modal title="BOM 自动拆单" onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-gray-500">选择一个收到的成品订单，系统将按 BOM 自动向各供应商下单</p>
        <div className="space-y-1 max-h-48 overflow-y-auto">
          {orders.length === 0 ? <p className="text-sm text-gray-400 text-center py-4">暂无可拆单的订单</p> : orders.map((o: any) => (
            <button key={o.id} onClick={() => splitMut.mutate(o.id, { onSuccess: setResult })}
              className="w-full text-left p-2 border border-gray-200 rounded hover:bg-blue-50 text-sm">
              <span className="font-medium text-blue-600">{o.order_no}</span>
              <span className="text-gray-500 ml-2">{o.buyer_name}</span>
            </button>
          ))}
        </div>
        {result && (
          <div className="border-t pt-3 space-y-2">
            <h4 className="text-sm font-medium text-gray-700">拆单结果</h4>
            {result.split_orders?.length > 0 ? (
              result.split_orders.map((so: any) => (
                <div key={so.order_id} className="p-2 bg-green-50 rounded text-sm">
                  ✓ 子订单 {so.order_no} → {so.supplier_name} ({so.items_count} 个零件)
                </div>
              ))
            ) : <p className="text-sm text-gray-400">无拆单生成</p>}
            {result.shortage_warnings?.length > 0 && (
              <div className="space-y-1">
                {result.shortage_warnings.map((sw: any, i: number) => (
                  <div key={i} className="p-2 bg-red-50 rounded text-sm text-red-700">
                    ⚠ {sw.product_name || sw.product_id}: {sw.reason}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </Modal>
  )
}

// ─── 通用组件 ───
function Modal({ title, children, onClose }: { title: string; children: React.ReactNode; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded">✕</button>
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
function FormActions({ onClose, loading }: { onClose: () => void; loading: boolean }) {
  return (
    <div className="flex justify-end gap-2 pt-2">
      <button type="button" onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
      <button type="submit" disabled={loading} className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
        {loading ? '提交中...' : '确认'}
      </button>
    </div>
  )
}
