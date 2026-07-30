"""订单业务逻辑"""
from datetime import datetime, date
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from app.models import (
    Order, OrderItem, OrderStatusLog,
    Relationship, InventoryItem, Product, Tenant, User,
)
from app.modules.orders.schemas import OrderCreate, OrderListParams
from app.modules.orders.status_machine import OrderStatusMachine
from app.common.utils import PaginationParams, PageResult, make_page_result
from app.exceptions import NotFoundError, ForbiddenError, ValidationError, ConflictError


class OrderService:

    @staticmethod
    async def generate_order_no(session: AsyncSession) -> str:
        """生成订单编号 ORD-YYYYMMDD-XXX"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"ORD-{today_str}-"
        stmt = select(Order.order_no).where(
            Order.order_no.like(f"{prefix}%")
        ).order_by(Order.order_no.desc()).limit(1)
        result = await session.execute(stmt)
        last_no = result.scalar_one_or_none()
        if last_no:
            seq = int(last_no.split("-")[-1]) + 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    @staticmethod
    async def _check_friends(session: AsyncSession, tenant_a: str, tenant_b: str) -> bool:
        """检查两个企业是否为好友"""
        stmt = select(Relationship).where(
            or_(
                and_(Relationship.requester_id == tenant_a, Relationship.responder_id == tenant_b),
                and_(Relationship.requester_id == tenant_b, Relationship.responder_id == tenant_a),
            ),
            Relationship.status == "accepted",
        ).limit(1)
        result = await session.execute(stmt)
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def create_order(
        session: AsyncSession,
        buyer_tenant_id: str,
        data: OrderCreate,
        user_id: str,
    ) -> Order:
        if buyer_tenant_id == data.seller_tenant_id:
            raise ValidationError("不能向自己下单")

        is_friend = await OrderService._check_friends(session, buyer_tenant_id, data.seller_tenant_id)
        if not is_friend:
            raise ForbiddenError("双方不是好友关系，无法下单")

        order_no = await OrderService.generate_order_no(session)

        order = Order(
            order_no=order_no,
            buyer_tenant_id=buyer_tenant_id,
            seller_tenant_id=data.seller_tenant_id,
            status="pending",
            note=data.note,
            created_by=user_id,
        )
        session.add(order)
        await session.flush()  # 确保 order.id 生成

        for item_data in data.items:
            item = OrderItem(
                order_id=order.id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                note=item_data.note,
            )
            session.add(item)

        log = OrderStatusLog(
            order_id=order.id,
            from_status=None,
            to_status="pending",
            operator_id=user_id,
            note="创建订单",
        )
        session.add(log)

        await session.flush()

        # 通知卖方和买方
        from app.modules.notifications.dispatcher import dispatcher
        from sqlalchemy import select as _sel
        prod_names = []
        for item_data in data.items:
            p = await session.get(Product, item_data.product_id)
            if p:
                prod_names.append(f"{p.name} x{item_data.quantity}")
        summary = "; ".join(prod_names) if prod_names else "订单明细"
        await dispatcher.dispatch(
            session, "order_created", data.seller_tenant_id,
            f"新订单 {order_no}", f"收到来自买方的订单：{summary}", "order", order.id,
        )
        await dispatcher.dispatch(
            session, "order_created", buyer_tenant_id,
            f"订单已发出 {order_no}", f"已向卖方发出订单：{summary}", "order", order.id,
        )

        return order

    @staticmethod
    async def get_order(session: AsyncSession, order_id: str) -> Optional[Order]:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.status_logs),
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def confirm_order(session: AsyncSession, order_id: str, user_id: str) -> Order:
        order = await OrderService.get_order(session, order_id)
        if not order:
            raise NotFoundError("订单不存在")

        user = await session.get(User, user_id)
        if not user or user.tenant_id != order.seller_tenant_id:
            raise ForbiddenError("只有卖方企业用户可以确认订单")

        OrderStatusMachine.transition(order.status, "confirmed")

        old_status = order.status
        order.status = "confirmed"
        order.confirmed_by = user_id

        log = OrderStatusLog(
            order_id=order.id,
            from_status=old_status,
            to_status="confirmed",
            operator_id=user_id,
            note="确认订单",
        )
        session.add(log)

        await session.flush()

        # 通知买方订单已确认
        from app.modules.notifications.dispatcher import dispatcher
        await dispatcher.dispatch(
            session, "order_confirmed", order.buyer_tenant_id,
            f"订单已确认 {order.order_no}", "卖方已确认您的订单", "order", order.id,
        )

        return order

    @staticmethod
    async def complete_order(session: AsyncSession, order_id: str, user_id: str) -> Order:
        order = await OrderService.get_order(session, order_id)
        if not order:
            raise NotFoundError("订单不存在")

        user = await session.get(User, user_id)
        if not user or user.tenant_id != order.seller_tenant_id:
            raise ForbiddenError("只有卖方企业用户可以完成订单")

        # 允许从 confirmed 或 shipping 状态完成
        if order.status not in ("confirmed", "shipping"):
            raise ValidationError(f"当前订单状态 {order.status} 不允许完成")

        old_status = order.status
        order.status = "completed"
        order.completed_at = datetime.utcnow()

        log = OrderStatusLog(
            order_id=order.id,
            from_status=old_status,
            to_status="completed",
            operator_id=user_id,
            note="完成订单",
        )
        session.add(log)

        # 扣减库存
        await OrderService._deduct_inventory(session, order)

        # 自动创建成交记录
        from app.modules.deals.service import DealService
        await DealService.auto_create_deal_records(session, order)

        await session.flush()

        # 通知买方订单已完成
        from app.modules.notifications.dispatcher import dispatcher
        await dispatcher.dispatch(
            session, "order_completed", order.buyer_tenant_id,
            f"订单已完成 {order.order_no}", "卖方已完成您的订单", "order", order.id,
        )

        return order

    @staticmethod
    async def cancel_order(
        session: AsyncSession, order_id: str, user_id: str, note: Optional[str] = None,
    ) -> Order:
        order = await OrderService.get_order(session, order_id)
        if not order:
            raise NotFoundError("订单不存在")

        user = await session.get(User, user_id)
        if not user or (user.tenant_id != order.buyer_tenant_id and user.tenant_id != order.seller_tenant_id):
            raise ForbiddenError("只有买卖双方可以取消订单")

        if order.status in ("completed", "cancelled"):
            raise ValidationError(f"当前订单状态 {order.status} 不允许取消")

        old_status = order.status
        order.status = "cancelled"

        log = OrderStatusLog(
            order_id=order.id,
            from_status=old_status,
            to_status="cancelled",
            operator_id=user_id,
            note=note or "取消订单",
        )
        session.add(log)

        await session.flush()
        return order

    @staticmethod
    async def _deduct_inventory(session: AsyncSession, order: Order):
        """订单完成时扣减卖方库存"""
        # 显式查询订单明细，避免 lazy loading
        result = await session.execute(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        items = result.scalars().all()
        for item in items:
            stmt = (
                select(InventoryItem)
                .where(
                    InventoryItem.tenant_id == order.seller_tenant_id,
                    InventoryItem.product_id == item.product_id,
                )
            )
            result = await session.execute(stmt)
            inv = result.scalar_one_or_none()
            if inv:
                inv.quantity = max(0, inv.quantity - item.quantity)
                # 更新库存状态
                if inv.quantity <= 0:
                    inv.status = "out_of_stock"
                elif inv.safety_stock > 0 and inv.quantity <= inv.safety_stock:
                    inv.status = "low_stock"
                else:
                    inv.status = "normal"

    @staticmethod
    async def list_orders(
        session: AsyncSession, tenant_id: str, params: OrderListParams,
    ) -> PageResult[dict]:
        conditions = []
        if params.direction == "inbound":
            conditions.append(Order.seller_tenant_id == tenant_id)
        elif params.direction == "outbound":
            conditions.append(Order.buyer_tenant_id == tenant_id)
        else:
            conditions.append(
                or_(Order.buyer_tenant_id == tenant_id, Order.seller_tenant_id == tenant_id)
            )
        if params.status:
            conditions.append(Order.status == params.status)

        count_stmt = select(func.count(Order.id)).where(and_(*conditions))
        count_result = await session.execute(count_stmt)
        total = count_result.scalar()

        stmt = (
            select(Order)
            .where(and_(*conditions))
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        result = await session.execute(stmt)
        orders = result.scalars().all()

        items = []
        for order in orders:
            buyer_name = None
            seller_name = None
            bt = await session.get(Tenant, order.buyer_tenant_id)
            st = await session.get(Tenant, order.seller_tenant_id)
            if bt:
                buyer_name = bt.name
            if st:
                seller_name = st.name

            items.append({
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
                "completed_at": order.completed_at,
                "created_at": order.created_at,
                "updated_at": order.updated_at,
                "items": [
                    {
                        "id": i.id,
                        "product_id": i.product_id,
                        "quantity": i.quantity,
                        "unit_price": i.unit_price,
                        "subtotal": i.subtotal,
                        "note": i.note,
                    }
                    for i in order.items
                ],
            })

        return make_page_result(items, total, params)

    @staticmethod
    async def get_status_logs(session: AsyncSession, order_id: str) -> list[OrderStatusLog]:
        stmt = (
            select(OrderStatusLog)
            .where(OrderStatusLog.order_id == order_id)
            .order_by(OrderStatusLog.created_at.asc())
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())
