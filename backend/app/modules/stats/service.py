"""统计业务逻辑"""
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, extract

from app.models import (
    DealRecord, Order, InventoryItem, Product, Price,
    Tenant, OrderItem,
)
from app.modules.stats.schemas import StatsQueryParams


class StatsService:

    @staticmethod
    async def get_deal_stats(
        session: AsyncSession, tenant_id: str, params: StatsQueryParams,
    ) -> list[dict]:
        """成交统计"""
        conditions = [DealRecord.tenant_id == tenant_id]

        if params.from_date:
            conditions.append(DealRecord.completed_at >= params.from_date)
        if params.to_date:
            conditions.append(DealRecord.completed_at <= params.to_date)

        results = []

        if params.group_by == "partner":
            # 按客户排行
            stmt = (
                select(
                    DealRecord.partner_tenant_id,
                    func.count(DealRecord.id).label("count"),
                    func.coalesce(func.sum(DealRecord.total_amount), 0).label("total_amount"),
                )
                .where(and_(*conditions))
                .group_by(DealRecord.partner_tenant_id)
                .order_by(func.count(DealRecord.id).desc())
            )
            result = await session.execute(stmt)
            rows = result.all()
            for row in rows:
                partner = await session.get(Tenant, row.partner_tenant_id)
                results.append({
                    "partner_name": partner.name if partner else row.partner_tenant_id[:8],
                    "count": row.count,
                    "total_amount": float(row.total_amount),
                })

        elif params.group_by == "category":
            # 按品类统计 — 需要通过 deal → order → order_items → product 关联
            stmt = (
                select(
                    Product.category,
                    func.count(func.distinct(DealRecord.id)).label("count"),
                    func.coalesce(func.sum(DealRecord.total_amount), 0).label("total_amount"),
                )
                .select_from(DealRecord)
                .join(Order, DealRecord.order_id == Order.id)
                .join(OrderItem, OrderItem.order_id == Order.id)
                .join(Product, OrderItem.product_id == Product.id)
                .where(and_(*conditions))
                .group_by(Product.category)
                .order_by(func.count(func.distinct(DealRecord.id)).desc())
            )
            result = await session.execute(stmt)
            rows = result.all()
            for row in rows:
                results.append({
                    "category": row.category or "未分类",
                    "count": row.count,
                    "total_amount": float(row.total_amount),
                })

        else:
            # 按月统计
            stmt = (
                select(
                    func.strftime("%Y-%m", DealRecord.completed_at).label("month"),
                    func.count(DealRecord.id).label("count"),
                    func.coalesce(func.sum(DealRecord.total_amount), 0).label("total_amount"),
                )
                .where(and_(*conditions))
                .group_by("month")
                .order_by("month")
            )
            result = await session.execute(stmt)
            rows = result.all()
            for row in rows:
                results.append({
                    "period": row.month,
                    "count": row.count,
                    "total_amount": float(row.total_amount),
                })

        return results

    @staticmethod
    async def get_deal_trend(
        session: AsyncSession, tenant_id: str, months: int = 12,
    ) -> list[dict]:
        """成交趋势（最近 N 个月）"""
        cutoff = datetime.utcnow() - timedelta(days=months * 30)

        stmt = (
            select(
                func.strftime("%Y-%m", DealRecord.completed_at).label("month"),
                func.count(DealRecord.id).label("count"),
                func.coalesce(func.sum(DealRecord.total_amount), 0).label("amount"),
            )
            .where(
                DealRecord.tenant_id == tenant_id,
                DealRecord.completed_at >= cutoff,
            )
            .group_by("month")
            .order_by("month")
        )
        result = await session.execute(stmt)
        rows = result.all()

        return [
            {"month": row.month, "count": row.count, "amount": float(row.amount)}
            for row in rows
        ]

    @staticmethod
    async def get_inventory_stats(
        session: AsyncSession, tenant_id: str,
    ) -> dict:
        """库存分析"""
        # 产品总数
        product_count_stmt = select(func.count(Product.id)).where(
            Product.tenant_id == tenant_id,
        )
        result = await session.execute(product_count_stmt)
        total_products = result.scalar() or 0

        # 库存汇总
        inv_stmt = select(InventoryItem).where(InventoryItem.tenant_id == tenant_id)
        result = await session.execute(inv_stmt)
        items = result.scalars().all()

        total_quantity = sum(i.quantity for i in items)
        low_stock_count = sum(
            1 for i in items if i.quantity > 0 and i.safety_stock > 0 and i.quantity <= i.safety_stock
        )
        out_of_stock_count = sum(1 for i in items if i.quantity <= 0)

        # 库存价值
        total_value = 0.0
        price_stmt = select(Price).where(
            Price.tenant_id == tenant_id,
            Price.price_type == "cost",
        )
        price_result = await session.execute(price_stmt)
        prices = {p.product_id: p.amount for p in price_result.scalars().all()}

        for item in items:
            if item.product_id in prices:
                total_value += item.quantity * prices[item.product_id]

        return {
            "total_products": total_products,
            "total_quantity": total_quantity,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "total_value": round(total_value, 2),
        }

    @staticmethod
    async def get_order_stats(
        session: AsyncSession, tenant_id: str,
    ) -> dict:
        """订单状态分布（作为买方或卖方的订单）"""
        from sqlalchemy import or_

        statuses = ["pending", "confirmed", "shipping", "completed", "cancelled"]
        result = {}

        for status in statuses:
            stmt = select(func.count(Order.id)).where(
                or_(
                    Order.buyer_tenant_id == tenant_id,
                    Order.seller_tenant_id == tenant_id,
                ),
                Order.status == status,
            )
            res = await session.execute(stmt)
            result[status] = res.scalar() or 0

        return result
