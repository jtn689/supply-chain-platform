"""WebSocket 连接管理器"""
import asyncio
import json
from typing import Optional
from fastapi import WebSocket
from app.config import settings


class ConnectionManager:
    """管理 WebSocket 连接，支持用户多端"""

    def __init__(self):
        # user_id → [WebSocket]
        self._connections: dict[str, list[WebSocket]] = {}
        # 在线用户集合：user_id → tenant_id
        self._online_users: dict[str, str] = {}

    async def connect(self, user_id: str, tenant_id: str, ws: WebSocket):
        await ws.accept()
        if user_id not in self._connections:
            self._connections[user_id] = []
        self._connections[user_id].append(ws)
        self._online_users[user_id] = tenant_id

    def disconnect(self, user_id: str, ws: WebSocket):
        if user_id in self._connections:
            try:
                self._connections[user_id].remove(ws)
            except ValueError:
                pass
            if not self._connections[user_id]:
                del self._connections[user_id]
                self._online_users.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict):
        """向指定用户发送消息"""
        if user_id not in self._connections:
            return
        dead_ws = []
        for ws in self._connections[user_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead_ws.append(ws)
        for ws in dead_ws:
            self.disconnect(user_id, ws)

    async def broadcast_to_tenant(self, tenant_id: str, message: dict, exclude_user_id: Optional[str] = None):
        """向租户下所有在线用户广播"""
        for uid, tid in list(self._online_users.items()):
            if tid == tenant_id and uid != exclude_user_id:
                await self.send_to_user(uid, message)

    def is_user_online(self, user_id: str) -> bool:
        return user_id in self._connections and len(self._connections[user_id]) > 0

    @property
    def online_count(self) -> int:
        return len(self._connections)


# 全局单例
ws_manager = ConnectionManager()
