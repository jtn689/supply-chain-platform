"""用户业务逻辑"""
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User, Tenant, Role, Permission, RolePermission
from app.exceptions import NotFoundError, ConflictError, UnauthorizedError
from app.common.utils import PaginationParams, PageResult, make_page_result
from .schemas import UserCreate, UserUpdate
from .security import hash_password, verify_password, create_access_token


# 预置权限码
_PERMISSION_CODES = [
    ("tenant:create", "创建企业", "tenant"),
    ("tenant:update", "更新企业", "tenant"),
    ("tenant:delete", "删除企业", "tenant"),
    ("user:global_manage", "全局用户管理", "user"),
    ("user:manage_tenant", "企业管理用户", "user"),
    ("relationship:invite", "发起好友邀请", "relationship"),
    ("relationship:accept", "接受好友邀请", "relationship"),
    ("relationship:block", "拉黑好友", "relationship"),
    ("relationship:list", "查看好友列表", "relationship"),
    ("inventory:view_own", "查看自家库存", "inventory"),
    ("inventory:create", "创建库存", "inventory"),
    ("inventory:update", "更新库存", "inventory"),
    ("inventory:delete", "删除库存", "inventory"),
    ("inventory:view_friend", "查看好友库存", "inventory"),
    ("order:create", "创建订单", "order"),
    ("order:view_own", "查看自家订单", "order"),
    ("order:view_inbound", "查看收到的订单", "order"),
    ("order:confirm", "确认订单", "order"),
    ("order:complete", "完成订单", "order"),
    ("order:cancel", "取消订单", "order"),
    ("deal:view", "查看成交记录", "deal"),
    ("deal:pin", "置顶成交记录", "deal"),
    ("deal:unpin", "取消置顶", "deal"),
    ("price:view_cost", "查看成本价", "price"),
    ("price:manage_cost", "管理成本价", "price"),
    ("price:view_display", "查看展示价", "price"),
    ("price:manage_display", "管理展示价", "price"),
    ("bom:create", "创建BOM", "bom"),
    ("bom:update", "更新BOM", "bom"),
    ("bom:delete", "删除BOM", "bom"),
    ("bom:view", "查看BOM", "bom"),
    ("bom:split_order", "BOM拆单", "bom"),
    ("notification:config", "通知配置", "notification"),
    ("notification:view", "查看通知", "notification"),
    ("notification:mark_read", "标记已读", "notification"),
    ("stats:view", "查看统计", "stats"),
]

# 角色权限映射
_ROLE_PERMISSIONS = {
    "super_admin": [c[0] for c in _PERMISSION_CODES],
    "tenant_admin": [
        "relationship:invite", "relationship:accept", "relationship:block", "relationship:list",
        "inventory:view_own", "inventory:create", "inventory:update", "inventory:delete", "inventory:view_friend",
        "order:create", "order:view_own", "order:view_inbound", "order:confirm", "order:complete", "order:cancel",
        "deal:view", "deal:pin", "deal:unpin",
        "price:view_cost", "price:manage_cost", "price:view_display", "price:manage_display",
        "bom:create", "bom:update", "bom:delete", "bom:view", "bom:split_order",
        "notification:config", "notification:view", "notification:mark_read",
        "stats:view", "user:manage_tenant",
        "tenant:update",
    ],
    "employee": [
        "relationship:list", "relationship:invite",
        "inventory:view_own", "inventory:view_friend",
        "order:create", "order:view_own", "order:view_inbound",
        "deal:view",
        "price:view_display",
        "bom:view",
        "notification:view", "notification:mark_read",
        "stats:view",
    ],
    "notification_receiver": [
        "relationship:list",
        "inventory:view_own", "inventory:view_friend",
        "order:view_own", "order:view_inbound",
        "deal:view",
        "notification:view", "notification:mark_read",
        "stats:view",
    ],
}


async def ensure_permissions_and_roles(session: AsyncSession):
    """初始化权限和角色数据（幂等）"""
    # 创建权限
    perm_map = {}
    for code, name, module in _PERMISSION_CODES:
        result = await session.execute(select(Permission).where(Permission.code == code))
        perm = result.scalar_one_or_none()
        if not perm:
            perm = Permission(id=code, code=code, name=name, module=module)
            session.add(perm)
            await session.flush()
        perm_map[code] = perm.id

    # 创建全局角色
    for role_name in ["super_admin", "tenant_admin", "employee", "notification_receiver"]:
        result = await session.execute(select(Role).where(Role.name == role_name, Role.tenant_id.is_(None)))
        role = result.scalar_one_or_none()
        if not role:
            role = Role(id=f"role_{role_name}", name=role_name, tenant_id=None,
                        description=f"{role_name} 全局角色")
            session.add(role)
            await session.flush()

        # 分配权限
        for pcode in _ROLE_PERMISSIONS.get(role_name, []):
            pid = perm_map.get(pcode)
            if pid:
                result = await session.execute(
                    select(RolePermission).where(
                        RolePermission.role_id == role.id,
                        RolePermission.permission_id == pid,
                    )
                )
                if not result.scalar_one_or_none():
                    session.add(RolePermission(role_id=role.id, permission_id=pid))
    await session.flush()


class UserService:
    """用户服务"""

    @staticmethod
    async def create_user(session: AsyncSession, data: UserCreate) -> User:
        """注册用户：自动创建企业（如未指定）+ 分配 tenant_admin 角色"""
        # 检查用户名是否已存在
        result = await session.execute(select(User).where(User.username == data.username))
        if result.scalar_one_or_none():
            raise ConflictError("用户名已存在")

        # 创建企业
        tenant_name = data.tenant_name or f"{data.username}的企业"
        tenant = Tenant(name=tenant_name, status="active")
        session.add(tenant)
        await session.flush()

        # 确保 roles 和 permissions 已初始化
        await ensure_permissions_and_roles(session)

        # 分配 tenant_admin 角色
        result = await session.execute(select(Role).where(Role.name == "tenant_admin", Role.tenant_id.is_(None)))
        role = result.scalar_one_or_none()

        user = User(
            tenant_id=tenant.id,
            username=data.username,
            password_hash=hash_password(data.password),
            display_name=data.display_name or data.username,
            phone=data.phone,
            email=data.email,
            role_id=role.id if role else "",
            status="active",
        )
        session.add(user)
        await session.flush()
        return user

    @staticmethod
    async def authenticate(session: AsyncSession, username: str, password: str) -> Optional[User]:
        """用户名密码认证"""
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedError("用户名或密码错误")
        if user.status != "active":
            raise UnauthorizedError("用户已被禁用")
        # 更新最后登录时间
        user.last_login_at = datetime.now(timezone.utc)
        await session.flush()
        return user

    @staticmethod
    async def get_by_id(session: AsyncSession, user_id: str) -> Optional[User]:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def update_user(session: AsyncSession, user_id: str, data: UserUpdate) -> User:
        user = await UserService.get_by_id(session, user_id)
        if not user:
            raise NotFoundError("用户不存在")
        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(user, k, v)
        await session.flush()
        return user

    @staticmethod
    async def list_users(session: AsyncSession, tenant_id: str, params: PaginationParams) -> PageResult:
        # 总数
        count_q = select(func.count()).select_from(User).where(User.tenant_id == tenant_id)
        total = (await session.execute(count_q)).scalar() or 0
        # 列表
        q = (
            select(User)
            .where(User.tenant_id == tenant_id)
            .order_by(User.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        result = await session.execute(q)
        users = result.scalars().all()
        return make_page_result(list(users), total, params)
