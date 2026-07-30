"""通知通道注册表 - 支持后期动态注册新通道"""
from .base import NotificationChannel
from .inapp import InAppChannel
from .wechat_work import WeChatWorkBotChannel
from .dingtalk import DingTalkBotChannel


class ChannelRegistry:
    """通道注册表 - 零耦合扩展新通知通道"""

    def __init__(self):
        self._channels: dict[str, NotificationChannel] = {
            "inapp": InAppChannel(),
            "wechat_work_bot": WeChatWorkBotChannel(),
            "dingtalk_bot": DingTalkBotChannel(),
        }

    def get(self, channel: str) -> NotificationChannel:
        ch = self._channels.get(channel)
        if not ch:
            raise ValueError(f"未知的通知通道: {channel}")
        return ch

    def register(self, name: str, channel: NotificationChannel):
        """注册新通道 - 后期扩展用"""
        self._channels[name] = channel

    def list_channels(self) -> list[str]:
        return list(self._channels.keys())


# 模块级单例
channel_registry = ChannelRegistry()
