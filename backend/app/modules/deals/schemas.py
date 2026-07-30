"""成交记录 schemas"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
from app.common.utils import PaginationParams


class PinRequest(BaseModel):
    pin_order: int = Field(..., ge=1, le=10, description="置顶序号 1~10")


class DealRecordResponse(BaseModel):
    id: str
    order_id: str
    order_no: Optional[str] = None
    partner_tenant_id: str
    partner_name: Optional[str] = None
    direction: str
    product_summary: Optional[str] = None
    total_amount: Optional[float] = None
    completed_at: datetime
    is_pinned: bool = False
    pin_order: Optional[int] = None
    rank_score: float = 0.0
    created_at: datetime

    model_config = {"from_attributes": True}


class DealListParams(PaginationParams):
    direction: Optional[str] = None  # buy / sell
