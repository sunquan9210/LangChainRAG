# -*- coding: utf-8 -*-
"""FastAPI 应用入口：装配中间件、异常处理、路由。"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.core.database import create_tables
from app.core.exceptions import register_exception_handlers
from app.routers import auth, conversations, knowledge, messages, users

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化（安全自检 + 建表 + 种子管理员 + 向量环境）。"""
    # 安全自检：JWT 密钥过弱/占位符时拒绝启动
    from app.core.config import settings

    settings.validate_secure_config()

    create_tables()
    from app.core.database import SessionLocal
    from app.services.auth_service import AuthService

    db = SessionLocal()
    try:
        AuthService.seed_admin(db)
    finally:
        db.close()

    # 初始化向量库目录 + BM25 索引（Chroma/目录不存在则自动创建）
    try:
        from app.services.ingest_service import init_chroma_and_index

        init_chroma_and_index()
    except Exception:
        logger.exception("向量环境初始化失败（问答功能暂不可用）")

    yield


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例。"""
    from app.core.config import settings  # noqa: F401  在函数内导入，避免循环依赖

    app = FastAPI(
        title="电商知识库问答系统 API",
        description="基于 LangChain 的 RAG 企业级知识库问答系统后端",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS：允许的来源白名单（从配置读取，避免 "*" + credentials 的非法组合）
    allowed_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # GZip 压缩 JSON 响应（SSE 流式接口会绕过此中间件）
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # ===== 请求日志（开发诊断用）=====
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """记录每个请求的方法、路径、状态码、耗时，便于排查问题。"""
        import time

        start = time.perf_counter()
        try:
            response = await call_next(request)
            duration = (time.perf_counter() - start) * 1000
            logger.info(
                "%s %s -> %s (%.0fms)",
                request.method,
                request.url.path,
                response.status_code,
                duration,
            )
            return response
        except Exception as exc:
            duration = (time.perf_counter() - start) * 1000
            logger.error("%s %s -> ERROR (%.0fms): %s", request.method, request.url.path, duration, exc)
            raise

    # 统一异常处理
    register_exception_handlers(app)

    # 注册路由
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(conversations.router)
    app.include_router(messages.router)
    app.include_router(knowledge.router)

    @app.get("/api/health")
    def health():
        """健康检查接口（部署探活用）。"""
        return {"status": "ok"}

    return app


app = create_app()
