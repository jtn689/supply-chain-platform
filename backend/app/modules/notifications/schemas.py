"""通知模块 Pydantic schemas"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.common.utils import PaginationParams


class NotificationConfigCreate(BaseModel):
    event_type: str
    channel: str = "inapp"
    receiver_user_id: str
    receiver_role_label: Optional[str] = None


class NotificationConfigResponse(BaseModel):
    id: str
    tenant_id: str
    event_type: str
    channel: str
    receiver_user_id: str
    receiver_name: Optional[str] = None
    receiver_role_label: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationConfigUpdate(BaseModel):
    is_active: Optional[bool] = None
    receiver_role_label: Optional[str] = None


class InAppMessageResponse(BaseModel):
    id: str
    title: str
    content: str
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationListParams(PaginationParams):
    is_read: Optional[bool] = None
    event_type: Optional[str] = None


class UnreadCountResponse(BaseModel):
    unread_count: int


class MarkReadResponse(BaseModel):
    message_id: str
    is_read: bool


class MarkAllReadResponse(BaseModel):
    updated_count: int
