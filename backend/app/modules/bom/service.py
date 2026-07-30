"""BOM 业务逻辑"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models import BOMNode, BOMItem, PartSupplierMapping, Product, Tenant
from app.modules.bom.schemas import (
    BOMNodeCreate, BOMItemCreate, BOMItemUpdate,
    PartSupplierMappingCreate,
)
from app.common.utils import PaginationParams, PageResult, make_page_result
from app.exceptions import NotFoundError, ConflictError, ValidationError


class BOMService:

    # ─── BOM 节点 CRUD ───

    @staticmethod
    async def create_bom_node(
        session: AsyncSession, tenant_id: str, data: BOMNodeCreate,
    ) -> BOMNode:
        node = BOMNode(
            tenant_id=tenant_id,
            root_product_id=data.root_product_id,
            version=data.version,
            description=data.description,
        )
        session.add(node)
        await session.flush()
        return node

    @staticmethod
    async def get_bom_node(
        session: AsyncSession, node_id: str,
    ) -> Optional[BOMNode]:
        return await session.get(BOMNode, node_id)

    @staticmethod
    async def list_bom_nodes(
        session: AsyncSession, tenant_id: str, params: PaginationParams,
    ) -> PageResult[dict]:
        count_stmt = select(func.count(BOMNode.id)).where(
            BOMNode.tenant_id == tenant_id,
        )
        count_result = await session.execute(count_stmt)
        total = count_result.scalar()

        stmt = (
            select(BOMNode)
            .where(BOMNode.tenant_id == tenant_id)
            .order_by(BOMNode.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        result = await session.execute(stmt)
        nodes = result.scalars().all()

        items = []
        for node in nodes:
            root_name = None
            if node.root_product_id:
                p = await session.get(Product, node.root_product_id)
                if p:
                    root_name = p.name
            items.append({
                "id": node.id,
                "tenant_id": node.tenant_id,
                "root_product_id": node.root_product_id,
                "root_product_name": root_name,
                "version": node.version,
                "description": node.description,
                "is_active": node.is_active,
                "created_at": node.created_at,
            })

        return make_page_result(items, total, params)

    # ─── BOM 子项 CRUD ───

    @staticmethod
    async def add_bom_item(
        session: AsyncSession, node_id: str, data: BOMItemCreate,
    ) -> BOMItem:
        node = await session.get(BOMNode, node_id)
        if not node:
            raise NotFoundError("BOM 节点不存在")

        level = data.level
        if data.parent_item_id:
            parent = await session.get(BOMItem, data.parent_item_id)
            if not parent:
                raise NotFoundError("父级 BOM 子项不存在")
            level = parent.level + 1

        item = BOMItem(
            bom_node_id=node_id,
            parent_item_id=data.parent_item_id,
            component_product_id=data.component_product_id,
            quantity=data.quantity,
            unit=data.unit,
            level=level,
            is_leaf=data.is_leaf,
            sort_order=data.sort_order,
        )
        session.add(item)
        await session.flush()
        return item

    @staticmethod
    async def update_bom_item(
        session: AsyncSession, item_id: str, data: BOMItemUpdate,
    ) -> BOMItem:
        item = await session.get(BOMItem, item_id)
        if not item:
            raise NotFoundError("BOM 子项不存在")

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(item, key, value)

        await session.flush()
        return item

    @staticmethod
    async def delete_bom_item(session: AsyncSession, item_id: str):
        item = await session.get(BOMItem, item_id)
        if not item:
            raise NotFoundError("BOM 子项不存在")
        # 删除所有子项
        children_stmt = select(BOMItem).where(BOMItem.parent_item_id == item_id)
        children_result = await session.execute(children_stmt)
        for child in children_result.scalars().all():
            await session.delete(child)
        await session.delete(item)
        await session.flush()

    # ─── BOM 树查询 ───

    @staticmethod
    async def get_bom_tree(session: AsyncSession, node_id: str) -> Optional[dict]:
        node = await session.get(BOMNode, node_id)
        if not node:
            return None

        # 查询所有子项
        stmt = (
            select(BOMItem)
            .where(BOMItem.bom_node_id == node_id)
            .order_by(BOMItem.level, BOMItem.sort_order)
        )
        result = await session.execute(stmt)
        all_items = list(result.scalars().all())

        # 构建 ID → item 映射
        item_map = {}
        for item in all_items:
            product = await session.get(Product, item.component_product_id)
            item_map[item.id] = {
                "id": item.id,
                "bom_node_id": item.bom_node_id,
                "parent_item_id": item.parent_item_id,
                "component_product_id": item.component_product_id,
                "component_name": product.name if product else None,
                "quantity": item.quantity,
                "unit": item.unit,
                "level": item.level,
                "is_leaf": item.is_leaf,
                "sort_order": item.sort_order,
                "children": [],
            }

        # 构建树
        roots = []
        for item in all_items:
            entry = item_map[item.id]
            if item.parent_item_id and item.parent_item_id in item_map:
                item_map[item.parent_item_id]["children"].append(entry)
            else:
                roots.append(entry)

        root_product = await session.get(Product, node.root_product_id)
        return {
            "node": {
                "id": node.id,
                "tenant_id": node.tenant_id,
                "root_product_id": node.root_product_id,
                "root_product_name": root_product.name if root_product else None,
                "version": node.version,
                "description": node.description,
                "is_active": node.is_active,
            },
            "items": roots,
        }

    # ─── 零件-供应商映射 ───

    @staticmethod
    async def create_supplier_mapping(
        session: AsyncSession, tenant_id: str, data: PartSupplierMappingCreate,
    ) -> PartSupplierMapping:
        mapping = PartSupplierMapping(
            tenant_id=tenant_id,
            product_id=data.product_id,
            supplier_tenant_id=data.supplier_tenant_id,
            priority=data.priority,
            quota_ratio=data.quota_ratio,
            lead_time_days=data.lead_time_days,
        )
        session.add(mapping)
        await session.flush()
        return mapping

    @staticmethod
    async def list_supplier_mappings(
        session: AsyncSession,
        tenant_id: str,
        product_id: Optional[str] = None,
    ) -> list[dict]:
        conditions = [PartSupplierMapping.tenant_id == tenant_id]
        if product_id:
            conditions.append(PartSupplierMapping.product_id == product_id)

        stmt = select(PartSupplierMapping).where(and_(*conditions)).order_by(
            PartSupplierMapping.priority,
        )
        result = await session.execute(stmt)
        mappings = result.scalars().all()

        items = []
        for m in mappings:
            product_name = None
            supplier_name = None
            p = await session.get(Product, m.product_id)
            if p:
                product_name = p.name
            s = await session.get(Tenant, m.supplier_tenant_id)
            if s:
                supplier_name = s.name
            items.append({
                "id": m.id,
                "tenant_id": m.tenant_id,
                "product_id": m.product_id,
                "product_name": product_name,
                "supplier_tenant_id": m.supplier_tenant_id,
                "supplier_name": supplier_name,
                "priority": m.priority,
                "quota_ratio": m.quota_ratio,
                "lead_time_days": m.lead_time_days,
                "is_active": m.is_active,
            })

        return items

    @staticmethod
    async def delete_supplier_mapping(
        session: AsyncSession, mapping_id: str, tenant_id: str,
    ):
        mapping = await session.get(PartSupplierMapping, mapping_id)
        if not mapping or mapping.tenant_id != tenant_id:
            raise NotFoundError("零件-供应商映射不存在")
        await session.delete(mapping)
        await session.flush()
