"""数据库基础 Mixin 和通用类型"""
import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def gen_uuid():
    return str(uuid.uuid4())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )


class TenantMixin:
    """多租户隔离 Mixin"""
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
