"""BOM 路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User, Order
from app.modules.bom.schemas import (
    BOMNodeCreate, BOMItemCreate, BOMItemUpdate,
    PartSupplierMappingCreate,
)
from app.modules.bom.service import BOMService
from app.modules.bom.engine import BOMEngine
from app.common.utils import PaginationParams
from app.exceptions import NotFoundError

router = APIRouter(prefix="/api/v1/bom", tags=["BOM"])


# ─── BOM 节点 ───

@router.post("/nodes")
async def create_bom_node(
    data: BOMNodeCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    node = await BOMService.create_bom_node(session, user.tenant_id, data)
    return {
        "id": node.id,
        "tenant_id": node.tenant_id,
        "root_product_id": node.root_product_id,
        "version": node.version,
        "description": node.description,
        "is_active": node.is_active,
        "created_at": node.created_at.isoformat() if node.created_at else None,
    }


@router.get("/nodes")
async def list_bom_nodes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    params = PaginationParams(page=page, page_size=page_size)
    result = await BOMService.list_bom_nodes(session, user.tenant_id, params)
    return result.model_dump(mode="json")


@router.get("/nodes/{node_id}")
async def get_bom_node(
    node_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    node = await BOMService.get_bom_node(session, node_id)
    if not node or node.tenant_id != user.tenant_id:
        raise NotFoundError("BOM 节点不存在")
    from app.models import Product
    root_name = None
    if node.root_product_id:
        p = await session.get(Product, node.root_product_id)
        if p:
            root_name = p.name
    return {
        "id": node.id,
        "tenant_id": node.tenant_id,
        "root_product_id": node.root_product_id,
        "root_product_name": root_name,
        "version": node.version,
        "description": node.description,
        "is_active": node.is_active,
        "created_at": node.created_at.isoformat() if node.created_at else None,
    }


@router.get("/nodes/{node_id}/tree")
async def get_bom_tree(
    node_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    tree = await BOMService.get_bom_tree(session, node_id)
    if not tree:
        raise NotFoundError("BOM 节点不存在")
    return tree


# ─── BOM 子项 ───

@router.post("/nodes/{node_id}/items")
async def add_bom_item(
    node_id: str,
    data: BOMItemCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    node = await BOMService.get_bom_node(session, node_id)
    if not node or node.tenant_id != user.tenant_id:
        raise NotFoundError("BOM 节点不存在")
    item = await BOMService.add_bom_item(session, node_id, data)
    from app.models import Product
    comp_name = None
    if item.component_product_id:
        p = await session.get(Product, item.component_product_id)
        if p:
            comp_name = p.name
    return {
        "id": item.id,
        "bom_node_id": item.bom_node_id,
        "parent_item_id": item.parent_item_id,
        "component_product_id": item.component_product_id,
        "component_name": comp_name,
        "quantity": item.quantity,
        "unit": item.unit,
        "level": item.level,
        "is_leaf": item.is_leaf,
        "sort_order": item.sort_order,
    }


@router.put("/items/{item_id}")
async def update_bom_item(
    item_id: str,
    data: BOMItemUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    item = await BOMService.update_bom_item(session, item_id, data)
    return {
        "id": item.id,
        "bom_node_id": item.bom_node_id,
        "parent_item_id": item.parent_item_id,
        "component_product_id": item.component_product_id,
        "quantity": item.quantity,
        "unit": item.unit,
        "level": item.level,
        "is_leaf": item.is_leaf,
        "sort_order": item.sort_order,
    }


@router.delete("/items/{item_id}")
async def delete_bom_item(
    item_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await BOMService.delete_bom_item(session, item_id)
    return {"message": "已删除"}


# ─── 零件-供应商映射 ───

@router.post("/supplier-mappings")
async def create_supplier_mapping(
    data: PartSupplierMappingCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    mapping = await BOMService.create_supplier_mapping(session, user.tenant_id, data)
    return {
        "id": mapping.id,
        "tenant_id": mapping.tenant_id,
        "product_id": mapping.product_id,
        "supplier_tenant_id": mapping.supplier_tenant_id,
        "priority": mapping.priority,
        "quota_ratio": mapping.quota_ratio,
        "lead_time_days": mapping.lead_time_days,
        "is_active": mapping.is_active,
    }


@router.get("/supplier-mappings")
async def list_supplier_mappings(
    product_id: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    mappings = await BOMService.list_supplier_mappings(session, user.tenant_id, product_id)
    return mappings


@router.delete("/supplier-mappings/{mapping_id}")
async def delete_supplier_mapping(
    mapping_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await BOMService.delete_supplier_mapping(session, mapping_id, user.tenant_id)
    return {"message": "已删除"}


# ─── BOM 拆单 ───

@router.post("/split/{order_id}")
async def split_order(
    order_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    order = await session.get(Order, order_id)
    if not order:
        raise NotFoundError("订单不存在")
    if order.seller_tenant_id != user.tenant_id:
        from app.exceptions import ForbiddenError
        raise ForbiddenError("只有卖方可以执行 BOM 拆单")

    result = await BOMEngine.split_order(session, order)
    return {
        "split_orders": [
            {
                "order_id": so.order_id,
                "order_no": so.order_no,
                "supplier_tenant_id": so.supplier_tenant_id,
                "supplier_name": so.supplier_name,
                "items_count": so.items_count,
            }
            for so in result.split_orders
        ],
        "shortage_warnings": [
            {
                "product_id": sw.product_id,
                "product_name": sw.product_name,
                "demand_quantity": sw.demand_quantity,
                "reason": sw.reason,
            }
            for sw in result.shortage_warnings
        ],
    }
