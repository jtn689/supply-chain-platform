"""订单状态机"""
from app.exceptions import ValidationError


class OrderStatusMachine:
    ALLOWED_TRANSITIONS: dict[str, list[str]] = {
        "pending": ["confirmed", "cancelled"],
        "confirmed": ["shipping", "cancelled"],
        "shipping": ["completed", "cancelled"],
        "completed": [],
        "cancelled": [],
    }

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        allowed = cls.ALLOWED_TRANSITIONS.get(current, [])
        return target in allowed

    @classmethod
    def transition(cls, current: str, target: str) -> str:
        if not cls.can_transition(current, target):
            raise ValidationError(
                f"订单状态不允许从 {current} 转换到 {target}，"
                f"允许的目标状态: {cls.ALLOWED_TRANSITIONS.get(current, [])}"
            )
        return target
