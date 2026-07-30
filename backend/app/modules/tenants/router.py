"""企业路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.common.utils import PaginationParams
from .schemas import TenantCreate, TenantUpdate, TenantResponse
from .service import TenantService

router = APIRouter(prefix="/api/v1/tenants", tags=["企业"])


@router.post("", response_model=TenantResponse, summary="创建企业")
async def create_tenant(
    data: TenantCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    tenant = await TenantService.create_tenant(session, data)
    return TenantResponse.model_validate(tenant)


@router.get("", summary="企业列表")
async def list_tenants(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(None, description="搜索关键词"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    params = PaginationParams(page=page, page_size=page_size)
    result = await TenantService.list_tenants(session, params, keyword)
    return {
        "items": [TenantResponse.model_validate(t) for t in result.items],
        "total": result.total,
        "page": result.page,
        "page_size": result.page_size,
        "pages": result.pages,
    }


@router.get("/{tenant_id}", response_model=TenantResponse, summary="企业详情")
async def get_tenant(tenant_id: str, session: AsyncSession = Depends(get_session)):
    from app.exceptions import NotFoundError
    tenant = await TenantService.get_by_id(session, tenant_id)
    if not tenant:
        raise NotFoundError("企业不存在")
    return TenantResponse.model_validate(tenant)


@router.put("/{tenant_id}", response_model=TenantResponse, summary="更新企业信息")
async def update_tenant(
    tenant_id: str,
    data: TenantUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    tenant = await TenantService.update_tenant(session, tenant_id, data)
    return TenantResponse.model_validate(tenant)
