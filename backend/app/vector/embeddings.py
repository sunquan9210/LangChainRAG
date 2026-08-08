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
import random

from langchain_openai import OpenAIEmbeddings

from app.core.config import settings

# mock 模式下向量维度（与真实 bge-m3/embedding-2 一致，保证 Chroma 检索不报维度错）
MOCK_EMBED_DIM = 1024


def _mock_vector(text: str) -> list[float]:
    """生成一个伪随机向量（mock 模式用，不调外部 API）。

    用文本的 hash 做种子，保证"同一段文本总是得到同一个向量"，
    让相似度检索路径照常走通（虽然语义不真实，但链路被完整压测）。
    """
    seed = abs(hash(text)) % (10**8)
    rng = random.Random(seed)
    vec = [rng.uniform(-1, 1) for _ in range(MOCK_EMBED_DIM)]
    # 归一化，避免 Chroma 余弦距离计算异常
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


@lru_cache
def get_embeddings() -> OpenAIEmbeddings:
    """获取（缓存的）embedding 实例。

    用缓存保证全系统只有一个实例，且入库/查询用同一个对象，维度一致。
    """
    if settings.mock_external_api:
        # mock 模式：不返回 OpenAIEmbeddings（避免误调用），embed_texts/embed_query 会直接走 mock 分支
        return None  # type: ignore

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
    - mock 模式直接本地生成伪向量，不调用外部 API。
    """
    if settings.mock_external_api:
        return [_mock_vector(t) for t in texts]

    embeddings = get_embeddings()
    results: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vectors = embeddings.embed_documents(batch)
        results.extend(vectors)
    return results


def embed_query(text: str) -> list[float]:
    """把用户的问题向量化（检索用）。mock 模式直接本地生成伪向量。"""
    if settings.mock_external_api:
        return _mock_vector(text)
    embeddings = get_embeddings()
    return embeddings.embed_query(text)
