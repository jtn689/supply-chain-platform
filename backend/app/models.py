"""所有数据库 ORM 模型集中定义"""
import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Column, String, Boolean, Integer, Float, Text, ForeignKey,
    UniqueConstraint, Index, DateTime, DECIMAL, BigInteger,
    func, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.common.mixins import Base, TimestampMixin, TenantMixin, gen_uuid


# ========== 租户/企业 ==========

class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    short_name: Mapped[str] = mapped_column(String(30), nullable=True)
    industry: Mapped[str] = mapped_column(String(50), nullable=True)
    contact_phone: Mapped[str] = mapped_column(String(20), nullable=True)
    contact_email: Mapped[str] = mapped_column(String(100), nullable=True)
    address: Mapped[str] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str] = mapped_column(String(255), nullable=True)
    wecom_webhook_url: Mapped[str] = mapped_column(String(255), nullable=True)
    dingtalk_webhook_url: Mapped[str] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_tenants_name", "name"),
        Index("idx_tenants_status", "status"),
    )


# ========== 角色 ==========

class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ========== 权限 ==========

class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    module: Mapped[str] = mapped_column(String(30), nullable=False)


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id"), primary_key=True)
    permission_id: Mapped[str] = mapped_column(String(36), ForeignKey("permissions.id"), primary_key=True)

    __table_args__ = (
        Index("idx_rp_role_id", "role_id"),
        Index("idx_rp_permission_id", "permission_id"),
    )


# ========== 用户 ==========

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    email: Mapped[str] = mapped_column(String(100), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(50), nullable=True)
    avatar_url: Mapped[str] = mapped_column(String(255), nullable=True)
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    last_login_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_users_tenant_id", "tenant_id"),
        Index("idx_users_role_id", "role_id"),
        Index("idx_users_phone", "phone"),
        UniqueConstraint("tenant_id", "username", name="uq_users_tenant_username"),
    )


# ========== 好友关系 ==========

class Relationship(Base):
    __tablename__ = "relationships"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    requester_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    responder_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    responded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    requester_note: Mapped[str] = mapped_column(Text, nullable=True)
    responder_note: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_rel_requester_status", "requester_id", "status"),
        Index("idx_rel_responder_status", "responder_id", "status"),
        UniqueConstraint("requester_id", "responder_id", name="uq_relationship_pair"),
    )


# ========== 产品 ==========

class Product(Base, TimestampMixin, TenantMixin):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sku: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=True)
    spec: Mapped[str] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(String(20), default="件")
    is_bom_root: Mapped[bool] = mapped_column(Boolean, default=False)
    image_url: Mapped[str] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("idx_products_tenant_id", "tenant_id"),
        Index("idx_products_category", "category"),
        Index("idx_products_sku", "sku"),
        UniqueConstraint("tenant_id", "sku", name="uq_products_tenant_sku"),
    )


# ========== 库存 ==========

class InventoryItem(Base, TimestampMixin, TenantMixin):
    __tablename__ = "inventory_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    safety_stock: Mapped[int] = mapped_column(Integer, default=0)
    warehouse: Mapped[str] = mapped_column(String(50), nullable=True)
    location: Mapped[str] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="normal")

    __table_args__ = (
        Index("idx_inventory_tenant_product", "tenant_id", "product_id"),
        Index("idx_inventory_status", "status"),
    )


# ========== 库存可见性 ==========

class InventoryVisibility(Base):
    __tablename__ = "inventory_visibilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    relationship_id: Mapped[str] = mapped_column(String(36), ForeignKey("relationships.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=True)
    visible: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_inv_vis_rel_product", "relationship_id", "product_id"),
        UniqueConstraint("tenant_id", "relationship_id", "product_id", name="uq_inv_visibility"),
    )


# ========== 订单 ==========

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    order_no: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    buyer_tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    seller_tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=True)
    parent_order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=True)
    is_bom_split: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    confirmed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    status_logs = relationship("OrderStatusLog", back_populates="order", cascade="all, delete-orphan")
    # child_orders 和 parent_order 为自引用关系，在 seed 中手动维护即可

    __table_args__ = (
        Index("idx_orders_buyer_status", "buyer_tenant_id", "status"),
        Index("idx_orders_seller_status", "seller_tenant_id", "status"),
        Index("idx_orders_parent", "parent_order_id"),
        Index("idx_orders_created_at", "created_at"),
    )


# ========== 订单明细 ==========

