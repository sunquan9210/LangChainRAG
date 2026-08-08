# -*- coding: utf-8 -*-
"""
后台任务：文档入库（异步执行，不阻塞 API 响应）。

大白话解释：
- 文档处理要调外部向量化接口，可能花几十秒。
- 如果同步等它处理完再返回，用户会一直转圈。
- 所以用 asyncio.create_task 把处理丢到后台跑，接口立刻返回"处理中"状态，
  前端轮询文档状态，处理完就显示"已完成"。
"""
import asyncio
import logging

logger = logging.getLogger(__name__)


def run_ingest_in_background(doc_id: int) -> None:
    """在后台线程池异步处理文档（避免阻塞事件循环）。"""
    from app.services.ingest_service import process_document

    # 用默认执行器跑阻塞的文档处理（Chroma/embedding 都是阻塞 IO）
    loop = asyncio.get_event_loop()

    def _worker() -> None:
        try:
            process_document(doc_id)
        except Exception:
            logger.exception(f"后台入库任务异常: doc_id={doc_id}")

    # 拿到事件循环时安排后台任务；拿不到则直接起线程
    try:
        loop.run_in_executor(None, _worker)
    except RuntimeError:
        import threading

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
