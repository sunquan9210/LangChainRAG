# -*- coding: utf-8 -*-
"""
知识库路由：文档上传 / 列表 / 详情 / 切片 / 删除 / 统计。

所有接口都需要管理员身份（get_current_admin 依赖，普通用户访问返回 403）。
"""
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.user import User
from app.schemas.common import ok
from app.schemas.knowledge import ChunkInfo, KnowledgeDocInfo, KnowledgeStats
from app.services.knowledge_service import KnowledgeService
from app.tasks.ingest_tasks import run_ingest_in_background

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


@router.post("/upload")
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """上传文档（仅管理员）。上传后自动进入后台处理（解析→切片→向量化）。

    注意：用普通 def 而不是 async def——读取文件是同步阻塞操作，
    普通 def 会让 FastAPI 自动丢到线程池执行，避免卡住事件循环。
    """
    doc = KnowledgeService.upload_document(db, file)
    # 触发后台入库任务
    run_ingest_in_background(doc.id)
    return ok(KnowledgeDocInfo.model_validate(doc), "文档上传成功，正在后台处理")


@router.get("/documents")
def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = Query(None, pattern="^(uploading|processing|ready|failed)$"),
    keyword: str | None = Query(None, max_length=100),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """文档列表（分页，可按状态/关键词筛选）。"""
    docs, total = KnowledgeService.list_documents(db, page, page_size, status, keyword)
    return ok(
        {
            "list": [KnowledgeDocInfo.model_validate(d) for d in docs],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/documents/{doc_id}")
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """文档详情。"""
    doc = KnowledgeService.get_document(db, doc_id)
    return ok(KnowledgeDocInfo.model_validate(doc))


@router.get("/documents/{doc_id}/chunks")
def get_document_chunks(
    doc_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """文档切片列表（分页，查看切片内容）。"""
    chunks, total = KnowledgeService.list_chunks(db, doc_id, page, page_size)
    return ok(
        {
            "list": [ChunkInfo.model_validate(c) for c in chunks],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """删除文档（同步清理向量库和切片）。"""
    KnowledgeService.delete_document(db, doc_id)
    return ok(message="文档已删除")


@router.get("/stats")
def stats(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    """知识库统计。"""
    return ok(KnowledgeStats(**KnowledgeService.stats(db)))
