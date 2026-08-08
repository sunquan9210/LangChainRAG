# -*- coding: utf-8 -*-
"""知识库相关请求响应模型。"""
from datetime import datetime

from pydantic import BaseModel


class KnowledgeDocInfo(BaseModel):
    """文档信息响应。"""
    id: int
    filename: str
    file_type: str
    file_size: int
    status: str
    error_message: str | None
    chunk_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChunkInfo(BaseModel):
    """切片信息响应（管理页展示）。"""
    id: int
    chunk_index: int
    content: str
    page_number: int | None
    heading: str | None
    char_count: int
    vector_id: str

    model_config = {"from_attributes": True}


class KnowledgeStats(BaseModel):
    """知识库统计响应。"""
    doc_count: int
    chunk_count: int
    total_size: int
