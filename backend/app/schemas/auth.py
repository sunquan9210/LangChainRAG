# -*- coding: utf-8 -*-
"""
认证相关请求/响应模型。

大白话解释：
- 前端传数据给后端时，后端先用这里定义的结构"检查一遍"（比如密码不能太短），
  不合法直接拒绝，避免脏数据进系统。
"""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    """注册请求体。"""
    username: str = Field(min_length=3, max_length=50, description="用户名（3-50字符）")
    password: str = Field(min_length=6, max_length=64, description="密码（至少6位）")
    nickname: str | None = Field(default=None, max_length=50)

    @field_validator("username")
    @classmethod
    def username_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("用户名不能为空")
        return v


class LoginRequest(BaseModel):
    """登录请求体。"""
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    """修改密码请求体。"""
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=64)


class UserInfo(BaseModel):
    """用户信息响应（绝不包含密码哈希）。"""
    id: int
    username: str
    nickname: str | None
    role: str
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    """登录成功响应：返回 JWT 令牌 + 用户信息。"""
    access_token: str
    token_type: str = "bearer"
    user: UserInfo
