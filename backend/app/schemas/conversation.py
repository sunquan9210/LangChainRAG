# -*- coding: utf-8 -*-
"""会话 / 消息相关请求响应模型。"""
import json
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ConversationCreateRequest(BaseModel):
    """新建会话请求体。"""
    title: str | None = Field(default=None, max_length=200, description="会话标题（不填则默认'新会话'）")


class ConversationRenameRequest(BaseModel):
    """重命名会话请求体。"""
    title: str = Field(min_length=1, max_length=200)


class ConversationInfo(BaseModel):
    """会话信息响应。"""
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CitationItem(BaseModel):
    """引用溯源条目（AI 回答引用的知识库片段）。"""
    chunk_id: int
    doc_id: int
    doc_name: str
    page: int | None = None
    heading: str | None = None
    snippet: str = ""
    score: float = 0.0


class MessageInfo(BaseModel):
    """消息响应。

    注意：citation_json 在数据库里存的是 JSON 字符串（如 '[]' 或 '[{...}]'），
    这里用字段校验器把它解析成列表，方便前端直接使用。
    """
    id: int
    conversation_id: int
    role: str
    content: str
    status: str
    citation_json: list[CitationItem] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("citation_json", mode="before")
    @classmethod
    def parse_citation_json(cls, v):
        """把 JSON 字符串解析成列表（容错：空/非法返回 None）。"""
        if v is None or isinstance(v, list):
            return v
        try:
            parsed = json.loads(v)
            return parsed if isinstance(parsed, list) else None
        except (json.JSONDecodeError, TypeError):
            return None


class MessageStreamRequest(BaseModel):
    """流式问答请求体。"""
    conversation_id: int
    content: str = Field(min_length=1, max_length=8000)
    top_k: int | None = Field(default=None, ge=1, le=20, description="检索片段数，默认用全局配置")


class PageResult(BaseModel):
    """统一分页结构。"""
    list: list
    total: int
    page: int
    page_size: int
