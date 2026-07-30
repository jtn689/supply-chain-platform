"""统计路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.modules.stats.service import StatsService

router = APIRouter(prefix="/api/v1/stats", tags=["统计"])


@router.get("/deals")
async def get_deal_stats(
    group_by: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    from app.modules.stats.schemas import StatsQueryParams
    params = StatsQueryParams(group_by=group_by, from_date=from_date, to_date=to_date)
    return await StatsService.get_deal_stats(session, user.tenant_id, params)


@router.get("/deals/trend")
async def get_deal_trend(
    months: int = Query(12, ge=1, le=36),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await StatsService.get_deal_trend(session, user.tenant_id, months)


@router.get("/inventory")
async def get_inventory_stats(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await StatsService.get_inventory_stats(session, user.tenant_id)


@router.get("/orders")
async def get_order_stats(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await StatsService.get_order_stats(session, user.tenant_id)


@router.get("/dashboard")
async def get_dashboard(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """仪表盘汇总：成交摘要 + 库存摘要 + 订单摘要 + 近期成交"""
    from app.modules.stats.schemas import StatsQueryParams
    from app.modules.deals.service import DealService
    from app.modules.deals.schemas import DealListParams
    from app.models import DealRecord, Tenant, Order
    from sqlalchemy import select, func, and_
    from datetime import datetime, timedelta

    tenant_id = user.tenant_id

    # 成交摘要（近30天）
    cutoff = datetime.utcnow() - timedelta(days=30)
    deal_stmt = select(
        func.count(DealRecord.id).label("count"),
        func.coalesce(func.sum(DealRecord.total_amount), 0).label("amount"),
    ).where(DealRecord.tenant_id == tenant_id, DealRecord.completed_at >= cutoff)
    deal_res = await session.execute(deal_stmt)
    deal_row = deal_res.one()
    deal_summary = {"recent_30d_count": deal_row.count, "recent_30d_amount": float(deal_row.amount)}

    # 库存摘要
    inventory_summary = await StatsService.get_inventory_stats(session, tenant_id)

    # 订单摘要
    order_summary = await StatsService.get_order_stats(session, tenant_id)

    # 近期成交（5条）
    recent_stmt = (
        select(DealRecord, Tenant.name.label("partner_name"), Order.order_no.label("order_no"))
        .join(Tenant, DealRecord.partner_tenant_id == Tenant.id)
        .join(Order, DealRecord.order_id == Order.id)
        .where(DealRecord.tenant_id == tenant_id)
        .order_by(DealRecord.rank_score.desc())
        .limit(5)
    )
    recent_res = await session.execute(recent_stmt)
    recent_deals = [
        {
            "id": row.DealRecord.id,
            "order_no": row.order_no,
            "partner_name": row.partner_name,
            "direction": row.DealRecord.direction,
            "product_summary": row.DealRecord.product_summary,
            "completed_at": row.DealRecord.completed_at.isoformat() if row.DealRecord.completed_at else None,
            "is_pinned": row.DealRecord.is_pinned,
        }
        for row in recent_res.all()
    ]

    return {
        "deal_summary": deal_summary,
        "inventory_summary": inventory_summary,
        "order_summary": order_summary,
        "recent_deals": recent_deals,
    }
