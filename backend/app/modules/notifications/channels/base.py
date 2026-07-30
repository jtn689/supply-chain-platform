"""通知通道抽象基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class NotificationPayload:
    event_type: str
    tenant_id: str
    title: str
    content: str
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    receiver_user_id: Optional[str] = None
    receiver_tenant_id: Optional[str] = None


@dataclass
class SendResult:
    status: str  # sent / failed / skipped
    error_message: Optional[str] = None
    record_id: Optional[str] = None


class NotificationChannel(ABC):
    @abstractmethod
    async def send(self, payload: NotificationPayload, session) -> SendResult:
        ...
