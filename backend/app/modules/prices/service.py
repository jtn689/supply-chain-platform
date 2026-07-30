"""价格管理业务逻辑"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models import Price, Product
from app.modules.prices.schemas import PriceCreate, PriceUpdate
from app.exceptions import NotFoundError, ConflictError


class PriceService:

    @staticmethod
    async def create_price(
        session: AsyncSession, tenant_id: str, data: PriceCreate,
    ) -> Price:
        # 检查重复
        existing = await session.execute(
            select(Price).where(
                Price.tenant_id == tenant_id,
                Price.product_id == data.product_id,
                Price.price_type == data.price_type,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("该产品的此类型价格已存在，请更新而非创建")

        price = Price(
            tenant_id=tenant_id,
            product_id=data.product_id,
            price_type=data.price_type,
            amount=data.amount,
            currency=data.currency,
            effective_from=data.effective_from,
            effective_to=data.effective_to,
        )
        session.add(price)
        await session.flush()
        return price

    @staticmethod
    async def update_price(
        session: AsyncSession, price_id: str, tenant_id: str, data: PriceUpdate,
    ) -> Price:
        price = await session.get(Price, price_id)
        if not price or price.tenant_id != tenant_id:
            raise NotFoundError("价格记录不存在")

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(price, key, value)

        await session.flush()
        return price

    @staticmethod
    async def delete_price(
        session: AsyncSession, price_id: str, tenant_id: str,
    ):
        price = await session.get(Price, price_id)
        if not price or price.tenant_id != tenant_id:
            raise NotFoundError("价格记录不存在")
        await session.delete(price)
        await session.flush()

    @staticmethod
    async def list_prices(
        session: AsyncSession,
        tenant_id: str,
        product_id: Optional[str] = None,
        price_type: Optional[str] = None,
    ) -> list[dict]:
        conditions = [Price.tenant_id == tenant_id]
        if product_id:
            conditions.append(Price.product_id == product_id)
        if price_type:
            conditions.append(Price.price_type == price_type)

        stmt = select(Price).where(and_(*conditions)).order_by(Price.product_id, Price.price_type)
        result = await session.execute(stmt)
        prices = result.scalars().all()

        items = []
        for price in prices:
            product_name = None
            if price.product_id:
                p = await session.get(Product, price.product_id)
                if p:
                    product_name = p.name
            items.append({
                "id": price.id,
                "tenant_id": price.tenant_id,
                "product_id": price.product_id,
                "product_name": product_name,
                "price_type": price.price_type,
                "amount": price.amount,
                "currency": price.currency,
                "effective_from": price.effective_from,
                "effective_to": price.effective_to,
                "created_at": price.created_at,
            })

        return items

    @staticmethod
    async def get_product_prices(
        session: AsyncSession, tenant_id: str, product_id: str,
    ) -> dict:
        stmt = select(Price).where(
            Price.tenant_id == tenant_id,
            Price.product_id == product_id,
        )
        result = await session.execute(stmt)
        prices = result.scalars().all()

        response = {}
        for p in prices:
            response[p.price_type] = p.amount
        return response
