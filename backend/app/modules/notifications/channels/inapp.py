"""站内消息通道 - 写入DB + WebSocket实时推送"""
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import NotificationRecord, InAppMessage
from app.ws_manager import ws_manager
from .base import NotificationChannel, NotificationPayload, SendResult


class InAppChannel(NotificationChannel):
    async def send(self, payload: NotificationPayload, session: AsyncSession) -> SendResult:
        if not payload.receiver_user_id:
            return SendResult(status="skipped", error_message="站内消息需要 receiver_user_id")

        # 1. 创建通知记录
        record = NotificationRecord(
            tenant_id=payload.tenant_id,
            event_type=payload.event_type,
            channel="inapp",
            receiver_user_id=payload.receiver_user_id,
            receiver_tenant_id=payload.receiver_tenant_id,
            title=payload.title,
            content=payload.content,
            reference_type=payload.reference_type,
            reference_id=payload.reference_id,
            status="sent",
            sent_at=datetime.now(timezone.utc),
        )
        session.add(record)
        await session.flush()

        # 2. 创建站内消息
        message = InAppMessage(
            notification_record_id=record.id,
            tenant_id=payload.tenant_id,
            user_id=payload.receiver_user_id,
            title=payload.title,
            content=payload.content,
            reference_type=payload.reference_type,
            reference_id=payload.reference_id,
            is_read=False,
        )
        session.add(message)
        await session.flush()

        # 3. WebSocket 实时推送
        ws_message = {
            "type": "notification",
            "title": payload.title,
            "content": payload.content,
            "reference_type": payload.reference_type,
            "reference_id": payload.reference_id,
        }
        await ws_manager.send_to_user(payload.receiver_user_id, ws_message)

        return SendResult(status="sent", record_id=record.id)
