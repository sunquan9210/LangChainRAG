# -*- coding: utf-8 -*-
"""
知识库服务：文档上传校验、元数据管理、统计。

大白话解释：
- 这是知识库的"前台接待"：收文件、校验文件合不合格、记录文件信息。
- 真正把文件变成 AI 知识的是 ingest_service（后台加工车间）。
"""
import os
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessError, ErrorCodes
from app.repositories.knowledge_repo import ChunkRepository, KnowledgeDocRepository
from app.utils.helpers import get_file_type, random_filename

# 文件大小上限（字节）
MAX_UPLOAD_SIZE = settings.max_upload_size_mb * 1024 * 1024


class KnowledgeService:
    """知识库业务逻辑。"""

    @staticmethod
    def _validate_and_save(file) -> tuple[str, str, int, str]:
        """校验上传文件并保存到磁盘，返回 (原始文件名, 文件类型, 大小, 存储路径)。"""
        filename = file.filename or ""
        file_type = get_file_type(filename)
        if file_type is None:
            raise BusinessError(
                "不支持的文件类型，仅支持 PDF / Word / TXT / Markdown",
                ErrorCodes.FILE_TYPE_UNSUPPORTED,
            )

        # 读取文件内容（限制大小）
        content = file.file.read(MAX_UPLOAD_SIZE + 1)
        size = len(content)
        if size > MAX_UPLOAD_SIZE:
            raise BusinessError(
                f"文件超过大小限制（最大 {settings.max_upload_size_mb}MB）",
                ErrorCodes.FILE_TOO_LARGE,
            )
        if size == 0:
            raise BusinessError("文件内容为空", ErrorCodes.FILE_TYPE_UNSUPPORTED)

        # 校验文件真实类型（防改名伪装：如把 exe 改名成 pdf）
        from app.utils.helpers import verify_file_signature

        if not verify_file_signature(content, file_type):
            raise BusinessError(
                "文件内容与扩展名不符，疑似伪装文件，已拒绝",
                ErrorCodes.FILE_TYPE_UNSUPPORTED,
            )

        # 保存到磁盘（随机文件名防冲突/穿越）
        os.makedirs(settings.abs_upload_dir, exist_ok=True)
        storage_name = random_filename(filename)
        storage_path = str(Path(settings.abs_upload_dir) / storage_name)
        with open(storage_path, "wb") as f:
            f.write(content)

        return filename, file_type, size, storage_path

    @staticmethod
    def upload_document(db: Session, file) -> dict:
        """上传文档：保存文件 + 记录元数据，返回 (文档对象, 是否需后台处理)。"""
        filename, file_type, size, storage_path = KnowledgeService._validate_and_save(file)
        doc = KnowledgeDocRepository.create(
            db,
            filename=filename,
            file_type=file_type,
            file_size=size,
            storage_path=storage_path,
            status="uploading",
        )
        return doc

    @staticmethod
    def delete_document(db: Session, doc_id: int) -> None:
        """删除文档：清磁盘文件、清向量库、清数据库记录。"""
        doc = KnowledgeDocRepository.get_by_id(db, doc_id)
        if doc is None:
            raise BusinessError("文档不存在", ErrorCodes.NOT_FOUND, 404)

        # 删除磁盘文件（尽力而为，失败不阻塞）
        try:
            if os.path.exists(doc.storage_path):
                os.remove(doc.storage_path)
        except OSError:
            pass

        # 删除向量库数据 + 刷新 BM25 索引
        from app.services.ingest_service import delete_document_data

        delete_document_data(doc_id)

        # 删除数据库记录（级联删除切片）
        KnowledgeDocRepository.delete(db, doc)

    @staticmethod
    def list_documents(db: Session, page: int, page_size: int, status: str | None, keyword: str | None):
        """文档列表（分页 + 筛选）。"""
        return KnowledgeDocRepository.list_docs(db, page, page_size, status, keyword)

    @staticmethod
    def get_document(db: Session, doc_id: int):
        """文档详情。"""
        doc = KnowledgeDocRepository.get_by_id(db, doc_id)
        if doc is None:
            raise BusinessError("文档不存在", ErrorCodes.NOT_FOUND, 404)
        return doc

    @staticmethod
    def list_chunks(db: Session, doc_id: int, page: int, page_size: int):
        """文档切片列表（分页）。"""
        return ChunkRepository.list_by_doc(db, doc_id, page, page_size)

    @staticmethod
    def stats(db: Session) -> dict:
        """知识库统计。"""
        stats = KnowledgeDocRepository.stats(db)
        # 补充向量数量
        try:
            from app.vector.chroma_store import ChromaStore

            stats["vector_count"] = ChromaStore.count()
        except Exception:
            stats["vector_count"] = 0
        return stats
