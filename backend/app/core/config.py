# -*- coding: utf-8 -*-
"""
配置模块：从 .env 文件读取全部配置（pydantic-settings）。

大白话解释：
- 这个文件是"项目的总开关"，所有可调参数（API密钥、数据库路径、检索参数等）都在这里集中管理。
- 好处：改参数不用改代码，只改 .env 文件即可；敏感信息（API密钥）不进代码库。
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录 = backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """全部配置项。字段默认值会被 .env 文件覆盖。"""

    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_file_encoding="utf-8", extra="ignore")

    # ===== 系统 =====
    environment: str = "development"
    port: int = 8000

    # ===== 数据路径 =====
    database_url: str = "sqlite:///./data/app.db"
    chroma_dir: str = "./data/chroma_db"
    upload_dir: str = "./data/uploads"

    # ===== 认证 =====
    jwt_secret_key: str = "please-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 小时

    # ===== DeepSeek =====
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    deepseek_max_tokens: int = 2048
    history_token_budget: int = 2000

    # ===== 智谱 Zhipu（向量化 embedding）=====
    # DeepSeek 官方不提供向量化，改用智谱的 embedding-2 模型
    zhipu_api_key: str = ""
    zhipu_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    embedding_model: str = "embedding-2"
    rerank_model: str = "rerank"
    rerank_enabled: bool = False

    # ===== 检索 =====
    top_k: int = 8
    rerank_candidate_k: int = 20

    # ===== 分块 =====
    chunk_size: int = 500
    chunk_overlap: int = 100

    # ===== 上传 =====
    max_upload_size_mb: int = 20

    # ===== 种子管理员 =====
    admin_username: str = "admin"
    admin_password: str = "123456"

    # ===== 派生路径（相对路径转绝对，保证从任意目录启动都正确）=====
    @property
    def abs_chroma_dir(self) -> str:
        """Chroma 向量库绝对路径。"""
        return str((BASE_DIR / self.chroma_dir).resolve())

    @property
    def abs_upload_dir(self) -> str:
        """上传目录绝对路径。"""
        return str((BASE_DIR / self.upload_dir).resolve())


@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例（带缓存，避免反复读文件）。"""
    return Settings()


# 模块级单例，供全项目直接引用
settings = get_settings()
