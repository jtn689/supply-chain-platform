"""库存模块 Pydantic schemas"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    name: str
    sku: str
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: str = "件"
    is_bom_root: bool = False
    description: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: Optional[str] = None
    is_bom_root: Optional[bool] = None
    description: Optional[str] = None


class ProductResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    sku: str
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: str
    is_bom_root: bool
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InventoryCreate(BaseModel):
    product_id: str
    quantity: int
    safety_stock: int = 0
    warehouse: Optional[str] = None
    location: Optional[str] = None


class InventoryUpdate(BaseModel):
    quantity: Optional[int] = None
    safety_stock: Optional[int] = None
    warehouse: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None


class InventoryResponse(BaseModel):
    id: str
    tenant_id: str
    product_id: str
    product_name: Optional[str] = None
    quantity: int
    safety_stock: int
    warehouse: Optional[str] = None
    location: Optional[str] = None
    status: str
    unit: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InventoryVisibilityCreate(BaseModel):
    relationship_id: str
    product_id: Optional[str] = None  # null = 全部产品
    visible: bool = True


class InventoryVisibilityResponse(BaseModel):
    id: str
    tenant_id: str
    relationship_id: str
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    visible: bool

    model_config = {"from_attributes": True}


class FriendInventoryResponse(BaseModel):
    product_id: str
    product_name: str
    sku: str
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: str
    quantity: int
    warehouse: Optional[str] = None
