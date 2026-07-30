"""成交记录业务逻辑"""
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.models import DealRecord, Order, OrderItem, Tenant
from app.modules.deals.schemas import DealListParams
from app.common.utils import PaginationParams, PageResult, make_page_result
from app.exceptions import NotFoundError, ValidationError


class DealService:

    @staticmethod
    async def auto_create_deal_records(
        session: AsyncSession, order: Order,
    ) -> tuple[DealRecord, DealRecord]:
        """订单完成时自动创建买卖双方的成交记录"""
        # 汇总产品摘要 — 需要重新加载带 items 的 order
        from sqlalchemy.orm import selectinload
        stmt = select(Order).where(Order.id == order.id).options(selectinload(Order.items))
        result = await session.execute(stmt)
        order_loaded = result.scalar_one()
        
        product_parts = []
        for item in order_loaded.items:
            from app.models import Product
            p = await session.get(Product, item.product_id)
            name = p.name if p else item.product_id[:8]
            product_parts.append(f"{name} x {item.quantity}件")
        product_summary = ", ".join(product_parts)

        rank_score = order.completed_at.timestamp()

        # 买方记录
        buy_record = DealRecord(
            tenant_id=order.buyer_tenant_id,
            order_id=order.id,
            partner_tenant_id=order.seller_tenant_id,
            direction="buy",
            product_summary=product_summary,
            total_amount=order.total_amount,
            completed_at=order.completed_at,
            rank_score=rank_score,
        )
        session.add(buy_record)

        # 卖方记录
        sell_record = DealRecord(
            tenant_id=order.seller_tenant_id,
            order_id=order.id,
            partner_tenant_id=order.buyer_tenant_id,
            direction="sell",
            product_summary=product_summary,
            total_amount=order.total_amount,
            completed_at=order.completed_at,
            rank_score=rank_score,
        )
        session.add(sell_record)

        await session.flush()
        return buy_record, sell_record

    @staticmethod
    async def get_deal(session: AsyncSession, deal_id: str) -> Optional[DealRecord]:
        return await session.get(DealRecord, deal_id)

    @staticmethod
    async def list_deals(
        session: AsyncSession, tenant_id: str, params: DealListParams,
    ) -> PageResult[dict]:
        conditions = [DealRecord.tenant_id == tenant_id]
        if params.direction:
            conditions.append(DealRecord.direction == params.direction)

        count_stmt = select(func.count(DealRecord.id)).where(and_(*conditions))
        count_result = await session.execute(count_stmt)
        total = count_result.scalar()

        # 排序：置顶优先 → pin_order 升序 → rank_score 降序
        stmt = (
            select(DealRecord)
            .where(and_(*conditions))
            .order_by(
                DealRecord.is_pinned.desc(),
                DealRecord.pin_order.asc().nulls_last(),
                DealRecord.rank_score.desc(),
            )
            .offset(params.offset)
            .limit(params.limit)
        )
        result = await session.execute(stmt)
        deals = result.scalars().all()

        items = []
        for deal in deals:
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

            items.append({
                "id": deal.id,
                "order_id": deal.order_id,
                "order_no": order_no,
                "partner_tenant_id": deal.partner_tenant_id,
                "partner_name": partner_name,
                "direction": deal.direction,
                "product_summary": deal.product_summary,
                "total_amount": deal.total_amount,
                "completed_at": deal.completed_at,
                "is_pinned": deal.is_pinned,
                "pin_order": deal.pin_order,
                "rank_score": deal.rank_score,
                "created_at": deal.created_at,
            })

        return make_page_result(items, total, params)

    @staticmethod
    async def pin_deal(
        session: AsyncSession, deal_id: str, tenant_id: str, pin_order: int,
    ) -> DealRecord:
        deal = await session.get(DealRecord, deal_id)
        if not deal or deal.tenant_id != tenant_id:
            raise NotFoundError("成交记录不存在")

        if pin_order < 1 or pin_order > 10:
            raise ValidationError("置顶序号必须在 1~10 之间")

        # 检查已置顶数量
        count_stmt = select(func.count(DealRecord.id)).where(
            DealRecord.tenant_id == tenant_id,
            DealRecord.is_pinned == True,
            DealRecord.id != deal_id,
        )
        count_result = await session.execute(count_stmt)
        pinned_count = count_result.scalar()
        if pinned_count >= 10:
            raise ValidationError("最多只能置顶 10 条成交记录，请先取消部分置顶")

        deal.is_pinned = True
        deal.pin_order = pin_order
        await session.flush()
        return deal

    @staticmethod
    async def unpin_deal(
        session: AsyncSession, deal_id: str, tenant_id: str,
    ) -> DealRecord:
        deal = await session.get(DealRecord, deal_id)
        if not deal or deal.tenant_id != tenant_id:
            raise NotFoundError("成交记录不存在")

        deal.is_pinned = False
        deal.pin_order = None
        await session.flush()
        return deal
