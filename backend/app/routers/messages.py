# -*- coding: utf-8 -*-
"""
消息路由：流式问答接口（SSE）。

大白话解释：
- 这是问答的核心接口。浏览器发来一个问题，这里通过 SSE（Server-Sent Events）
  把 AI 的回答"逐字"推给浏览器——打字机效果，用户不用干等。
- SSE 事件格式：{type: "token"|"citations"|"done"|"error"}
"""
import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.conversation import MessageStreamRequest
from app.services.rag_service import RagService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/messages", tags=["消息"])


def _sse(event: dict) -> str:
    """把事件对象转成 SSE 帧（data: JSON + 空行）。"""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def stream_message(
    payload: MessageStreamRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """流式问答（SSE）。用户发送问题，逐字接收 AI 回答。"""

    async def event_generator():
        try:
            async for event in RagService.stream_chat(
                db,
                user.id,
                payload.conversation_id,
                payload.content,
                payload.top_k,
            ):
                yield _sse(event)
        except Exception as e:
            # 兜底：流式过程中的异常（如权限错误）转成 SSE error 事件
            logger.exception("SSE 流式问答异常")
            msg = getattr(e, "message", None) or str(e)
            yield _sse({"type": "error", "message": msg[:200]})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 让 Nginx 不要缓冲，保证逐字推送
        },
    )
