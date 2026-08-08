# -*- coding: utf-8 -*-
"""
异常模块：统一业务异常 + 全局异常处理器。

大白话解释：
- 系统任何地方出错，都用这里的"统一格式"返回给前端（{code, message}），
  而不是让浏览器看到一堆技术报错信息。
- 前端拿到统一格式后能识别"这是业务错误"，弹友好的提示。
"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class BusinessError(Exception):
    """业务逻辑错误。code 用 4xxx 表示，与前端约定。"""

    def __init__(self, message: str, code: int = 4000, status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


# 常见业务错误码（与前端统一约定）
class ErrorCodes:
    USERNAME_EXISTS = 4001        # 用户名已存在
    INVALID_CREDENTIALS = 4002    # 账号或密码错误
    USER_DISABLED = 4003          # 账号被禁用
    OLD_PASSWORD_WRONG = 4004     # 原密码错误
    FORBIDDEN = 4005              # 无权限
    NOT_FOUND = 4006              # 资源不存在
    OWNER_MISMATCH = 4007         # 越权操作他人资源
    FILE_TOO_LARGE = 4008         # 文件过大
    FILE_TYPE_UNSUPPORTED = 4009  # 文件类型不支持
    DOC_NOT_READY = 4010          # 文档尚未处理完成


def register_exception_handlers(app: FastAPI) -> None:
    """把各类异常统一转成 {code, message, data} 响应格式。"""

    @app.exception_handler(BusinessError)
    async def business_error_handler(request: Request, exc: BusinessError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "data": None},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code * 10, "message": str(exc.detail), "data": None},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        # 参数校验失败：提取第一条错误信息，方便前端定位
        first_error = exc.errors()[0] if exc.errors() else {}
        msg = first_error.get("msg", "参数校验失败")
        return JSONResponse(
            status_code=422,
            content={"code": 4220, "message": msg, "data": None},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        # 兜底：未预期的服务器错误，不向用户泄露技术细节
        return JSONResponse(
            status_code=500,
            content={"code": 5000, "message": "服务器内部错误，请稍后重试", "data": None},
        )
