# -*- coding: utf-8 -*-
"""
Embedding 模型封装：调用智谱 Zhipu 的 embedding-2 中文向量化接口。

大白话解释：
- "向量化" = 把一段文字变成一串数字（向量）。意思相近的文字，数字越接近。
- DeepSeek 官方只提供"对话"，不提供"向量化"，所以要外接智谱的 embedding-2。
- 这个文件把向量化逻辑集中起来：入库切片和查询问题都用它，保证"同一套标准"，
  否则检索会错乱。
"""
from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


@lru_cache
def get_embeddings() -> OpenAIEmbeddings:
    """获取（缓存的）embedding 实例。

    用缓存保证全系统只有一个实例，且入库/查询用同一个对象，维度一致。
    """
    if not settings.zhipu_api_key or settings.zhipu_api_key == "sk-your-zhipu-api-key":
        raise RuntimeError(
            "尚未配置 ZHIPU_API_KEY，请在 backend/.env 中填入智谱的 API 密钥。"
            "注册地址：https://open.bigmodel.cn"
        )
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        base_url=settings.zhipu_base_url,
        api_key=settings.zhipu_api_key,
        check_embedding_ctx_length=False,  # 兼容接口必须关闭长度预检
    )


def embed_texts(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """批量把文本向量化（分批调用，减少 API 请求次数）。

    大白话解释：
    - 一份文档可能切成几百个切片，如果每片都调一次接口，太慢也太贵。
    - 这里一次传 32 片给接口，批量算好一起返回，又快又省。
    """
    embeddings = get_embeddings()
    results: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vectors = embeddings.embed_documents(batch)
        results.extend(vectors)
    return results


def embed_query(text: str) -> list[float]:
    """把用户的问题向量化（检索用）。"""
    embeddings = get_embeddings()
    return embeddings.embed_query(text)
