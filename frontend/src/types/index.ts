export * from './auth'

export interface Tenant {
  id: string
  name: string
  short_name?: string
  industry?: string
  contact_phone?: string
  contact_email?: string
  address?: string
  status: string
  created_at: string
}

export interface Relationship {
  id: string
  requester_id: string
  requester_name?: string
  responder_id: string
  responder_name?: string
  status: string
  requested_at: string
  responded_at?: string
  requester_note?: string
}

export interface Product {
  id: string
  tenant_id: string
  name: string
  sku: string
  category?: string
  spec?: string
  unit: string
  is_bom_root: boolean
  description?: string
}

export interface InventoryItem {
  id: string
  tenant_id: string
  product_id: string
  product_name?: string
  quantity: number
  safety_stock: number
  warehouse?: string
  location?: string
  status: string
  unit?: string
}

export interface OrderItem {
  id: string
  product_id: string
  product_name?: string
  quantity: number
  unit_price?: number
  subtotal?: number
  note?: string
}

export interface Order {
  id: string
  order_no: string
  buyer_tenant_id: string
  buyer_name?: string
  seller_tenant_id: string
  seller_name?: string
  status: string
  total_amount?: number
  note?: string
  parent_order_id?: string
  is_bom_split: boolean
  created_by: string
  confirmed_by?: string
  completed_at?: string
  created_at: string
  updated_at: string
  items: OrderItem[]
}

export interface DealRecord {
  id: string
  order_id: string
  order_no?: string
  partner_tenant_id: string
  partner_name?: string
  direction: string
  product_summary?: string
  total_amount?: number
  completed_at: string
  is_pinned: boolean
  pin_order?: number
  rank_score: number
  created_at: string
}

export interface PageResult<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}
