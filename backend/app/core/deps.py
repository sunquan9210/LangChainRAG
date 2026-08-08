# -*- coding: utf-8 -*-
"""
公共依赖模块：把鉴权和数据库依赖组合成可复用的 FastAPI 依赖。

大白话解释：
- 很多接口都需要"先确认用户登录了，并且从数据库查到他的完整信息"。
  写在这里一次，所有接口直接复用，不用重复代码。
"""
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import BusinessError, ErrorCodes
from app.core.security import get_token_role, get_token_user_id
from app.models.user import User
from app.repositories.user_repo import UserRepository


def get_current_user(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_token_user_id),
) -> User:
    """获取当前登录用户（完整对象）。用于需要用户信息的接口。"""
    user = UserRepository.get_by_id(db, user_id)
    if user is None:
        raise BusinessError("用户不存在或已被删除", ErrorCodes.NOT_FOUND, 401)
    if not user.is_active:
        raise BusinessError("账号已被禁用，请联系管理员", ErrorCodes.USER_DISABLED, 403)
    return user


def get_current_admin(
    user: User = Depends(get_current_user),
    role: str = Depends(get_token_role),
) -> User:
    """获取当前登录管理员（权限校验）。用于知识库管理接口。"""
    if role != "admin" or user.role != "admin":
        raise BusinessError("无权限操作，需要管理员身份", ErrorCodes.FORBIDDEN, 403)
    return user
