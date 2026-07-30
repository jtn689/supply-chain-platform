"""通知服务 - 配置管理 + 站内消息管理"""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_
from app.models import NotificationConfig, InAppMessage, User
from app.common.utils import PaginationParams, PageResult, make_page_result
from app.exceptions import NotFoundError
from .schemas import (
    NotificationConfigCreate,
    NotificationConfigUpdate,
    NotificationListParams,
)


class NotificationService:

    async def get_configs(
        self, session: AsyncSession, tenant_id: str, event_type: Optional[str] = None
    ) -> list[dict]:
        """获取企业的通知配置列表"""
        stmt = (
            select(
                NotificationConfig,
                User.display_name.label("receiver_name"),
            )
            .outerjoin(User, User.id == NotificationConfig.receiver_user_id)
            .where(NotificationConfig.tenant_id == tenant_id)
        )
        if event_type:
            stmt = stmt.where(NotificationConfig.event_type == event_type)
        stmt = stmt.order_by(NotificationConfig.created_at.desc())
        result = await session.execute(stmt)
        rows = result.all()

        return [
            {
                "id": cfg.id,
                "tenant_id": cfg.tenant_id,
                "event_type": cfg.event_type,
                "channel": cfg.channel,
                "receiver_user_id": cfg.receiver_user_id,
                "receiver_name": receiver_name,
                "receiver_role_label": cfg.receiver_role_label,
                "is_active": cfg.is_active,
                "created_at": cfg.created_at,
            }
            for cfg, receiver_name in rows
        ]

    async def create_config(
        self, session: AsyncSession, tenant_id: str, data: NotificationConfigCreate
    ) -> NotificationConfig:
        config = NotificationConfig(
            tenant_id=tenant_id,
            event_type=data.event_type,
            channel=data.channel,
            receiver_user_id=data.receiver_user_id,
            receiver_role_label=data.receiver_role_label,
            is_active=True,
        )
        session.add(config)
        await session.flush()
        return config

    async def update_config(
        self, session: AsyncSession, config_id: str, data: NotificationConfigUpdate
    ) -> NotificationConfig:
        result = await session.execute(
            select(NotificationConfig).where(NotificationConfig.id == config_id)
        )
        config = result.scalar_one_or_none()
        if not config:
            raise NotFoundError("通知配置不存在")

        if data.is_active is not None:
            config.is_active = data.is_active
        if data.receiver_role_label is not None:
            config.receiver_role_label = data.receiver_role_label
        await session.flush()
        return config

    async def list_messages(
        self, session: AsyncSession, user_id: str, params: NotificationListParams
    ) -> PageResult[dict]:
        """获取用户的站内消息列表"""
        stmt = select(InAppMessage).where(InAppMessage.user_id == user_id)
        if params.is_read is not None:
            stmt = stmt.where(InAppMessage.is_read == params.is_read)
        if params.event_type:
            # 通过 reference_type 简化筛选
            stmt = stmt.where(InAppMessage.reference_type == params.event_type)

        # 计算总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await session.execute(count_stmt)).scalar() or 0

        # 分页
        stmt = stmt.order_by(InAppMessage.created_at.desc()).offset(params.offset).limit(params.limit)
        result = await session.execute(stmt)
        messages = result.scalars().all()

        items = [
            {
                "id": m.id,
                "title": m.title,
                "content": m.content,
                "reference_type": m.reference_type,
                "reference_id": m.reference_id,
                "is_read": m.is_read,
                "read_at": m.read_at,
                "created_at": m.created_at,
            }
            for m in messages
        ]
        return make_page_result(items, total, params)

    async def mark_read(
        self, session: AsyncSession, message_id: str, user_id: str
    ) -> InAppMessage:
        result = await session.execute(
            select(InAppMessage).where(
                and_(InAppMessage.id == message_id, InAppMessage.user_id == user_id)
            )
        )
        message = result.scalar_one_or_none()
        if not message:
            raise NotFoundError("消息不存在")

        message.is_read = True
        message.read_at = datetime.now(timezone.utc)
        await session.flush()
        return message

    async def mark_all_read(self, session: AsyncSession, user_id: str) -> int:
        result = await session.execute(
            update(InAppMessage)
            .where(and_(InAppMessage.user_id == user_id, InAppMessage.is_read == False))
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await session.flush()
        return result.rowcount

    async def get_unread_count(self, session: AsyncSession, user_id: str) -> int:
        result = await session.execute(
            select(func.count()).where(
                and_(InAppMessage.user_id == user_id, InAppMessage.is_read == False)
            )
        )
        return result.scalar() or 0


notification_service = NotificationService()
