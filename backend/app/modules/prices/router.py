"""价格管理路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.modules.prices.schemas import PriceCreate, PriceUpdate
from app.modules.prices.service import PriceService
from app.exceptions import NotFoundError

router = APIRouter(prefix="/api/v1/prices", tags=["价格管理"])


@router.post("")
async def create_price(
    data: PriceCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    price = await PriceService.create_price(session, user.tenant_id, data)
    return {
        "id": price.id,
        "tenant_id": price.tenant_id,
        "product_id": price.product_id,
        "price_type": price.price_type,
        "amount": price.amount,
        "currency": price.currency,
        "effective_from": price.effective_from.isoformat() if price.effective_from else None,
        "effective_to": price.effective_to.isoformat() if price.effective_to else None,
    }


@router.get("")
async def list_prices(
    product_id: Optional[str] = Query(None),
    price_type: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await PriceService.list_prices(session, user.tenant_id, product_id, price_type)


@router.put("/{price_id}")
async def update_price(
    price_id: str,
    data: PriceUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    price = await PriceService.update_price(session, price_id, user.tenant_id, data)
    return {
        "id": price.id,
        "tenant_id": price.tenant_id,
        "product_id": price.product_id,
        "price_type": price.price_type,
        "amount": price.amount,
        "currency": price.currency,
        "effective_from": price.effective_from.isoformat() if price.effective_from else None,
        "effective_to": price.effective_to.isoformat() if price.effective_to else None,
    }


@router.delete("/{price_id}")
async def delete_price(
    price_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await PriceService.delete_price(session, price_id, user.tenant_id)
    return {"message": "已删除"}


@router.get("/product/{product_id}")
async def get_product_prices(
    product_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await PriceService.get_product_prices(session, user.tenant_id, product_id)
