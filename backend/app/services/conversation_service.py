# -*- coding: utf-8 -*-
"""
会话服务：会话 CRUD + 历史记录加载。

大白话解释：
- 会话管理 = 聊天窗口管理。这里处理：新建会话、列出会话、重命名、删除、取历史消息。
- 关键安全点：所有操作都校验"这个会话属于当前用户"，防止越权访问他人会话。
"""
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError, ErrorCodes
from app.models.conversation import Conversation
from app.models.message import Message
from app.repositories.conversation_repo import ConversationRepository, MessageRepository


class ConversationService:
    """会话业务逻辑。"""

    @staticmethod
    def _get_owned(db: Session, conv_id: int, user_id: int) -> Conversation:
        """获取并校验会话归属（防越权：只能操作自己的会话）。"""
        conv = ConversationRepository.get_by_id(db, conv_id)
        if conv is None:
            raise BusinessError("会话不存在", ErrorCodes.NOT_FOUND, 404)
        if conv.user_id != user_id:
            raise BusinessError("无权访问该会话", ErrorCodes.OWNER_MISMATCH, 403)
        return conv

    @staticmethod
    def create(db: Session, user_id: int, title: str | None = None) -> Conversation:
        """新建会话。标题默认"新会话"，第一条提问后会更新为首问摘要。"""
        return ConversationRepository.create(db, user_id, title=title or "新会话")

    @staticmethod
    def list_conversations(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
    ):
        """列出当前用户的会话（按最后活跃时间倒序）。"""
        return ConversationRepository.list_by_user(db, user_id, page, page_size, keyword)

    @staticmethod
    def rename(db: Session, conv_id: int, user_id: int, title: str) -> Conversation:
        """重命名会话。"""
        conv = ConversationService._get_owned(db, conv_id, user_id)
        return ConversationRepository.rename(db, conv, title)

    @staticmethod
    def delete(db: Session, conv_id: int, user_id: int) -> None:
        """删除会话（连带删除全部消息）。"""
        conv = ConversationService._get_owned(db, conv_id, user_id)
        ConversationRepository.delete(db, conv)

    @staticmethod
    def get_messages(
        db: Session,
        conv_id: int,
        user_id: int,
        before_id: int | None = None,
        page_size: int = 50,
    ) -> list[Message]:
        """取会话历史消息（分页，向上加载更多）。"""
        conv = ConversationService._get_owned(db, conv_id, user_id)
        return MessageRepository.list_by_conversation(db, conv.id, before_id, page_size)

    @staticmethod
    def load_history_for_rag(db: Session, conv_id: int, user_id: int, limit: int = 20) -> list[Message]:
        """取最近 N 条消息，用于注入大模型上下文（RAG 问答时调用）。"""
        conv = ConversationService._get_owned(db, conv_id, user_id)
        return MessageRepository.load_recent_history(db, conv.id, limit)

    @staticmethod
    def update_title_from_first_question(db: Session, conv_id: int, first_question: str) -> None:
        """用第一条提问生成会话标题（截取前 30 字）。"""
        title = first_question.strip().replace("\n", " ")[:30]
        if not title:
            title = "新会话"
        conv = ConversationRepository.get_by_id(db, conv_id)
        if conv and conv.title == "新会话":
            ConversationRepository.rename(db, conv, title)
