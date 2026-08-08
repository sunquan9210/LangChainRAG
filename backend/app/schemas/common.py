# -*- coding: utf-8 -*-
"""统一响应模型。

大白话解释：
- 所有接口（除了流式 SSE）都返回这个统一结构 {code, message, data}，
  前端据此统一处理成功/失败，不用每个接口单独判断。
"""
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一响应体。code=0 表示成功，非 0 表示业务错误。"""
    code: int = 0
    message: str = "ok"
    data: T | None = None


def ok(data=None, message: str = "ok") -> dict:
    """构造成功响应。"""
    return {"code": 0, "message": message, "data": data}
