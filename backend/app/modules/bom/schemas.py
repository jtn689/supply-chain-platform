"""BOM 模块 schemas"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


class BOMNodeCreate(BaseModel):
    root_product_id: str
    version: str = "1.0"
    description: Optional[str] = None


class BOMNodeResponse(BaseModel):
    id: str
    tenant_id: str
    root_product_id: str
    root_product_name: Optional[str] = None
    version: str
    description: Optional[str] = None
    is_active: bool = True
    created_at: datetime

    model_config = {"from_attributes": True}


class BOMItemCreate(BaseModel):
    parent_item_id: Optional[str] = None
    component_product_id: str
    quantity: float
    unit: Optional[str] = None
    level: int = 1
    is_leaf: bool = False
    sort_order: int = 0


class BOMItemUpdate(BaseModel):
    quantity: Optional[float] = None
    unit: Optional[str] = None
    is_leaf: Optional[bool] = None
    sort_order: Optional[int] = None


class BOMItemResponse(BaseModel):
    id: str
    bom_node_id: str
    parent_item_id: Optional[str] = None
    component_product_id: str
    component_name: Optional[str] = None
    quantity: float
    unit: Optional[str] = None
    level: int
    is_leaf: bool = False
    sort_order: int = 0
    children: List["BOMItemResponse"] = []

    model_config = {"from_attributes": True}


class PartSupplierMappingCreate(BaseModel):
    product_id: str
    supplier_tenant_id: str
    priority: int = 1
    quota_ratio: float = 1.0
    lead_time_days: Optional[int] = None


class PartSupplierMappingResponse(BaseModel):
    id: str
    tenant_id: str
    product_id: str
    product_name: Optional[str] = None
    supplier_tenant_id: str
    supplier_name: Optional[str] = None
    priority: int
    quota_ratio: float
    lead_time_days: Optional[int] = None
    is_active: bool = True

    model_config = {"from_attributes": True}


class ShortageWarning(BaseModel):
    product_id: str
    product_name: Optional[str] = None
    demand_quantity: float
    reason: str


class SplitOrderInfo(BaseModel):
    order_id: str
    order_no: str
    supplier_tenant_id: str
    supplier_name: Optional[str] = None
    items_count: int


class BOMSplitResult(BaseModel):
    split_orders: List[SplitOrderInfo] = []
    shortage_warnings: List[ShortageWarning] = []
