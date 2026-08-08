# -*- coding: utf-8 -*-
"""
会话表模型。

大白话解释：
- 一个"会话"就是用户和 AI 的一次连续聊天（类似微信里的一个聊天窗口）。
- 每个会话属于一个用户；一个会话里有多条消息。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Conversation(Base):
    """用户与 AI 的聊天会话。"""

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 归属用户（多用户隔离的关键字段）
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    # 会话标题：默认取第一句提问，用户可手动改名
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    # 最后活跃时间：侧栏按它倒序排列（最近聊的排最上面）
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # 关联
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Conversation id={self.id} user_id={self.user_id} title={self.title}>"
