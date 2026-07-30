export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
export const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/api/v1/notifications/ws'

export const ORDER_STATUS_MAP: Record<string, { label: string; color: string }> = {
  pending: { label: '待确认', color: 'bg-yellow-100 text-yellow-800' },
  confirmed: { label: '已确认', color: 'bg-blue-100 text-blue-800' },
  shipping: { label: '配送中', color: 'bg-purple-100 text-purple-800' },
  completed: { label: '已完成', color: 'bg-green-100 text-green-800' },
  cancelled: { label: '已取消', color: 'bg-gray-100 text-gray-800' },
}

export const EVENT_TYPES = [
  { value: 'order_created', label: '新订单' },
  { value: 'order_confirmed', label: '订单确认' },
  { value: 'order_completed', label: '订单完成' },
  { value: 'bom_split_created', label: 'BOM 拆单' },
  { value: 'low_stock_alert', label: '库存预警' },
  { value: 'relationship_invite', label: '好友邀请' },
]

export const CHANNEL_TYPES = [
  { value: 'inapp', label: '站内消息' },
  { value: 'wechat_work_bot', label: '企业微信' },
  { value: 'dingtalk_bot', label: '钉钉' },
]
