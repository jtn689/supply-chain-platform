"""库存路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.dependencies import get_current_user, require_permission
from app.models import User
from app.common.utils import PaginationParams
from app.modules.inventory.schemas import (
    ProductCreate, ProductUpdate, ProductResponse,
    InventoryCreate, InventoryUpdate, InventoryResponse,
    InventoryVisibilityCreate, InventoryVisibilityResponse,
    FriendInventoryResponse,
)
from app.modules.inventory.service import InventoryService

router = APIRouter(prefix="/api/v1/inventory", tags=["库存"])


# ===== 产品 =====

@router.post("/products", response_model=ProductResponse)
async def create_product(
    data: ProductCreate,
    user: User = Depends(require_permission("inventory:create")),
    session: AsyncSession = Depends(get_session),
):
    """创建产品（企业管理员）"""
    return await InventoryService.create_product(session, user.tenant_id, data)


@router.get("/products")
async def list_products(
    page: int = 1,
    page_size: int = 20,
    category: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """产品列表"""
    params = PaginationParams(page=page, page_size=page_size)
    return await InventoryService.list_products(session, user.tenant_id, params, category)


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """产品详情"""
    product = await InventoryService.get_product(session, product_id)
    if not product:
        from app.exceptions import NotFoundError
        raise NotFoundError("产品不存在")
    return product


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    data: ProductUpdate,
    user: User = Depends(require_permission("inventory:update")),
    session: AsyncSession = Depends(get_session),
):
    """更新产品"""
    return await InventoryService.update_product(session, product_id, user.tenant_id, data)


# ===== 库存 =====

@router.post("/items")
async def create_inventory(
    data: InventoryCreate,
    user: User = Depends(require_permission("inventory:create")),
    session: AsyncSession = Depends(get_session),
):
    """创建库存项"""
    item = await InventoryService.create_inventory(session, user.tenant_id, data)
    return {"id": item.id, "message": "库存项创建成功"}


@router.get("/items")
async def list_inventory(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """库存列表"""
    params = PaginationParams(page=page, page_size=page_size)
    return await InventoryService.list_inventory(session, user.tenant_id, params, status)


@router.get("/items/{item_id}")
async def get_inventory(
    item_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """库存详情"""
    item = await InventoryService.get_inventory(session, item_id, user.tenant_id)
    if not item:
        from app.exceptions import NotFoundError
        raise NotFoundError("库存项不存在")
    if isinstance(item, dict):
        return item
    return InventoryResponse.model_validate(item).model_dump()


@router.put("/items/{item_id}")
async def update_inventory(
    item_id: str,
    data: InventoryUpdate,
    user: User = Depends(require_permission("inventory:update")),
    session: AsyncSession = Depends(get_session),
):
    """更新库存"""
    item = await InventoryService.update_inventory(session, item_id, user.tenant_id, data)
    if isinstance(item, dict):
        return item
    return InventoryResponse.model_validate(item).model_dump()


# ===== 好友库存 =====

@router.get("/friends/{friend_tenant_id}")
async def list_friend_inventory(
    friend_tenant_id: str,
    page: int = 1,
    page_size: int = 20,
    user: User = Depends(require_permission("inventory:view_friend")),
    session: AsyncSession = Depends(get_session),
):
    """查看好友库存"""
    params = PaginationParams(page=page, page_size=page_size)
    return await InventoryService.list_friend_inventory(
        session, user.tenant_id, friend_tenant_id, params
    )


# ===== 可见性配置 =====

@router.post("/visibilities", response_model=InventoryVisibilityResponse)
async def configure_visibility(
    data: InventoryVisibilityCreate,
    user: User = Depends(require_permission("inventory:update")),
    session: AsyncSession = Depends(get_session),
):
    """配置库存对好友的可见性"""
    return await InventoryService.configure_visibility(session, user.tenant_id, data)


@router.get("/visibilities")
async def get_visibilities(
    relationship_id: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """查看可见性配置"""
    return await InventoryService.get_visibilities(session, user.tenant_id, relationship_id)
