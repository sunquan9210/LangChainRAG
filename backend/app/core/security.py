# -*- coding: utf-8 -*-
"""
安全模块：JWT 令牌生成/校验 + bcrypt 密码哈希。

大白话解释：
- 密码不能存明文（用户改完密码后数据库里存的是加密后的"乱码"），用 bcrypt 加密，
  即使数据库被偷也破解不出原密码。
- JWT 是一种"电子通行证"：用户登录成功后，后端签发一张带签名的通行证（token），
  之后用户每次请求带上它，后端验一下签名就知道"你是谁"，无需每次都查密码。
"""
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from app.core.config import settings

# OAuth2 密码模式的 token 获取入口（FastAPI 自动从请求头 Authorization 取 token）
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ==================== 密码处理 ====================

def hash_password(plain_password: str) -> str:
    """把明文密码加密成 bcrypt 哈希串。"""
    # 每次生成随机盐（salt），保证相同密码不同人加密结果不同
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """校验明文密码是否与哈希匹配。"""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # 哈希格式非法时返回 False，而不是抛异常
        return False


# ==================== JWT 令牌 ====================

def create_access_token(user_id: int, username: str, role: str, expires_minutes: int | None = None) -> str:
    """签发 JWT 访问令牌。

    令牌里放用户的基本信息（id/用户名/角色），附带过期时间，并用密钥签名。
    """
    expire_minutes = expires_minutes or settings.access_token_expire_minutes
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload = {
        "sub": str(user_id),          # 标准字段：主题 = 用户 id
        "username": username,
        "role": role,
        "exp": expire,                # 过期时间
        "iat": datetime.now(timezone.utc),  # 签发时间
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    """解析并校验 JWT 令牌，返回载荷；无效/过期则抛 JWTError。"""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])


# ==================== 依赖注入（鉴权） ====================

class AuthDependency:
    """鉴权依赖的辅助类：从 token 中提取用户信息。"""

    @staticmethod
    def get_token_data(token: str = Depends(oauth2_scheme)) -> dict:
        """从请求中提取并校验 token，返回其中的用户数据。"""
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已失效，请重新登录",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            payload = decode_token(token)
            user_id = payload.get("sub")
            if user_id is None:
                raise credentials_exception
            return payload
        except JWTError:
            raise credentials_exception


def get_token_user_id(token_data: dict = Depends(AuthDependency.get_token_data)) -> int:
    """返回当前登录用户的 id。"""
    return int(token_data["sub"])


def get_token_role(token_data: dict = Depends(AuthDependency.get_token_data)) -> str:
    """返回当前登录用户的角色（user/admin）。"""
    return token_data.get("role", "user")
