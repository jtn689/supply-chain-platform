"""通知模块路由 - 配置管理 + 站内消息 + WebSocket端点"""
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError
from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.config import settings
from app.ws_manager import ws_manager
from .service import notification_service
from .schemas import (
    NotificationConfigCreate,
    NotificationConfigResponse,
    NotificationConfigUpdate,
    InAppMessageResponse,
    NotificationListParams,
    UnreadCountResponse,
    MarkReadResponse,
    MarkAllReadResponse,
)
from app.common.utils import PageResult

router = APIRouter(prefix="/api/v1/notifications", tags=["通知"])


# ========== 通知配置 ==========

@router.post("/configs", response_model=NotificationConfigResponse)
async def create_config(
    data: NotificationConfigCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """创建通知接收人配置"""
    config = await notification_service.create_config(session, user.tenant_id, data)
    return NotificationConfigResponse.model_validate(config)


@router.get("/configs")
async def list_configs(
    event_type: str | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """获取企业的通知配置列表"""
    configs = await notification_service.get_configs(session, user.tenant_id, event_type)
    return configs


@router.put("/configs/{config_id}", response_model=NotificationConfigResponse)
async def update_config(
    config_id: str,
    data: NotificationConfigUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """更新通知配置（激活/停用）"""
    config = await notification_service.update_config(session, config_id, data)
    return NotificationConfigResponse.model_validate(config)


# ========== 站内消息 ==========

@router.get("/messages")
async def list_messages(
    page: int = 1,
    page_size: int = 20,
    is_read: bool | None = None,
    event_type: str | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """获取站内消息列表"""
    params = NotificationListParams(page=page, page_size=page_size, is_read=is_read, event_type=event_type)
    return await notification_service.list_messages(session, user.id, params)


@router.post("/messages/{message_id}/read", response_model=MarkReadResponse)
async def mark_read(
    message_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """标记单条消息已读"""
    message = await notification_service.mark_read(session, message_id, user.id)
    return MarkReadResponse(message_id=message.id, is_read=message.is_read)


@router.post("/messages/read-all", response_model=MarkAllReadResponse)
async def mark_all_read(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """全部标记已读"""
    count = await notification_service.mark_all_read(session, user.id)
    return MarkAllReadResponse(updated_count=count)


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """获取未读消息数量"""
    count = await notification_service.get_unread_count(session, user.id)
    return UnreadCountResponse(unread_count=count)


# ========== WebSocket 端点 ==========

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    """WebSocket 实时推送端点

    客户端连接: ws://host:port/ws?token=<jwt_token>
    """
    # 解析 JWT 获取 user_id, tenant_id
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        tenant_id: str = payload.get("tenant_id")
        if not user_id or not tenant_id:
            await websocket.close(code=4001, reason="令牌无效")
            return
    except JWTError:
        await websocket.close(code=4001, reason="令牌解析失败")
        return

    # 建立连接
    await ws_manager.connect(user_id, tenant_id, websocket)
    try:
        # 发送连接成功消息
        await websocket.send_json({"type": "connected", "message": "WebSocket 连接成功"})

        # 循环接收消息（心跳保活）
        while True:
            data = await websocket.receive_text()
            # 处理客户端心跳
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
    except Exception:
        ws_manager.disconnect(user_id, websocket)
