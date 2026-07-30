"""全局依赖注入：认证、权限、租户"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError, jwt
from app.config import settings
from app.database import get_session
from app.models import User, Role, RolePermission, Permission

security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """从 JWT 解析当前用户"""
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未提供认证令牌")
    try:
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="令牌无效")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="令牌解析失败")

    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    session: AsyncSession = Depends(get_session),
) -> Optional[User]:
    """可选认证：不强制要求登录"""
    if not credentials:
        return None
    try:
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            return None
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    except JWTError:
        return None


async def get_user_permissions(user: User, session: AsyncSession) -> set[str]:
    """获取用户的所有权限码"""
    result = await session.execute(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == user.role_id)
    )
    return {row[0] for row in result.all()}


def require_permission(permission_code: str):
    """权限检查依赖工厂"""

    async def _check(
        user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_session),
    ):
        perms = await get_user_permissions(user, session)
        if permission_code not in perms and "user:global_manage" not in perms:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"缺少权限: {permission_code}")
        return user

    return _check


def require_tenant_admin():
    """企业管理员权限检查"""
    async def _check(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
        result = await session.execute(select(Role).where(Role.id == user.role_id))
        role = result.scalar_one_or_none()
        if role and role.name not in ("tenant_admin", "super_admin"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要企业管理员权限")
        return user
    return _check
