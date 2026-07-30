"""好友关系 Pydantic Schemas"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from app.common.utils import PaginationParams


class RelationshipCreate(BaseModel):
    """发起好友邀请"""
    responder_id: str
    note: Optional[str] = None


class RelationshipResponse(BaseModel):
    """好友关系响应"""
    id: str
    requester_id: str
    responder_id: str
    status: str
    requested_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    requester_note: Optional[str] = None
    responder_note: Optional[str] = None
    created_at: Optional[datetime] = None
    # 关联企业名
    requester_name: Optional[str] = None
    responder_name: Optional[str] = None


class RelationshipListParams(PaginationParams):
    """好友列表查询参数"""
    direction: Optional[str] = None  # inbound / outbound
    status: Optional[str] = None     # pending / accepted / rejected / blocked


class FriendCheckResponse(BaseModel):
    """好友关系检查响应"""
    is_friend: bool
    relationship_id: Optional[str] = None
    status: Optional[str] = None
