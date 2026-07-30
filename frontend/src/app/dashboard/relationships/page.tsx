"use client"

import { useState } from 'react'
import { useRelationships, useCreateInvitation, useAcceptInvitation, useRejectInvitation, useBlockRelationship, useTenants } from '@/services/relationships'
import { useAuth } from '@/providers/auth-provider'
import { formatDate } from '@/lib/utils'
import { Users, Search, UserPlus, Check, X, Ban } from 'lucide-react'
import Link from 'next/link'

export default function RelationshipsPage() {
  const { user } = useAuth()
  const [tab, setTab] = useState<'friends' | 'discover'>('friends')
  const [searchQuery, setSearchQuery] = useState('')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">好友管理</h1>
        <p className="mt-1 text-sm text-gray-500">管理供应链上下游企业关系</p>
      </div>

      {/* Tab 切换 */}
      <div className="flex gap-1 border-b border-gray-200">
        <button
          onClick={() => setTab('friends')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            tab === 'friends' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Users className="inline h-4 w-4 mr-1" />
          我的好友
        </button>
        <button
          onClick={() => setTab('discover')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            tab === 'discover' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Search className="inline h-4 w-4 mr-1" />
          发现企业
        </button>
      </div>

      {tab === 'friends' ? <FriendsTab userTenantId={user?.tenant_id} /> : <DiscoverTab userTenantId={user?.tenant_id} searchQuery={searchQuery} setSearchQuery={setSearchQuery} />}
    </div>
  )
}

function FriendsTab({ userTenantId }: { userTenantId?: string }) {
  const { data, isLoading } = useRelationships({ page: 1, page_size: 100 })
  const blockMutation = useBlockRelationship()

  if (isLoading) {
    return <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">{[...Array(6)].map((_, i) => <div key={i} className="h-32 bg-gray-100 rounded-lg animate-pulse" />)}</div>
  }

  const relationships = data?.items || []
  const accepted = relationships.filter((r: any) => r.status === 'accepted')
  const pending = relationships.filter((r: any) => r.status === 'pending')

  if (relationships.length === 0) {
    return (
      <div className="text-center py-12">
        <Users className="mx-auto h-12 w-12 text-gray-300" />
        <p className="mt-4 text-gray-500">还没有好友企业</p>
        <p className="text-sm text-gray-400 mt-1">切换到"发现企业"添加供应链伙伴</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* 待处理邀请 */}
      {pending.length > 0 && (
        <div>
          <h3 className="text-sm font-medium text-gray-700 mb-3">待处理邀请 ({pending.length})</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {pending.map((rel: any) => {
              const isInbound = rel.responder_id === userTenantId
              const partnerName = isInbound ? rel.requester_name : rel.responder_name
              return (
                <div key={rel.id} className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-gray-900">{partnerName || '未知企业'}</p>
                      <p className="text-xs text-gray-500 mt-1">{isInbound ? '收到邀请' : '已发送邀请'} · {formatDate(rel.requested_at)}</p>
                    </div>
                    {isInbound && (
                      <div className="flex gap-2">
                        <AcceptBtn id={rel.id} />
                        <RejectBtn id={rel.id} />
                      </div>
                    )}
                    {!isInbound && <span className="text-xs text-gray-400">等待对方确认</span>}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* 已是好友 */}
      <div>
        <h3 className="text-sm font-medium text-gray-700 mb-3">我的好友 ({accepted.length})</h3>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {accepted.map((rel: any) => {
            const isInbound = rel.responder_id === userTenantId
            const partnerId = isInbound ? rel.requester_id : rel.responder_id
            const partnerName = isInbound ? rel.requester_name : rel.responder_name
            return (
              <div key={rel.id} className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                <Link href={`/dashboard/relationships/${partnerId}`} className="block">
                  <div className="flex items-center gap-3 mb-2">
                    <div className="h-10 w-10 rounded-full bg-green-100 flex items-center justify-center">
                      <Users className="h-5 w-5 text-green-600" />
                    </div>
                    <div>
                      <p className="font-medium text-gray-900 hover:text-blue-600">{partnerName || '未知企业'}</p>
                      <p className="text-xs text-gray-400">好友自 {formatDate(rel.responded_at || rel.requested_at)}</p>
                    </div>
                  </div>
                  <p className="text-xs text-blue-500 mt-2">点击查看库存 →</p>
                </Link>
                <button
                  onClick={() => { if (confirm('确定拉黑该企业？')) blockMutation.mutate(rel.id) }}
                  className="mt-2 text-xs text-red-500 hover:text-red-700 flex items-center gap-1"
                >
                  <Ban className="h-3 w-3" /> 拉黑
                </button>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

function AcceptBtn({ id }: { id: string }) {
  const mutation = useAcceptInvitation()
  return (
    <button onClick={() => mutation.mutate(id)} disabled={mutation.isPending}
      className="flex items-center gap-1 px-3 py-1 text-xs bg-green-500 text-white rounded hover:bg-green-600 disabled:opacity-50">
      <Check className="h-3 w-3" /> 接受
    </button>
  )
}

function RejectBtn({ id }: { id: string }) {
  const mutation = useRejectInvitation()
  return (
    <button onClick={() => mutation.mutate(id)} disabled={mutation.isPending}
      className="flex items-center gap-1 px-3 py-1 text-xs bg-red-500 text-white rounded hover:bg-red-600 disabled:opacity-50">
      <X className="h-3 w-3" /> 拒绝
    </button>
  )
}

function DiscoverTab({ userTenantId, searchQuery, setSearchQuery }: { userTenantId?: string; searchQuery: string; setSearchQuery: (v: string) => void }) {
  const { data, isLoading } = useTenants({ page: 1, page_size: 50 })
  const createMutation = useCreateInvitation()
  const { data: myRels } = useRelationships({ page: 1, page_size: 100 })

  const tenants = (data?.items || []).filter((t: any) => t.id !== userTenantId)
  const filtered = searchQuery
    ? tenants.filter((t: any) => t.name.includes(searchQuery) || (t.industry || '').includes(searchQuery))
    : tenants

  const getRelStatus = (tenantId: string) => {
    const rel = (myRels?.items || []).find((r: any) =>
      (r.requester_id === tenantId || r.responder_id === tenantId)
    )
    return rel
  }

  if (isLoading) {
    return <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">{[...Array(6)].map((_, i) => <div key={i} className="h-32 bg-gray-100 rounded-lg animate-pulse" />)}</div>
  }

  return (
    <div className="space-y-4">
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          type="text"
          placeholder="搜索企业名称或行业..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {filtered.length === 0 ? (
        <div className="text-center py-12">
          <Search className="mx-auto h-12 w-12 text-gray-300" />
          <p className="mt-4 text-gray-500">没有找到匹配的企业</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((tenant: any) => {
            const rel = getRelStatus(tenant.id)
            return (
              <div key={tenant.id} className="bg-white border border-gray-200 rounded-lg p-4">
                <div className="flex items-center gap-3 mb-3">
                  <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                    <span className="text-sm font-bold text-blue-600">{tenant.name?.[0] || '企'}</span>
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-gray-900 truncate">{tenant.name}</p>
                    <p className="text-xs text-gray-400">{tenant.industry || '五金行业'}</p>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-400">{tenant.address || '地址未填'}</span>
                  {rel?.status === 'accepted' ? (
                    <span className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded">已是好友</span>
                  ) : rel?.status === 'pending' ? (
                    <span className="text-xs px-2 py-1 bg-yellow-100 text-yellow-700 rounded">邀请中</span>
                  ) : (
                    <button
                      onClick={() => createMutation.mutate({ responder_id: tenant.id, note: '希望建立供应链合作关系' })}
                      disabled={createMutation.isPending}
                      className="flex items-center gap-1 px-3 py-1 text-xs bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50"
                    >
                      <UserPlus className="h-3 w-3" /> 添加好友
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
