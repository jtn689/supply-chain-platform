"use client"

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { useAuth } from '@/providers/auth-provider'
import { useProducts } from '@/services/inventory'
import { Building2, DollarSign, X, Plus, Trash2 } from 'lucide-react'
import { formatDate } from '@/lib/utils'

export default function SettingsPage() {
  const [tab, setTab] = useState<'tenant' | 'prices' | 'users'>('tenant')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">企业设置</h1>
        <p className="mt-1 text-sm text-gray-500">管理企业信息、价格和用户</p>
      </div>

      <div className="flex gap-1 border-b border-gray-200">
        {[
          { v: 'tenant', l: '企业信息', icon: Building2 },
          { v: 'prices', l: '价格管理', icon: DollarSign },
          { v: 'users', l: '用户管理', icon: Plus },
        ].map((t) => (
          <button key={t.v} onClick={() => setTab(t.v as any)}
            className={`px-4 py-2 text-sm font-medium border-b-2 ${tab === t.v ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'}`}>
            {t.l}
          </button>
        ))}
      </div>

      {tab === 'tenant' && <TenantTab />}
      {tab === 'prices' && <PricesTab />}
      {tab === 'users' && <UsersTab />}
    </div>
  )
}

function TenantTab() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const { data: tenant, isLoading } = useQuery({
    queryKey: ['my-tenant', user?.tenant_id],
    queryFn: async () => {
      if (!user?.tenant_id) return null
      const { data } = await apiClient.get(`/api/v1/tenants/${user.tenant_id}`)
      return data
    },
    enabled: !!user?.tenant_id,
  })

  const [form, setForm] = useState<any>(null)
  const updateMut = useMutation({
    mutationFn: async (payload: any) => {
      const { data } = await apiClient.put(`/api/v1/tenants/${user?.tenant_id}`, payload)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['my-tenant'] }),
  })

  if (isLoading) return <div className="h-64 bg-gray-100 rounded animate-pulse" />
  if (!tenant) return <p className="text-gray-500">未找到企业信息</p>

  const current = form || tenant

  return (
    <div className="bg-white rounded-lg shadow border border-gray-100 p-6 max-w-2xl">
      <form onSubmit={(e) => { e.preventDefault(); updateMut.mutate(current) }} className="space-y-4">
        <Field label="企业名称" value={current.name || ''} onChange={(v) => setForm({ ...current, name: v })} />
        <div className="grid grid-cols-2 gap-4">
          <Field label="简称" value={current.short_name || ''} onChange={(v) => setForm({ ...current, short_name: v })} />
          <Field label="行业" value={current.industry || ''} onChange={(v) => setForm({ ...current, industry: v })} />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <Field label="联系电话" value={current.contact_phone || ''} onChange={(v) => setForm({ ...current, contact_phone: v })} />
          <Field label="联系邮箱" value={current.contact_email || ''} onChange={(v) => setForm({ ...current, contact_email: v })} />
        </div>
        <Field label="地址" value={current.address || ''} onChange={(v) => setForm({ ...current, address: v })} />
        <div className="grid grid-cols-2 gap-4">
          <Field label="企业微信 Webhook" value={current.wecom_webhook_url || ''} onChange={(v) => setForm({ ...current, wecom_webhook_url: v })} placeholder="预留" />
          <Field label="钉钉 Webhook" value={current.dingtalk_webhook_url || ''} onChange={(v) => setForm({ ...current, dingtalk_webhook_url: v })} placeholder="预留" />
        </div>
        <div className="flex justify-end">
          <button type="submit" disabled={updateMut.isPending}
            className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50">
            {updateMut.isPending ? '保存中...' : '保存修改'}
          </button>
        </div>
        {updateMut.isSuccess && <p className="text-sm text-green-600 text-right">保存成功</p>}
      </form>
    </div>
  )
}

