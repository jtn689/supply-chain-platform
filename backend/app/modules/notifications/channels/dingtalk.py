"""钉钉机器人通道 - MVP预留，不实际发送"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import NotificationRecord, Tenant
from .base import NotificationChannel, NotificationPayload, SendResult


class DingTalkBotChannel(NotificationChannel):
    async def send(self, payload: NotificationPayload, session: AsyncSession) -> SendResult:
        # 查询企业的钉钉 webhook URL
        result = await session.execute(
            select(Tenant).where(Tenant.id == payload.tenant_id)
        )
        tenant = result.scalar_one_or_none()

        if not tenant or not tenant.dingtalk_webhook_url:
            return SendResult(status="skipped", error_message="企业未配置钉钉机器人 webhook")

        # 创建通知记录
        record = NotificationRecord(
            tenant_id=payload.tenant_id,
            event_type=payload.event_type,
            channel="dingtalk_bot",
            receiver_tenant_id=payload.tenant_id,
            title=payload.title,
            content=payload.content,
            reference_type=payload.reference_type,
            reference_id=payload.reference_id,
            status="skipped",
            error_message="MVP阶段未启用钉钉机器人",
        )
        session.add(record)
        await session.flush()

        # TODO: 生产环境用 httpx.AsyncClient POST 到 webhook_url
        # payload = {
        #     "msgtype": "markdown",
        #     "markdown": {
        #         "title": notification.title,
        #         "text": f"### {notification.title}\n\n{notification.content}"
        #     }
        # }
        # async with httpx.AsyncClient() as client:
        #     response = await client.post(tenant.dingtalk_webhook_url, json=payload)

        return SendResult(
            status="skipped",
            error_message="MVP阶段未启用钉钉机器人",
            record_id=record.id,
        )
