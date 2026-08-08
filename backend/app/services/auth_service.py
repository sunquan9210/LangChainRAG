# -*- coding: utf-8 -*-
"""
认证服务：注册 / 登录 / 修改密码 / 初始化种子管理员。

大白话解释：
- 这是"账号系统"的核心逻辑：谁能注册、登录对不对、改密码时怎么校验。
- 登录成功后签发 JWT 令牌，前端拿令牌访问后续所有接口。
"""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessError, ErrorCodes
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repo import UserRepository


class AuthService:
    """账号相关业务逻辑。"""

    @staticmethod
    def register(db: Session, username: str, password: str, nickname: str | None = None) -> User:
        """用户注册。

        校验：用户名不能重复；密码加密后入库；新用户默认普通角色。
        """
        username = username.strip()
        # 查重：防止注册重名
        if UserRepository.get_by_username(db, username):
            raise BusinessError("用户名已存在", ErrorCodes.USERNAME_EXISTS)
        password_hash = hash_password(password)
        user = UserRepository.create(db, username, password_hash, role="user", nickname=nickname)
        return user

    @staticmethod
    def login(db: Session, username: str, password: str) -> tuple[str, User]:
        """登录：校验账号密码，成功返回 (JWT令牌, 用户对象)。"""
        user = UserRepository.get_by_username(db, username.strip())
        # 统一提示"账号或密码错误"，不泄露具体是哪个不对（防撞库）
        if user is None or not verify_password(password, user.password_hash):
            raise BusinessError("账号或密码错误", ErrorCodes.INVALID_CREDENTIALS, 401)
        if not user.is_active:
            raise BusinessError("账号已被禁用，请联系管理员", ErrorCodes.USER_DISABLED, 403)
        # 记录最近登录时间
        UserRepository.update(db, user, last_login_at=datetime.now())
        token = create_access_token(user.id, user.username, user.role)
        return token, user

    @staticmethod
    def change_password(db: Session, user: User, old_password: str, new_password: str) -> None:
        """修改密码：先验证旧密码正确，再更新为新密码。"""
        if not verify_password(old_password, user.password_hash):
            raise BusinessError("原密码错误", ErrorCodes.OLD_PASSWORD_WRONG)
        new_hash = hash_password(new_password)
        UserRepository.update(db, user, password_hash=new_hash)

    @staticmethod
    def seed_admin(db: Session) -> None:
        """初始化种子管理员（admin / 123456）。

        首次启动时若管理员不存在则创建；已存在则跳过，避免重复。
        """
        admin_username = settings.admin_username or "admin"
        admin_password = settings.admin_password or "123456"
        existing = UserRepository.get_by_username(db, admin_username)
        if existing is not None:
            return
        password_hash = hash_password(admin_password)
        UserRepository.create(db, admin_username, password_hash, role="admin", nickname="系统管理员")
