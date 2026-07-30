"""企业相关 Pydantic schemas"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    name: str = Field(..., max_length=100, description="企业名称")
    short_name: Optional[str] = Field(None, max_length=30)
    industry: Optional[str] = Field(None, max_length=50)
    contact_phone: Optional[str] = Field(None, max_length=20)
    contact_email: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    wecom_webhook_url: Optional[str] = Field(None, max_length=255, description="企业微信机器人webhook")
    dingtalk_webhook_url: Optional[str] = Field(None, max_length=255, description="钉钉机器人webhook")


class TenantUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    short_name: Optional[str] = Field(None, max_length=30)
    industry: Optional[str] = Field(None, max_length=50)
    contact_phone: Optional[str] = Field(None, max_length=20)
    contact_email: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    logo_url: Optional[str] = Field(None, max_length=255)
    wecom_webhook_url: Optional[str] = Field(None, max_length=255)
    dingtalk_webhook_url: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = Field(None, pattern="^(active|suspended|deactivated)$")


class TenantResponse(BaseModel):
    id: str
    name: str
    short_name: Optional[str] = None
    industry: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None
    logo_url: Optional[str] = None
    wecom_webhook_url: Optional[str] = None
    dingtalk_webhook_url: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
