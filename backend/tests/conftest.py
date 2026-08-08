# -*- coding: utf-8 -*-
"""测试共用工具：独立的测试数据库（内存 SQLite）。"""
import os
import sys

# 关键：在导入应用前设置环境变量，让测试用独立的内存数据库
os.environ["DATABASE_URL"] = "sqlite:///./data/test_app.db"
os.environ["CHROMA_DIR"] = "./data/test_chroma"
# 测试用 JWT 密钥：足够长（≥32字符），通过安全自检
os.environ["JWT_SECRET_KEY"] = "test-secret-key-0123456789-abcdefghijklmnopqrstuvwxyz"
# 测试环境禁用安全自检（不校验 API key），因为纯逻辑测试不真正调用外部 API
os.environ["TESTING"] = "1"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine, SessionLocal
from app.main import app
from app.services.auth_service import AuthService


@pytest.fixture(scope="session")
def client():
    """创建测试客户端（自动建表、种 admin）。"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        AuthService.seed_admin(db)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_token(client):
    """管理员登录令牌。"""
    r = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
    return r.json()["data"]["access_token"]


@pytest.fixture()
def user_token(client):
    """注册并登录一个普通用户，返回其令牌。"""
    username = f"user_{id(client)}"  # 每次测试用不同用户名
    client.post("/api/auth/register", json={"username": username, "password": "test123"})
    r = client.post("/api/auth/login", json={"username": username, "password": "test123"})
    return r.json()["data"]["access_token"]
