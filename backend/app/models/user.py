# -*- coding: utf-8 -*-
"""
用户表模型。

大白话解释：
- 一张表 = 一张 Excel 表，每个字段 = 一列。
- 这里定义用户的信息：账号、密码（加密后）、角色（管理员/普通用户）等。
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    """系统用户。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 登录名，唯一，加索引加速登录查询
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    # 密码哈希（bcrypt 加密后的串，绝不存明文）
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # 昵称（显示用，可选）
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # 角色：admin = 管理员（可管理知识库），user = 普通用户（只能问答）
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)
    # 是否启用（管理员可禁用违规账号）
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # 最近一次登录时间（管理页展示用）
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # 关联：一个用户有多条会话（懒加载，用到时才查）
    conversations = relationship("Conversation", back_populates="user", lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<User id={self.id} username={self.username} role={self.role}>"
