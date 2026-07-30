"""全局异常类"""
from typing import Optional, Any


class AppException(Exception):
    """应用基础异常"""

    def __init__(self, message: str, status_code: int = 400, detail: Optional[Any] = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(message, status_code=404)


class ForbiddenError(AppException):
    def __init__(self, message: str = "无权限"):
        super().__init__(message, status_code=403)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "未认证"):
        super().__init__(message, status_code=401)


class ConflictError(AppException):
    def __init__(self, message: str = "资源冲突"):
        super().__init__(message, status_code=409)


class ValidationError(AppException):
    def __init__(self, message: str = "数据校验失败"):
        super().__init__(message, status_code=422)
