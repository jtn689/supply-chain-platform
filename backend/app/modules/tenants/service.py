"""企业业务逻辑"""
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Tenant
from app.exceptions import NotFoundError
from app.common.utils import PaginationParams, PageResult, make_page_result
from .schemas import TenantCreate, TenantUpdate


class TenantService:
    """企业服务"""

    @staticmethod
    async def create_tenant(session: AsyncSession, data: TenantCreate) -> Tenant:
        tenant = Tenant(
            name=data.name,
            short_name=data.short_name,
            industry=data.industry,
            contact_phone=data.contact_phone,
            contact_email=data.contact_email,
            address=data.address,
            wecom_webhook_url=data.wecom_webhook_url,
            dingtalk_webhook_url=data.dingtalk_webhook_url,
            status="active",
        )
        session.add(tenant)
        await session.flush()
        return tenant

    @staticmethod
    async def get_by_id(session: AsyncSession, tenant_id: str) -> Optional[Tenant]:
        result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def update_tenant(session: AsyncSession, tenant_id: str, data: TenantUpdate) -> Tenant:
        tenant = await TenantService.get_by_id(session, tenant_id)
        if not tenant:
            raise NotFoundError("企业不存在")
        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(tenant, k, v)
        await session.flush()
        return tenant

    @staticmethod
    async def list_tenants(session: AsyncSession, params: PaginationParams, keyword: Optional[str] = None) -> PageResult:
        count_q = select(func.count()).select_from(Tenant).where(Tenant.status == "active")
        q = select(Tenant).where(Tenant.status == "active")
        if keyword:
            like = f"%{keyword}%"
            count_q = count_q.where(Tenant.name.ilike(like))
            q = q.where(Tenant.name.ilike(like))
        total = (await session.execute(count_q)).scalar() or 0
        q = q.order_by(Tenant.created_at.desc()).offset(params.offset).limit(params.limit)
        result = await session.execute(q)
        tenants = result.scalars().all()
        return make_page_result(list(tenants), total, params)
