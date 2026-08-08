# -*- coding: utf-8 -*-
"""认证路由：注册 / 登录 / 修改密码。"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import BusinessError
from app.core.rate_limit import login_limiter, register_limiter
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, LoginResponse, RegisterRequest, UserInfo
from app.schemas.common import ok
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["认证"])


def _client_ip(request: Request) -> str:
    """获取客户端 IP（兼容直接访问和走代理两种情况）。"""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/register")
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """用户注册（带 IP 限流，防止刷号）。"""
    ip = _client_ip(request)
    if not register_limiter.is_allowed(ip):
        raise BusinessError("注册过于频繁，请稍后再试", code=4290, status_code=429)
    user = AuthService.register(db, payload.username, payload.password, payload.nickname)
    return ok(UserInfo.model_validate(user), "注册成功")


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """用户登录，返回 JWT 令牌（带 IP 限流，防止暴力破解）。"""
    ip = _client_ip(request)
    if not login_limiter.is_allowed(ip):
        raise BusinessError("登录尝试过于频繁，请 1 分钟后再试", code=4290, status_code=429)
    token, user = AuthService.login(db, payload.username, payload.password)
    return ok(LoginResponse(access_token=token, user=UserInfo.model_validate(user)))


@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """修改密码（需登录）。"""
    AuthService.change_password(db, user, payload.old_password, payload.new_password)
    return ok(message="密码修改成功")
