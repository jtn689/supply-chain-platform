"""价格管理 schemas"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class PriceCreate(BaseModel):
    product_id: str
    price_type: str  # cost / display
    amount: float
    currency: str = "CNY"
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None


class PriceUpdate(BaseModel):
    amount: Optional[float] = None
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None


class PriceResponse(BaseModel):
    id: str
    tenant_id: str
    product_id: str
    product_name: Optional[str] = None
    price_type: str
    amount: float
    currency: str = "CNY"
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}