class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=True)
    subtotal: Mapped[float] = mapped_column(Float, nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=True)

    order = relationship("Order", back_populates="items")

    __table_args__ = (
        Index("idx_order_items_order_id", "order_id"),
    )


# ========== 订单状态流转日志 ==========

class OrderStatusLog(Base):
    __tablename__ = "order_status_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=False)
    from_status: Mapped[str] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    operator_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order = relationship("Order", back_populates="status_logs")

    __table_args__ = (
        Index("idx_osl_order_id", "order_id"),
    )


# ========== 通知配置 ==========

class NotificationConfig(Base):
    __tablename__ = "notification_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), default="inapp", nullable=False)
    receiver_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    receiver_role_label: Mapped[str] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_nc_tenant_event", "tenant_id", "event_type"),
        Index("idx_nc_receiver", "receiver_user_id"),
        UniqueConstraint("tenant_id", "event_type", "channel", "receiver_user_id", name="uq_notification_config"),
    )


# ========== 通知记录 ==========

class NotificationRecord(Base):
    __tablename__ = "notification_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    receiver_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    receiver_tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    reference_type: Mapped[str] = mapped_column(String(30), nullable=True)
    reference_id: Mapped[str] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="sent")
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("idx_nr_tenant_receiver_status", "tenant_id", "receiver_user_id", "status"),
        Index("idx_nr_reference", "reference_type", "reference_id"),
        Index("idx_nr_sent_at", "sent_at"),
    )


# ========== 站内消息 ==========

class InAppMessage(Base):
    __tablename__ = "in_app_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    notification_record_id: Mapped[str] = mapped_column(String(36), ForeignKey("notification_records.id"), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    reference_type: Mapped[str] = mapped_column(String(30), nullable=True)
    reference_id: Mapped[str] = mapped_column(String(36), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_msg_user_unread", "user_id", "is_read"),
        Index("idx_msg_tenant_created", "tenant_id", "created_at"),
    )


# ========== 成交记录 ==========

class DealRecord(Base):
    __tablename__ = "deal_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=False)
    partner_tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # "buy" or "sell"
    product_summary: Mapped[str] = mapped_column(Text, nullable=True)
    total_amount: Mapped[float] = mapped_column(Float, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    pin_order: Mapped[int] = mapped_column(Integer, nullable=True)
    rank_score: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_deal_tenant_rank", "tenant_id", "rank_score"),
        Index("idx_deal_tenant_pinned", "tenant_id", "pin_order"),
        UniqueConstraint("tenant_id", "order_id", "direction", name="uq_deal_record"),
    )


# ========== 价格 ==========

class Price(Base, TimestampMixin):
    __tablename__ = "prices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    price_type: Mapped[str] = mapped_column(String(20), nullable=False)  # "cost" or "display"
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="CNY")
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    effective_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_price_tenant_product_type", "tenant_id", "product_id", "price_type"),
        UniqueConstraint("tenant_id", "product_id", "price_type", "effective_from", name="uq_price"),
    )


# ========== BOM 节点 ==========

class BOMNode(Base, TimestampMixin, TenantMixin):
    __tablename__ = "bom_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    root_product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    items = relationship("BOMItem", back_populates="bom_node", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_bom_tenant_root", "tenant_id", "root_product_id"),
        UniqueConstraint("tenant_id", "root_product_id", "version", name="uq_bom_node_version"),
    )


# ========== BOM 明细（邻接表树结构） ==========

class BOMItem(Base):
    __tablename__ = "bom_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    bom_node_id: Mapped[str] = mapped_column(String(36), ForeignKey("bom_nodes.id"), nullable=False)
    parent_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("bom_items.id"), nullable=True)
    component_product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=True)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_leaf: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    bom_node = relationship("BOMNode", back_populates="items")
    # children/parent 自引用关系，手动维护避免 mapping 复杂性

    __table_args__ = (
        Index("idx_bom_item_node", "bom_node_id"),
        Index("idx_bom_item_parent", "parent_item_id"),
        Index("idx_bom_item_component", "component_product_id"),
    )


# ========== 零件-供应商映射 ==========

class PartSupplierMapping(Base):
    __tablename__ = "part_supplier_mappings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    supplier_tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1)
    quota_ratio: Mapped[float] = mapped_column(Float, default=1.0)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_psm_tenant_product", "tenant_id", "product_id"),
        Index("idx_psm_supplier", "supplier_tenant_id"),
        UniqueConstraint("tenant_id", "product_id", "supplier_tenant_id", name="uq_psm"),
    )
