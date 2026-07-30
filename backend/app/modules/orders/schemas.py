"""订单模块 schemas"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.common.utils import PaginationParams


class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int
    note: Optional[str] = None


class OrderItemResponse(BaseModel):
    id: str
    product_id: str
    product_name: Optional[str] = None
    quantity: int
    unit_price: Optional[float] = None
    subtotal: Optional[float] = None
    note: Optional[str] = None

    model_config = {"from_attributes": True}


class OrderCreate(BaseModel):
    seller_tenant_id: str
    items: List[OrderItemCreate]
    note: Optional[str] = None


class OrderResponse(BaseModel):
    id: str
    order_no: str
    buyer_tenant_id: str
    buyer_name: Optional[str] = None
    seller_tenant_id: str
    seller_name: Optional[str] = None
    status: str
    total_amount: Optional[float] = None
    note: Optional[str] = None
    parent_order_id: Optional[str] = None
    is_bom_split: bool = False
    created_by: str
    confirmed_by: Optional[str] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []

    model_config = {"from_attributes": True}


class OrderUpdate(BaseModel):
    status: Optional[str] = None


class OrderListParams(PaginationParams):
    direction: Optional[str] = None  # inbound / outbound
    status: Optional[str] = None


class StatusTransition(BaseModel):
    from_status: Optional[str] = None
    to_status: str
    note: Optional[str] = None
