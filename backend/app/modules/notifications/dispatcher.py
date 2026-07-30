"""通知分发器 - 策略模式，根据配置分发到各通道"""
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import NotificationConfig
from .channels.registry import channel_registry, ChannelRegistry
from .channels.base import NotificationPayload

logger = logging.getLogger(__name__)


class NotificationDispatcher:
    """通知分发器 - 根据企业配置的事件+通道，分发通知"""

    def __init__(self, registry: ChannelRegistry):
        self._registry = registry

    async def dispatch(
        self,
        session: AsyncSession,
        event_type: str,
        tenant_id: str,
        title: str,
        content: str,
        reference_type: str | None = None,
        reference_id: str | None = None,
    ):
        """分发通知 - 查配置，逐个通道发送"""
        # 查询该企业该事件的所有活跃配置
        result = await session.execute(
            select(NotificationConfig).where(
                NotificationConfig.tenant_id == tenant_id,
                NotificationConfig.event_type == event_type,
                NotificationConfig.is_active == True,
            )
        )
        configs = result.scalars().all()

        if not configs:
            # 没有配置时，默认发给租户所有用户（兜底逻辑可选）
            logger.debug(f"租户 {tenant_id} 无 {event_type} 通知配置，跳过分发")
            return

        for config in configs:
            try:
                payload = NotificationPayload(
                    event_type=event_type,
                    tenant_id=tenant_id,
                    title=title,
                    content=content,
                    reference_type=reference_type,
                    reference_id=reference_id,
                    receiver_user_id=config.receiver_user_id,
                    receiver_tenant_id=tenant_id,
                )
                channel = self._registry.get(config.channel)
                send_result = await channel.send(payload, session)
                logger.debug(
                    f"通知分发: event={event_type}, channel={config.channel}, "
                    f"receiver={config.receiver_user_id}, status={send_result.status}"
                )
            except Exception as e:
                logger.error(
                    f"通知分发失败: event={event_type}, channel={config.channel}, "
                    f"receiver={config.receiver_user_id}, error={e}"
                )


# 模块级单例
dispatcher = NotificationDispatcher(channel_registry)
