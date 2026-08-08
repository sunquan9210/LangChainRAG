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
    # CORS 允许的来源白名单（逗号分隔）。开发默认允许前端 dev server。
    # 注意：不能与 allow_credentials=True 同时使用 "*"，浏览器规范禁止该组合。
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Mock 外部 API 模式：为 true 时不调用 DeepSeek/智谱，用本地假数据。
    # 用途：压力测试（零成本、不被 API 限流干扰）+ 离线演示（不消耗 API 额度）。
    mock_external_api: bool = False
    # 是否启用登录/注册 IP 限流。压力测试时建议设为 false（否则同 IP 限流会干扰并发）。
    rate_limit_enabled: bool = True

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

    def validate_secure_config(self) -> None:
        """启动自检：检测是否仍在使用默认/弱配置，若是则拒绝启动。

        大白话解释：
        - 如果 .env 漏配 JWT 密钥，系统会悄悄用公开的默认值运行，
          任何人都能伪造管理员令牌。这里在启动时强制检查，逼着配置到位。
        - 注意：管理员密码 admin/123456 是项目明确需求，只打印提醒不拦截启动。
        - 注意：测试环境（TESTING=1）跳过此校验，纯逻辑测试不真正调用外部 API。
        """
        import os

        if os.environ.get("TESTING") == "1":
            return

        # JWT 密钥：检测是否还是公开默认值/为空/过短
        weak_jwt_values = {"", "please-change-me", "please-change-me-to-a-long-random-secret-key", "your-secret-key", "secret", "changeme"}
        if self.jwt_secret_key in weak_jwt_values or len(self.jwt_secret_key) < 32:
            raise RuntimeError(
                "安全配置错误：JWT_SECRET_KEY 仍在使用默认值或长度不足 32 字符，容易被伪造令牌。\n"
                "请在 backend/.env 中设置一个足够长的随机密钥。生成方法：\n"
                "  python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        # 管理员密码：项目需求固定为 admin/123456，仅打印安全提醒（不拦截启动）
        if self.admin_password == "123456":
            import logging

            logging.getLogger(__name__).warning(
                "安全提醒：管理员仍在使用默认密码 123456。"
                "（项目需求固定此密码；若部署到公网，请在 .env 中修改 ADMIN_PASSWORD）"
            )
        # API 密钥：检测是否还是占位符
        for key_name, key_value in (
            ("DEEPSEEK_API_KEY", self.deepseek_api_key),
            ("ZHIPU_API_KEY", self.zhipu_api_key),
        ):
            if key_value and key_value.startswith("sk-your"):
                raise RuntimeError(
                    f"安全配置错误：{key_name} 仍是占位符，请填入真实 API 密钥。"
                )


@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例（带缓存，避免反复读文件）。"""
    return Settings()


# 模块级单例，供全项目直接引用
settings = get_settings()
