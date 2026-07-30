"""成交记录路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User, Tenant, Order
from app.modules.deals.schemas import DealListParams, PinRequest
from app.modules.deals.service import DealService
from app.exceptions import NotFoundError, ForbiddenError

router = APIRouter(prefix="/api/v1/deals", tags=["成交记录"])


@router.get("")
async def list_deals(
    direction: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    params = DealListParams(page=page, page_size=page_size, direction=direction)
    result = await DealService.list_deals(session, user.tenant_id, params)
    return result.model_dump(mode="json")


@router.get("/{deal_id}")
async def get_deal(
    deal_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    deal = await DealService.get_deal(session, deal_id)
    if not deal:
        raise NotFoundError("成交记录不存在")
    if deal.tenant_id != user.tenant_id:
        raise ForbiddenError("无权查看此成交记录")

    partner_name = None
    order_no = None
    if deal.partner_tenant_id:
        pt = await session.get(Tenant, deal.partner_tenant_id)
        if pt:
            partner_name = pt.name
    if deal.order_id:
        od = await session.get(Order, deal.order_id)
        if od:
            order_no = od.order_no

    return {
        "id": deal.id,
        "order_id": deal.order_id,
        "order_no": order_no,
        "partner_tenant_id": deal.partner_tenant_id,
        "partner_name": partner_name,
        "direction": deal.direction,
        "product_summary": deal.product_summary,
        "total_amount": deal.total_amount,
        "completed_at": deal.completed_at.isoformat() if deal.completed_at else None,
        "is_pinned": deal.is_pinned,
        "pin_order": deal.pin_order,
        "rank_score": deal.rank_score,
        "created_at": deal.created_at.isoformat() if deal.created_at else None,
    }


@router.post("/{deal_id}/pin")
async def pin_deal(
    deal_id: str,
    body: PinRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    deal = await DealService.pin_deal(session, deal_id, user.tenant_id, body.pin_order)
    return {"message": "置顶成功", "pin_order": deal.pin_order}


@router.post("/{deal_id}/unpin")
async def unpin_deal(
    deal_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await DealService.unpin_deal(session, deal_id, user.tenant_id)
    return {"message": "已取消置顶"}
