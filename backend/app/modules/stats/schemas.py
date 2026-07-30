"""统计模块 schemas"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


class StatsQueryParams(BaseModel):
    period: Optional[str] = None  # month / week / day
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    group_by: Optional[str] = None  # partner / category


class DealStatsItem(BaseModel):
    period: Optional[str] = None
    partner_name: Optional[str] = None
    category: Optional[str] = None
    count: int = 0
    total_amount: float = 0.0


class DealTrendItem(BaseModel):
    month: str
    count: int = 0
    amount: float = 0.0


class InventoryStatsResponse(BaseModel):
    total_products: int = 0
    total_quantity: int = 0
    low_stock_count: int = 0
    out_of_stock_count: int = 0
    total_value: float = 0.0


class OrderStatusStats(BaseModel):
    pending: int = 0
    confirmed: int = 0
    shipping: int = 0
    completed: int = 0
    cancelled: int = 0
