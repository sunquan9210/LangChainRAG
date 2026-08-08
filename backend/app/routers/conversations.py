# -*- coding: utf-8 -*-
"""会话路由：新建/列表/历史/重命名/删除。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import ok
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationInfo,
    ConversationRenameRequest,
    MessageInfo,
    PageResult,
)
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/api/conversations", tags=["会话"])


@router.get("")
def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(None, max_length=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """会话列表（分页，按最近活跃排序）。"""
    convs, total = ConversationService.list_conversations(db, user.id, page, page_size, keyword)
    data = PageResult(
        list=[ConversationInfo.model_validate(c) for c in convs],
        total=total,
        page=page,
        page_size=page_size,
    )
    return ok(data)


@router.post("")
def create_conversation(
    payload: ConversationCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """新建会话。"""
    conv = ConversationService.create(db, user.id, payload.title)
    return ok(ConversationInfo.model_validate(conv), "会话创建成功")


@router.get("/{conv_id}/messages")
def get_messages(
    conv_id: int,
    before_id: int | None = Query(None, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """会话历史消息（向上翻页：传 before_id 取更早的消息）。"""
    messages = ConversationService.get_messages(db, conv_id, user.id, before_id, page_size)
    data = PageResult(
        list=[MessageInfo.model_validate(m) for m in messages],
        total=0,
        page=0,
        page_size=page_size,
    )
    return ok(data)


@router.patch("/{conv_id}")
def rename_conversation(
    conv_id: int,
    payload: ConversationRenameRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """重命名会话。"""
    conv = ConversationService.rename(db, conv_id, user.id, payload.title)
    return ok(ConversationInfo.model_validate(conv), "重命名成功")


@router.delete("/{conv_id}")
def delete_conversation(
    conv_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """删除会话。"""
    ConversationService.delete(db, conv_id, user.id)
    return ok(message="会话已删除")
