# -*- coding: utf-8 -*-
"""用户路由：查看/修改个人信息。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import UserInfo
from app.schemas.common import ok

router = APIRouter(prefix="/api/users", tags=["用户"])


class UpdateProfileRequest(BaseModel):
    """更新个人信息请求体。"""
    nickname: str | None = Field(default=None, max_length=50)


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    """获取当前登录用户信息。"""
    return ok(UserInfo.model_validate(user))


@router.patch("/me")
def update_me(payload: UpdateProfileRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """更新昵称等个人信息。"""
    updated = UserRepository.update(db, user, nickname=payload.nickname)
    return ok(UserInfo.model_validate(updated))
