"""BOM 拆单引擎"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models import (
    BOMNode, BOMItem, PartSupplierMapping,
    Order, OrderItem, OrderStatusLog,
    Product, Relationship, Tenant,
)
from app.modules.bom.schemas import (
    BOMSplitResult, ShortageWarning, SplitOrderInfo,
)
from app.modules.orders.service import OrderService


class BOMEngine:
    """BOM 拆单核心算法"""

    @staticmethod
    async def _get_all_bom_items(
        session: AsyncSession, bom_node_id: str,
    ) -> list[BOMItem]:
        """获取 BOM 的所有子项（扁平列表）"""
        stmt = (
            select(BOMItem)
            .where(BOMItem.bom_node_id == bom_node_id)
            .order_by(BOMItem.level, BOMItem.sort_order)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def expand_bom(
        session: AsyncSession,
        bom_node_id: str,
        order_quantity: int,
    ) -> dict[str, float]:
        """
        展开 BOM 树，计算所有叶子零件的需求量
        返回: {product_id: total_demand_quantity}
        """
        items = await BOMEngine._get_all_bom_items(session, bom_node_id)
        if not items:
            return {}

        # 构建 ID→item 映射
        item_map = {item.id: item for item in items}

        # 计算每个 item 的"乘数"：从根到该 item 路径上所有 quantity 的乘积
        multiplier_cache: dict[str, float] = {}

        def get_multiplier(item_id: str) -> float:
            if item_id in multiplier_cache:
                return multiplier_cache[item_id]
            item = item_map.get(item_id)
            if not item:
                return 1.0
            if item.parent_item_id and item.parent_item_id in item_map:
                parent_mult = get_multiplier(item.parent_item_id)
                mult = parent_mult * item.quantity
            else:
                # 根的直接子件
                mult = item.quantity
            multiplier_cache[item_id] = mult
            return mult

        # 累计叶子节点需求量
        leaf_demand: dict[str, float] = {}
        for item in items:
            if item.is_leaf:
                mult = get_multiplier(item.id)
                total = mult * order_quantity
                if item.component_product_id in leaf_demand:
                    leaf_demand[item.component_product_id] += total
                else:
                    leaf_demand[item.component_product_id] = total

        return leaf_demand

    @staticmethod
    async def resolve_suppliers(
        session: AsyncSession,
        tenant_id: str,
        leaf_parts: dict[str, float],
    ) -> tuple[dict[str, list[tuple[str, float]]], list[ShortageWarning]]:
        """
        为每个零件查找供应商
        输入: {product_id: demand_qty}
        返回: ({supplier_tenant_id: [(product_id, qty), ...]}, [ShortageWarning])
        """
        supplier_groups: dict[str, list[tuple[str, float]]] = {}
        warnings: list[ShortageWarning] = []

        for product_id, demand_qty in leaf_parts.items():
            stmt = (
                select(PartSupplierMapping)
                .where(
                    PartSupplierMapping.tenant_id == tenant_id,
                    PartSupplierMapping.product_id == product_id,
                    PartSupplierMapping.is_active == True,
                )
                .order_by(PartSupplierMapping.priority)
            )
            result = await session.execute(stmt)
            mappings = result.scalars().all()

            if not mappings:
                product = await session.get(Product, product_id)
                warnings.append(ShortageWarning(
                    product_id=product_id,
                    product_name=product.name if product else None,
                    demand_quantity=demand_qty,
                    reason="未配置供应商",
                ))
                continue

            # 按 quota_ratio 分配
            remaining = demand_qty
            total_quota = sum(m.quota_ratio for m in mappings)
            if total_quota == 0:
                total_quota = 1.0

            for mapping in mappings:
                if remaining <= 0:
                    break
                alloc = demand_qty * (mapping.quota_ratio / total_quota)
                alloc = min(alloc, remaining)

                if mapping.supplier_tenant_id not in supplier_groups:
                    supplier_groups[mapping.supplier_tenant_id] = []
                supplier_groups[mapping.supplier_tenant_id].append((product_id, alloc))
                remaining -= alloc

        return supplier_groups, warnings

    @staticmethod
    async def split_order(
        session: AsyncSession, parent_order: Order,
    ) -> BOMSplitResult:
        """
        完整拆单流程：
        1. 找到成品对应的 BOM
        2. 展开 BOM → 零件需求量
        3. 按供应商分组
        4. 生成子订单
        """
        shortage_warnings: list[ShortageWarning] = []
        split_orders: list[SplitOrderInfo] = []

        # 1. 对每个订单项，如果是 BOM 根产品则拆解
        for item in parent_order.items:
            product = await session.get(Product, item.product_id)
            if not product or not product.is_bom_root:
                continue

            # 查找激活的 BOM
            stmt = select(BOMNode).where(
                BOMNode.tenant_id == parent_order.seller_tenant_id,
                BOMNode.root_product_id == product.id,
                BOMNode.is_active == True,
            ).limit(1)
            result = await session.execute(stmt)
            bom_node = result.scalar_one_or_none()

            if not bom_node:
                shortage_warnings.append(ShortageWarning(
                    product_id=product.id,
                    product_name=product.name,
                    demand_quantity=item.quantity,
                    reason="成品未配置 BOM",
                ))
                continue

            # 2. 展开 BOM
            leaf_demand = await BOMEngine.expand_bom(
                session, bom_node.id, item.quantity,
            )

            # 3. 解析供应商
            supplier_groups, warnings = await BOMEngine.resolve_suppliers(
                session, parent_order.seller_tenant_id, leaf_demand,
            )
            shortage_warnings.extend(warnings)

            # 4. 生成子订单
            order_service = OrderService()
            for supplier_id, parts in supplier_groups.items():
                # 校验好友关系
                is_friend = await order_service._check_friends(
                    session, parent_order.seller_tenant_id, supplier_id,
                )
                if not is_friend:
                    for pid, qty in parts:
                        sp = await session.get(Product, pid)
                        shortage_warnings.append(ShortageWarning(
                            product_id=pid,
                            product_name=sp.name if sp else None,
                            demand_quantity=qty,
                            reason=f"供应商 {supplier_id} 不是好友关系",
                        ))
                    continue

                # 创建子订单
                from app.modules.orders.schemas import OrderCreate, OrderItemCreate
                from datetime import datetime

                order_no = await order_service.generate_order_no(session)
                sub_order = Order(
                    order_no=order_no,
                    buyer_tenant_id=parent_order.seller_tenant_id,
                    seller_tenant_id=supplier_id,
                    status="pending",
                    parent_order_id=parent_order.id,
                    is_bom_split=True,
                    created_by=parent_order.created_by,
                    note=f"BOM 自动拆单 - 来自订单 {parent_order.order_no}",
                )
                session.add(sub_order)
                await session.flush()

                for pid, qty in parts:
                    sub_item = OrderItem(
                        order_id=sub_order.id,
                        product_id=pid,
                        quantity=int(qty) if qty == int(qty) else round(qty, 2),
                    )
                    session.add(sub_item)

                # 状态日志
                log = OrderStatusLog(
                    order_id=sub_order.id,
                    from_status=None,
                    to_status="pending",
                    operator_id=parent_order.created_by,
                    note=f"BOM 自动拆单 - 父订单 {parent_order.order_no}",
                )
                session.add(log)

                supplier = await session.get(Tenant, supplier_id)
                split_orders.append(SplitOrderInfo(
                    order_id=sub_order.id,
                    order_no=sub_order.order_no,
                    supplier_tenant_id=supplier_id,
                    supplier_name=supplier.name if supplier else None,
                    items_count=len(parts),
                ))

        await session.flush()
        return BOMSplitResult(
            split_orders=split_orders,
            shortage_warnings=shortage_warnings,
        )
