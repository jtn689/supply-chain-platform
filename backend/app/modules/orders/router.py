"""订单路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User, Tenant, OrderItem, Product
from sqlalchemy import select
from app.modules.orders.schemas import (
    OrderCreate, OrderResponse, OrderListParams, OrderItemResponse,
)
from app.modules.orders.service import OrderService
from app.common.utils import PageResult

router = APIRouter(prefix="/api/v1/orders", tags=["订单"])


class CancelBody(BaseModel):
    note: Optional[str] = None


async def _enrich_order_response(session: AsyncSession, order) -> dict:
    """将 Order 转为包含关联名称的 dict（避免 lazy loading）"""
    # 刷新对象，确保 onupdate 字段（如 updated_at）已加载
    await session.refresh(order)
    buyer_name = None
    seller_name = None
    if order.buyer_tenant_id:
        bt = await session.get(Tenant, order.buyer_tenant_id)
        if bt:
            buyer_name = bt.name
    if order.seller_tenant_id:
        st = await session.get(Tenant, order.seller_tenant_id)
        if st:
            seller_name = st.name

    # 显式查询 order_items，避免 lazy loading
    result = await session.execute(
        select(OrderItem).where(OrderItem.order_id == order.id)
    )
    db_items = result.scalars().all()

    items = []
    for i in db_items:
        product_name = None
        if i.product_id:
            p = await session.get(Product, i.product_id)
            if p:
                product_name = p.name
        items.append({
            "id": i.id,
            "product_id": i.product_id,
            "product_name": product_name,
            "quantity": i.quantity,
            "unit_price": i.unit_price,
            "subtotal": i.subtotal,
            "note": i.note,
        })

    return {
        "id": order.id,
        "order_no": order.order_no,
        "buyer_tenant_id": order.buyer_tenant_id,
        "buyer_name": buyer_name,
        "seller_tenant_id": order.seller_tenant_id,
        "seller_name": seller_name,
        "status": order.status,
        "total_amount": order.total_amount,
        "note": order.note,
        "parent_order_id": order.parent_order_id,
        "is_bom_split": order.is_bom_split,
        "created_by": order.created_by,
        "confirmed_by": order.confirmed_by,
        "completed_at": order.completed_at.isoformat() if order.completed_at else None,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        "items": items,
    }


@router.post("", response_model=dict)
async def create_order(
    data: OrderCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await OrderService.create_order(
        session, user.tenant_id, data, user.id,
    )
    return await _enrich_order_response(session, order)


@router.get("", response_model=dict)
async def list_orders(
    direction: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    params = OrderListParams(page=page, page_size=page_size, direction=direction, status=status)
    result = await OrderService.list_orders(session, user.tenant_id, params)
    return result.model_dump()


@router.get("/{order_id}", response_model=dict)
async def get_order(
    order_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await OrderService.get_order(session, order_id)
    if not order:
        from app.exceptions import NotFoundError
        raise NotFoundError("订单不存在")
    # 检查权限：只能看自己企业的订单
    if user.tenant_id not in (order.buyer_tenant_id, order.seller_tenant_id):
        from app.exceptions import ForbiddenError
        raise ForbiddenError("无权查看此订单")
    return await _enrich_order_response(session, order)


@router.post("/{order_id}/confirm", response_model=dict)
async def confirm_order(
    order_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await OrderService.confirm_order(session, order_id, user.id)
    return await _enrich_order_response(session, order)


@router.post("/{order_id}/complete", response_model=dict)
async def complete_order(
    order_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await OrderService.complete_order(session, order_id, user.id)
    return await _enrich_order_response(session, order)


@router.post("/{order_id}/cancel", response_model=dict)
async def cancel_order(
    order_id: str,
    body: CancelBody,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await OrderService.cancel_order(session, order_id, user.id, body.note)
    return await _enrich_order_response(session, order)


@router.get("/{order_id}/status-logs")
async def get_order_status_logs(
    order_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    logs = await OrderService.get_status_logs(session, order_id)
    return [
        {
            "id": log.id,
            "order_id": log.order_id,
            "from_status": log.from_status,
            "to_status": log.to_status,
            "operator_id": log.operator_id,
            "note": log.note,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