function PricesTab() {
  const { data: prices } = useQuery({
    queryKey: ['prices'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/prices', { params: { page: 1, page_size: 100 } })
      return data
    },
  })
  const { data: productsData } = useProducts({ page: 1, page_size: 100 })
  const products = productsData?.items || []
  const deleteMut = useMutation({
    mutationFn: async (id: string) => { await apiClient.delete(`/api/v1/prices/${id}`) },
    onSuccess: () => location.reload(),
  })
  const [showAdd, setShowAdd] = useState(false)

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button onClick={() => setShowAdd(true)} className="flex items-center gap-1 px-3 py-1.5 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600">
          <Plus className="h-4 w-4" /> 添加价格
        </button>
      </div>

      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {(prices || []).length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <DollarSign className="mx-auto h-12 w-12 mb-2" />
            <p>暂无价格数据</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">产品</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">类型</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">金额</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">币种</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(prices || []).map((p: any) => (
                <tr key={p.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm">{p.product_name || p.product_id?.slice(0, 8)}</td>
                  <td className="px-4 py-3 text-sm">
                    <span className={`px-2 py-0.5 text-xs rounded ${p.price_type === 'cost' ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'}`}>
                      {p.price_type === 'cost' ? '成本价' : '展示价'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-right font-medium">¥{p.amount}</td>
                  <td className="px-4 py-3 text-sm">{p.currency}</td>
                  <td className="px-4 py-3 text-center">
                    <button onClick={() => deleteMut.mutate(p.id)} className="text-red-400 hover:text-red-600"><Trash2 className="h-4 w-4" /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showAdd && <AddPriceModal products={products} onClose={() => setShowAdd(false)} />}
    </div>
  )
}

function AddPriceModal({ products, onClose }: { products: any[]; onClose: () => void }) {
  const [form, setForm] = useState({ product_id: '', price_type: 'cost', amount: 0, currency: 'CNY' })
  const createMut = useMutation({
    mutationFn: async (payload: any) => { const { data } = await apiClient.post('/api/v1/prices/', payload); return data },
    onSuccess: () => { location.reload() },
  })

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">添加价格</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded"><X className="h-4 w-4 text-gray-500" /></button>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); createMut.mutate(form) }} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">产品 *</label>
            <select value={form.product_id} onChange={(e) => setForm({ ...form, product_id: e.target.value })} required className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option value="">请选择</option>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">价格类型 *</label>
            <select value={form.price_type} onChange={(e) => setForm({ ...form, price_type: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option value="cost">成本价（内部）</option>
              <option value="display">展示价（对好友）</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">金额 *</label>
              <input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: Number(e.target.value) })} required
                className="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">币种</label>
              <input value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm border border-gray-300 rounded-lg">取消</button>
            <button type="submit" disabled={createMut.isPending} className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg disabled:opacity-50">
              {createMut.isPending ? '添加中...' : '添加'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function UsersTab() {
  const { user } = useAuth()
  const { data, isLoading } = useQuery({
    queryKey: ['tenant-users'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/users', { params: { page: 1, page_size: 50 } })
      return data
    },
  })

  if (isLoading) return <div className="h-48 bg-gray-100 rounded animate-pulse" />

  const users = data?.items || []

  return (
    <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
      <table className="w-full">
        <thead className="bg-gray-50 border-b">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">用户名</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">显示名</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">电话</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">状态</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">创建时间</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {users.map((u: any) => (
            <tr key={u.id} className="hover:bg-gray-50">
              <td className="px-4 py-3 text-sm font-medium text-gray-900">{u.username}</td>
              <td className="px-4 py-3 text-sm">{u.display_name || '-'}</td>
              <td className="px-4 py-3 text-sm text-gray-500">{u.phone || '-'}</td>
              <td className="px-4 py-3 text-sm">
                <span className={`px-2 py-0.5 text-xs rounded ${u.status === 'active' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'}`}>
                  {u.status === 'active' ? '活跃' : '禁用'}
                </span>
              </td>
              <td className="px-4 py-3 text-sm text-gray-500">{formatDate(u.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Field({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      <input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder}
        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" />
    </div>
  )
}
