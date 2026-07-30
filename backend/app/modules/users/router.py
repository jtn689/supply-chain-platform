"""用户与认证路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.common.utils import PaginationParams
from .schemas import UserCreate, UserLogin, UserResponse, TokenResponse, UserUpdate
from .service import UserService
from .security import create_access_token

auth_router = APIRouter(prefix="/api/v1/auth", tags=["认证"])
users_router = APIRouter(prefix="/api/v1/users", tags=["用户"])


def _user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "tenant_id": user.tenant_id,
        "username": user.username,
        "display_name": user.display_name,
        "phone": user.phone,
        "email": user.email,
        "role_id": user.role_id,
        "status": user.status,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }


@auth_router.post("/register", summary="注册")
async def register(data: UserCreate, session: AsyncSession = Depends(get_session)):
    user = await UserService.create_user(session, data)
    token = create_access_token({"sub": user.id, "tenant_id": user.tenant_id, "role_id": user.role_id})
    return {"access_token": token, "token_type": "bearer", "user": _user_to_dict(user)}


@auth_router.post("/login", summary="登录")
async def login(data: UserLogin, session: AsyncSession = Depends(get_session)):
    user = await UserService.authenticate(session, data.username, data.password)
    token = create_access_token({"sub": user.id, "tenant_id": user.tenant_id, "role_id": user.role_id})
    return {"access_token": token, "token_type": "bearer", "user": _user_to_dict(user)}


@auth_router.get("/me", summary="当前用户信息")
async def get_me(current_user: User = Depends(get_current_user)):
    return _user_to_dict(current_user)


@users_router.get("", summary="用户列表")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    params = PaginationParams(page=page, page_size=page_size)
    result = await UserService.list_users(session, current_user.tenant_id, params)
    return {
        "items": [_user_to_dict(u) for u in result.items],
        "total": result.total,
        "page": result.page,
        "page_size": result.page_size,
        "pages": result.pages,
    }


@users_router.get("/{user_id}", summary="用户详情")
async def get_user(user_id: str, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    user = await UserService.get_by_id(session, user_id)
    if not user:
        from app.exceptions import NotFoundError
        raise NotFoundError("用户不存在")
    return _user_to_dict(user)


@users_router.put("/{user_id}", summary="更新用户")
async def update_user(user_id: str, data: UserUpdate, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    user = await UserService.update_user(session, user_id, data)
    return _user_to_dict(user)
