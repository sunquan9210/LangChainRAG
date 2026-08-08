# -*- coding: utf-8 -*-
"""
数据库模块：SQLite 连接池 + WAL 写并发优化。

大白话解释：
- SQLite 是一个"单文件数据库"，默认同一时刻只允许一个人写。聊天系统多人同时在用，
  这个"只能一个人写"的限制会导致卡顿。
- 通过 WAL（预写日志）+ busy_timeout（排队等待）可以让多人读写不互相卡住，
  这是"企业级优化"里很重要的一项。
- 连接池 = 预先开好几条"数据库连接通道"，用时直接取，用完归还，避免频繁开关。
"""
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""


# 确保 SQLite 数据库所在目录存在
def _ensure_db_dir() -> None:
    db_path = settings.database_url.replace("sqlite:///", "")
    if db_path and db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)


_ensure_db_dir()

# SQLAlchemy 连接参数
# pool_size / max_overflow：连接池大小；pool_pre_ping：取连接前先"试连通"，防连接失效
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False, "timeout": 30},
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """每次新建 SQLite 连接时执行 WAL 等性能优化配置。"""
    # 检查是否是 SQLite（避免影响未来换数据库）
    if settings.database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        # WAL：允许读和写同时进行（默认会互斥锁）
        cursor.execute("PRAGMA journal_mode=WAL")
        # busy_timeout：遇到写锁时排队等待 5 秒而不是直接报错
        cursor.execute("PRAGMA busy_timeout=5000")
        # synchronous=NORMAL：WAL 模式下兼顾安全与性能
        cursor.execute("PRAGMA synchronous=NORMAL")
        # 外键约束开启（保证删除文档时级联一致）
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# 会话工厂：每次请求从这里获取一个数据库会话
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI 依赖：每个请求一个独立数据库会话，用完自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """建表：按 ORM 模型定义创建全部数据表（开发阶段用，生产建议迁移工具）。"""
    from app import models  # noqa: F401  确保模型已注册

    Base.metadata.create_all(bind=engine)
