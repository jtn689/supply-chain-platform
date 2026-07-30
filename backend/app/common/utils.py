"""公共工具：分页、ORM mixin、枚举类型"""
from typing import TypeVar, Generic
from datetime import datetime
import uuid
from pydantic import BaseModel
from sqlalchemy import Column, DateTime, func, String, Boolean, Integer, Float, Text, ForeignKey, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import functions
from decimal import Decimal

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return min(self.page_size, 100)


class PageResult(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


def _serialize_orm(obj):
    """将 ORM 对象转为 dict，dict/原始值原样返回"""
    if isinstance(obj, dict):
        return obj
    # SQLAlchemy ORM 对象检测
    if hasattr(obj, "__table__") and hasattr(obj, "__dict__"):
        d = {}
        for col in obj.__table__.columns:
            val = getattr(obj, col.name, None)
            # 处理 datetime 等不可直接 JSON 序列化的类型
            if hasattr(val, "isoformat"):
                d[col.name] = val.isoformat()
            else:
                d[col.name] = val
        return d
    # 其他对象尝试 __dict__
    if hasattr(obj, "__dict__") and not isinstance(obj, (str, int, float, bool, type(None))):
        return {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
    return obj


def make_page_result(items: list[T], total: int, params: PaginationParams) -> PageResult[T]:
    serialized_items = [_serialize_orm(item) for item in items]
    return PageResult(
        items=serialized_items,
        total=total,
        page=params.page,
        page_size=params.page_size,
        pages=(total + params.page_size - 1) // params.page_size if params.page_size > 0 else 0,
    )
