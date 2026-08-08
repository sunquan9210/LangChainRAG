# -*- coding: utf-8 -*-
"""
消息表模型。

大白话解释：
- 一条"消息"就是聊天窗口里的一条记录（用户问的，或 AI 答的）。
- citation_json 记录 AI 回答引用了知识库里哪些片段，前端据此展示"引用来源卡片"。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Message(Base):
    """聊天消息（用户提问 / AI 回答）。"""

    __tablename__ = "messages"
    # 复合索引：(conversation_id, id) 让"按会话取出全部消息并排序"更快
    __table_args__ = (Index("ix_messages_conv_id", "conversation_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 所属会话
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), nullable=False)
    # 归属用户（冗余字段：方便按用户清理/鉴权）
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    # 角色：user = 用户提问，assistant = AI 回答
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # 消息正文。AI 回答里可能带 [1][2] 这类引用编号标记
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 状态：complete 正常 / failed 生成失败 / streaming 流式生成中
    status: Mapped[str] = mapped_column(String(20), default="complete", nullable=False)
    # 引用溯源 JSON 数组（见 utils/citations.py），格式：
    # [{"chunk_id":1,"doc_id":2,"doc_name":"xx.pdf","page":3,"heading":"充电","snippet":"...","score":0.8}]
    citation_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 该消息的 token 用量（统计/论文数据用，可选）
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    # 关联
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Message id={self.id} conv={self.conversation_id} role={self.role}>"
