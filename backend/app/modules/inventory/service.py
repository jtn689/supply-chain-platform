"""库存服务层"""
from typing import Optional
from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from app.models import Product, InventoryItem, InventoryVisibility, Relationship
from app.exceptions import NotFoundError, ConflictError, ForbiddenError
from app.common.utils import PaginationParams, PageResult, make_page_result
from app.modules.inventory.schemas import (
    ProductCreate, ProductUpdate, InventoryCreate, InventoryUpdate,
    InventoryVisibilityCreate, FriendInventoryResponse,
)


def _calc_status(quantity: int, safety_stock: int) -> str:
    if quantity <= 0:
        return "out_of_stock"
    if quantity <= safety_stock:
        return "low_stock"
    return "normal"


class InventoryService:
    """产品与库存管理服务"""

    # ===== 产品 =====

    @staticmethod
    async def create_product(session: AsyncSession, tenant_id: str, data: ProductCreate) -> Product:
        # 检查 SKU 唯一
        existing = await session.execute(
            select(Product).where(and_(Product.tenant_id == tenant_id, Product.sku == data.sku))
        )
        if existing.scalar_one_or_none():
            raise ConflictError(f"SKU '{data.sku}' 在企业内已存在")
        product = Product(
            tenant_id=tenant_id,
            name=data.name,
            sku=data.sku,
            category=data.category,
            spec=data.spec,
            unit=data.unit,
            is_bom_root=data.is_bom_root,
            description=data.description,
        )
        session.add(product)
        await session.flush()
        return product

    @staticmethod
    async def update_product(
        session: AsyncSession, product_id: str, tenant_id: str, data: ProductUpdate
    ) -> Product:
        result = await session.execute(
            select(Product).where(and_(Product.id == product_id, Product.tenant_id == tenant_id))
        )
        product = result.scalar_one_or_none()
        if not product:
            raise NotFoundError("产品不存在")
        update_data = data.model_dump(exclude_unset=True)
        # 如果更新 SKU，检查唯一性
        if "sku" in update_data and update_data["sku"] != product.sku:
            dup = await session.execute(
                select(Product).where(
                    and_(
                        Product.tenant_id == tenant_id,
                        Product.sku == update_data["sku"],
                        Product.id != product_id,
                    )
                )
            )
            if dup.scalar_one_or_none():
                raise ConflictError(f"SKU '{update_data['sku']}' 在企业内已存在")
        for k, v in update_data.items():
            setattr(product, k, v)
        await session.flush()
        return product

    @staticmethod
    async def get_product(session: AsyncSession, product_id: str) -> Optional[Product]:
        result = await session.execute(select(Product).where(Product.id == product_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def list_products(
        session: AsyncSession,
        tenant_id: str,
        params: PaginationParams,
        category: Optional[str] = None,
    ) -> PageResult:
        conditions = [Product.tenant_id == tenant_id]
        if category:
            conditions.append(Product.category == category)
        # 总数
        count_q = select(func.count(Product.id)).where(and_(*conditions))
        total = (await session.execute(count_q)).scalar() or 0
        # 列表
        result = await session.execute(
            select(Product)
            .where(and_(*conditions))
            .order_by(Product.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        items = result.scalars().all()
        return make_page_result(items, total, params)

    # ===== 库存 =====

    @staticmethod
    async def create_inventory(
        session: AsyncSession, tenant_id: str, data: InventoryCreate
    ) -> InventoryItem:
        # 校验产品存在且属于该租户
        product = await InventoryService.get_product(session, data.product_id)
        if not product or product.tenant_id != tenant_id:
            raise NotFoundError("产品不存在或不属于当前企业")
        status = _calc_status(data.quantity, data.safety_stock)
        item = InventoryItem(
            tenant_id=tenant_id,
            product_id=data.product_id,
            quantity=data.quantity,
            safety_stock=data.safety_stock,
            warehouse=data.warehouse,
            location=data.location,
            status=status,
        )
        session.add(item)
        await session.flush()
        return item

    @staticmethod
    async def update_inventory(
        session: AsyncSession, item_id: str, tenant_id: str, data: InventoryUpdate
    ) -> InventoryItem:
        result = await session.execute(
            select(InventoryItem).where(
                and_(InventoryItem.id == item_id, InventoryItem.tenant_id == tenant_id)
            )
        )
        item = result.scalar_one_or_none()
        if not item:
            raise NotFoundError("库存项不存在")
        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(item, k, v)
        # 自动重算 status（除非用户显式设置了 status）
        if "status" not in update_data:
            item.status = _calc_status(item.quantity, item.safety_stock)
        await session.flush()
        return item

    @staticmethod
    async def get_inventory(
        session: AsyncSession, item_id: str, tenant_id: str
    ) -> Optional[InventoryItem]:
        result = await session.execute(
            select(InventoryItem).where(
                and_(InventoryItem.id == item_id, InventoryItem.tenant_id == tenant_id)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_inventory(
        session: AsyncSession,
        tenant_id: str,
        params: PaginationParams,
        status: Optional[str] = None,
    ) -> PageResult:
        conditions = [InventoryItem.tenant_id == tenant_id]
        if status:
            conditions.append(InventoryItem.status == status)
        # 总数
        count_q = select(func.count(InventoryItem.id)).where(and_(*conditions))
        total = (await session.execute(count_q)).scalar() or 0
        # 关联查询 product
        result = await session.execute(
            select(InventoryItem, Product.name, Product.unit)
            .join(Product, InventoryItem.product_id == Product.id)
            .where(and_(*conditions))
            .order_by(InventoryItem.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        rows = result.all()
        items = []
        for inv, pname, punit in rows:
            item_dict = {
                "id": inv.id,
                "tenant_id": inv.tenant_id,
                "product_id": inv.product_id,
                "product_name": pname,
                "quantity": inv.quantity,
                "safety_stock": inv.safety_stock,
                "warehouse": inv.warehouse,
                "location": inv.location,
                "status": inv.status,
                "unit": punit,
                "created_at": inv.created_at,
            }
            items.append(item_dict)
        return make_page_result(items, total, params)

    # ===== 好友库存 =====

    @staticmethod
    async def _are_friends(session: AsyncSession, tenant_a: str, tenant_b: str) -> bool:
        result = await session.execute(
            select(Relationship).where(
                and_(
                    or_(
                        and_(
                            Relationship.requester_id == tenant_a,
                            Relationship.responder_id == tenant_b,
                        ),
                        and_(
                            Relationship.requester_id == tenant_b,
                            Relationship.responder_id == tenant_a,
                        ),
                    ),
                    Relationship.status == "accepted",
                )
            )
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def list_friend_inventory(
        session: AsyncSession,
        tenant_id: str,
        friend_tenant_id: str,
        params: PaginationParams,
    ) -> PageResult:
        # 第一步：确认是好友
        if not await InventoryService._are_friends(session, tenant_id, friend_tenant_id):
            raise ForbiddenError("对方不是您的好友，无法查看库存")

        # 第二步：查可见性配置
        # 查 relationship_id
        rel_result = await session.execute(
            select(Relationship).where(
                or_(
                    and_(
                        Relationship.requester_id == friend_tenant_id,
                        Relationship.responder_id == tenant_id,
                    ),
                    and_(
                        Relationship.requester_id == tenant_id,
                        Relationship.responder_id == friend_tenant_id,
                    ),
                )
            )
        )
        rel = rel_result.scalar_one_or_none()
        relationship_id = rel.id if rel else None

        # 查 visibility 记录（friend_tenant_id 暴露给 tenant_id 的）
        vis_conditions = [
            InventoryVisibility.tenant_id == friend_tenant_id,
        ]
        if relationship_id:
            vis_conditions.append(InventoryVisibility.relationship_id == relationship_id)
        vis_result = await session.execute(
            select(InventoryVisibility).where(and_(*vis_conditions))
        )
        vis_records = vis_result.scalars().all()

        # 构建查询条件
        inv_conditions = [InventoryItem.tenant_id == friend_tenant_id]

        if vis_records:
            # 有显式可见性配置
            # 找出 visible=False 的产品 → 排除
            # 找出 visible=True 的产品 → 包含
            # product_id=None 的记录代表"全部产品"的可见性
            hidden_products = set()
            explicit_visible = set()
            has_global = False
            global_visible = True
            for v in vis_records:
                if v.product_id is None:
                    has_global = True
                    global_visible = v.visible
                else:
                    if v.visible:
                        explicit_visible.add(v.product_id)
                    else:
                        hidden_products.add(v.product_id)

            if has_global and not global_visible:
                # 全局隐藏，只显示显式可见的
                if explicit_visible:
                    inv_conditions.append(InventoryItem.product_id.in_(explicit_visible))
                else:
                    # 全部隐藏
                    inv_conditions.append(InventoryItem.product_id == "__none__")
            elif has_global and global_visible:
                # 全局可见，排除显式隐藏的
                if hidden_products:
                    inv_conditions.append(InventoryItem.product_id.notin_(hidden_products))
            else:
                # 没有全局配置，只显示显式可见的
                if explicit_visible:
                    inv_conditions.append(InventoryItem.product_id.in_(explicit_visible))
                else:
                    inv_conditions.append(InventoryItem.product_id == "__none__")
        # 如果没有 vis_records → 默认全部可见，不加额外条件

        # 总数
        count_q = select(func.count(InventoryItem.id)).where(and_(*inv_conditions))
        total = (await session.execute(count_q)).scalar() or 0
        # 查询
        result = await session.execute(
            select(InventoryItem, Product.name, Product.sku, Product.category, Product.spec, Product.unit)
            .join(Product, InventoryItem.product_id == Product.id)
            .where(and_(*inv_conditions))
            .order_by(InventoryItem.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        rows = result.all()
        items = [
            FriendInventoryResponse(
                product_id=inv.product_id,
                product_name=pname,
                sku=psku,
                category=pcat,
                spec=pspec,
                unit=punit,
                quantity=inv.quantity,
                warehouse=inv.warehouse,
            )
            for inv, pname, psku, pcat, pspec, punit in rows
        ]
        return make_page_result(items, total, params)

    # ===== 可见性配置 =====

    @staticmethod
    async def configure_visibility(
        session: AsyncSession, tenant_id: str, data: InventoryVisibilityCreate
    ) -> InventoryVisibility:
        # 检查是否已存在
        existing_q = select(InventoryVisibility).where(
            and_(
                InventoryVisibility.tenant_id == tenant_id,
                InventoryVisibility.relationship_id == data.relationship_id,
                InventoryVisibility.product_id == data.product_id if data.product_id else InventoryVisibility.product_id.is_(None),
            )
        )
        existing = await session.execute(existing_q)
        existing_rec = existing.scalar_one_or_none()
        if existing_rec:
            existing_rec.visible = data.visible
            await session.flush()
            return existing_rec
        vis = InventoryVisibility(
            tenant_id=tenant_id,
            relationship_id=data.relationship_id,
            product_id=data.product_id,
            visible=data.visible,
        )
        session.add(vis)
        await session.flush()
        return vis

    @staticmethod
    async def get_visibilities(
        session: AsyncSession, tenant_id: str, relationship_id: Optional[str] = None
    ) -> list:
        conditions = [InventoryVisibility.tenant_id == tenant_id]
        if relationship_id:
            conditions.append(InventoryVisibility.relationship_id == relationship_id)
        result = await session.execute(
            select(InventoryVisibility, Product.name)
            .outerjoin(Product, InventoryVisibility.product_id == Product.id)
            .where(and_(*conditions))
            .order_by(InventoryVisibility.created_at.desc())
        )
        rows = result.all()
        items = []
        for vis, pname in rows:
            item_dict = {
                "id": vis.id,
                "tenant_id": vis.tenant_id,
                "relationship_id": vis.relationship_id,
                "product_id": vis.product_id,
                "product_name": pname,
                "visible": vis.visible,
            }
            items.append(item_dict)
        return items
