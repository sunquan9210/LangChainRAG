# -*- coding: utf-8 -*-
"""会话数据访问层。"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message


class ConversationRepository:
    """会话表操作。"""

    @staticmethod
    def get_by_id(db: Session, conv_id: int) -> Conversation | None:
        """按主键查会话。"""
        return db.get(Conversation, conv_id)

    @staticmethod
    def create(db: Session, user_id: int, title: str = "新会话") -> Conversation:
        """新建会话。"""
        conv = Conversation(user_id=user_id, title=title)
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def list_by_user(db: Session, user_id: int, page: int = 1, page_size: int = 20, keyword: str | None = None):
        """按用户列出会话（按最后活跃时间倒序），支持关键词搜索标题。"""
        query = select(Conversation).where(Conversation.user_id == user_id)
        if keyword:
            query = query.where(Conversation.title.like(f"%{keyword}%"))
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        convs = db.scalars(
            query.order_by(Conversation.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return convs, total

    @staticmethod
    def touch(db: Session, conv: Conversation) -> None:
        """更新会话最后活跃时间（触发 onupdate）。"""
        conv.updated_at = func.now()
        db.commit()

    @staticmethod
    def rename(db: Session, conv: Conversation, title: str) -> Conversation:
        """重命名会话。"""
        conv.title = title
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def delete(db: Session, conv: Conversation) -> None:
        """删除会话（级联删除其全部消息）。"""
        db.delete(conv)
        db.commit()


class MessageRepository:
    """消息表操作。"""

    @staticmethod
    def create(
        db: Session,
        conversation_id: int,
        user_id: int,
        role: str,
        content: str,
        status: str = "complete",
        citation_json: str | None = None,
        token_count: int | None = None,
    ) -> Message:
        """新增一条消息。"""
        msg = Message(
            conversation_id=conversation_id,
            user_id=user_id,
            role=role,
            content=content,
            status=status,
            citation_json=citation_json,
            token_count=token_count,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def list_by_conversation(
        db: Session,
        conversation_id: int,
        before_id: int | None = None,
        page_size: int = 50,
    ) -> list[Message]:
        """按会话取消息（倒序取最新的 page_size 条；before_id 用于向上翻页）。"""
        query = select(Message).where(Message.conversation_id == conversation_id)
        if before_id is not None:
            query = query.where(Message.id < before_id)
        rows = db.scalars(query.order_by(Message.id.desc()).limit(page_size)).all()
        # 倒序取出后再正序返回，方便前端直接渲染
        return list(reversed(rows))

    @staticmethod
    def load_recent_history(db: Session, conversation_id: int, limit: int = 20) -> list[Message]:
        """取最近 N 条消息（按时间正序），用于注入模型上下文。"""
        rows = db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(limit)
        ).all()
        return list(reversed(rows))
