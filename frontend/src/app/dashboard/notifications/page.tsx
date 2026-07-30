"use client"

import { useState } from 'react'
import { useMessages, useUnreadCount, useMarkRead, useMarkAllRead, useNotificationConfigs, useCreateNotificationConfig, useDeleteNotificationConfig } from '@/services/notifications'
import { useAuth } from '@/providers/auth-provider'
import { EVENT_TYPES } from '@/lib/constants'
import { formatDate } from '@/lib/utils'
import { Bell, CheckCheck, Trash2, Settings, X } from 'lucide-react'

const EVENT_LABELS: Record<string, string> = {
  order_created: '新订单创建',
  order_confirmed: '订单已确认',
  order_completed: '订单已完成',
  bom_split_created: 'BOM 拆单生成',
  low_stock_alert: '低库存预警',
  relationship_invite: '好友邀请',
}

export default function NotificationsPage() {
  const [tab, setTab] = useState<'messages' | 'config'>('messages')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">通知管理</h1>
        <p className="mt-1 text-sm text-gray-500">站内消息与通知接收人配置</p>
      </div>

      <div className="flex gap-1 border-b border-gray-200">
        <button onClick={() => setTab('messages')}
          className={`px-4 py-2 text-sm font-medium border-b-2 ${tab === 'messages' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'}`}>
          <Bell className="inline h-4 w-4 mr-1" /> 站内消息
        </button>
        <button onClick={() => setTab('config')}
          className={`px-4 py-2 text-sm font-medium border-b-2 ${tab === 'config' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'}`}>
          <Settings className="inline h-4 w-4 mr-1" /> 接收人配置
        </button>
      </div>

      {tab === 'messages' ? <MessagesTab /> : <ConfigTab />}
    </div>
  )
}

function MessagesTab() {
  const { data, isLoading } = useMessages({ page: 1, page_size: 50 })
  const markReadMut = useMarkRead()
  const markAllMut = useMarkAllRead()
  const messages = data?.items || []

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button onClick={() => markAllMut.mutate()} disabled={markAllMut.isPending || messages.length === 0}
          className="flex items-center gap-1 px-3 py-1.5 text-sm border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50">
          <CheckCheck className="h-4 w-4" /> 全部已读
        </button>
      </div>

      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {isLoading ? (
          <div className="p-4 space-y-2">{[...Array(5)].map((_, i) => <div key={i} className="h-16 bg-gray-100 rounded animate-pulse" />)}</div>
        ) : messages.length === 0 ? (
          <div className="text-center py-12">
            <Bell className="mx-auto h-12 w-12 text-gray-300" />
            <p className="mt-4 text-gray-500">暂无消息</p>
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {messages.map((msg: any) => (
              <div key={msg.id} className={`p-4 hover:bg-gray-50 ${!msg.is_read ? 'bg-blue-50/30' : ''}`}>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      {!msg.is_read && <span className="h-2 w-2 rounded-full bg-blue-500" />}
                      <p className="font-medium text-sm text-gray-900">{msg.title}</p>
                    </div>
                    <p className="text-sm text-gray-500 mt-1">{msg.content}</p>
                    <p className="text-xs text-gray-400 mt-1">{formatDate(msg.created_at)}</p>
                  </div>
                  {!msg.is_read && (
                    <button onClick={() => markReadMut.mutate(msg.id)}
                      className="text-xs text-blue-500 hover:text-blue-700">标为已读</button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function ConfigTab() {
  const { data: configs } = useNotificationConfigs()
  const createMut = useCreateNotificationConfig()
  const deleteMut = useDeleteNotificationConfig()
  const [showAdd, setShowAdd] = useState(false)

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button onClick={() => setShowAdd(true)} className="flex items-center gap-1 px-3 py-1.5 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600">
          <Settings className="h-4 w-4" /> 添加配置
        </button>
      </div>

      <div className="bg-white rounded-lg shadow border border-gray-100 overflow-hidden">
        {(configs || []).length === 0 ? (
          <div className="text-center py-12">
            <Settings className="mx-auto h-12 w-12 text-gray-300" />
            <p className="mt-4 text-gray-500">暂无通知配置</p>
            <p className="text-sm text-gray-400 mt-1">添加配置以指定谁接收哪种通知</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">事件</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">通道</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">接收人ID</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">角色标签</th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(configs || []).map((c: any) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm">{EVENT_LABELS[c.event_type] || c.event_type}</td>
                  <td className="px-4 py-3 text-sm">{c.channel === 'inapp' ? '站内消息' : c.channel}</td>
                  <td className="px-4 py-3 text-sm text-gray-500">{c.receiver_user_id?.slice(0, 8)}</td>
                  <td className="px-4 py-3 text-sm">{c.receiver_role_label || '-'}</td>
                  <td className="px-4 py-3 text-center">
                    <button onClick={() => deleteMut.mutate(c.id)} className="text-red-400 hover:text-red-600">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showAdd && <AddConfigModal onClose={() => setShowAdd(false)} />}
    </div>
  )
}

function AddConfigModal({ onClose }: { onClose: () => void }) {
  const createMut = useCreateNotificationConfig()
  const [form, setForm] = useState({ event_type: 'order_created', channel: 'inapp', receiver_user_id: '', receiver_role_label: '' })

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">添加通知配置</h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded"><X className="h-4 w-4 text-gray-500" /></button>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); createMut.mutate(form, { onSuccess: onClose }) }} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">事件类型 *</label>
            <select value={form.event_type} onChange={(e) => setForm({ ...form, event_type: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              {EVENT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">通知通道 *</label>
            <select value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option value="inapp">站内消息</option>
              <option value="wechat_work_bot">企业微信机器人（预留）</option>
              <option value="dingtalk_bot">钉钉机器人（预留）</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">接收人用户ID *</label>
            <input value={form.receiver_user_id} onChange={(e) => setForm({ ...form, receiver_user_id: e.target.value })} required
              placeholder="输入用户 UUID" className="w-full px-3 py-2 border border-gray-300 rounded-lg" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">角色标签</label>
            <input value={form.receiver_role_label} onChange={(e) => setForm({ ...form, receiver_role_label: e.target.value })}
              placeholder="如：老板、生产经理" className="w-full px-3 py-2 border border-gray-300 rounded-lg" />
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
