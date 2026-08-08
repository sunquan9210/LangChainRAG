# -*- coding: utf-8 -*-
"""认证路由：注册 / 登录 / 修改密码。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, LoginResponse, RegisterRequest, UserInfo
from app.schemas.common import ok
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """用户注册。"""
    user = AuthService.register(db, payload.username, payload.password, payload.nickname)
    return ok(UserInfo.model_validate(user), "注册成功")


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """用户登录，返回 JWT 令牌。"""
    token, user = AuthService.login(db, payload.username, payload.password)
    return ok(LoginResponse(access_token=token, user=UserInfo.model_validate(user)))


@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """修改密码（需登录）。"""
    AuthService.change_password(db, user, payload.old_password, payload.new_password)
    return ok(message="密码修改成功")
