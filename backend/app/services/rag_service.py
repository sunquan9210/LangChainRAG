# -*- coding: utf-8 -*-
"""
RAG 服务：检索 → 组装 → 流式生成 → 引用溯源 → 落库。本系统的核心。

大白话解释（RAG 是什么）：
- RAG = 检索增强生成。大模型本身不懂你的商品知识，但它会"翻资料"。
- 流程：用户提问 → 去知识库翻出最相关的几段资料 → 把"资料+问题+历史"打包给大模型 →
  大模型照着资料回答，并标注引用来源。这样回答既准确又有依据。
"""
import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import BusinessError, ErrorCodes
from app.repositories.conversation_repo import MessageRepository
from app.repositories.knowledge_repo import ChunkRepository
from app.services.conversation_service import ConversationService
from app.utils.citations import build_context_block, clean_answer, parse_citations
from app.vector.hybrid import hybrid_search

logger = logging.getLogger(__name__)

# ===== System 提示词 =====
SYSTEM_PROMPT = """你是某电商平台的商品知识库智能客服。你的职责是依据平台提供的商品资料，回答用户关于商品的疑问。

## 回答规则
1. 只能依据【参考资料】中的内容回答；资料里没有的信息，明确告知"知识库中暂无相关资料"，并建议用户联系人工客服。
2. 回答要结论先行、简洁准确，优先直接给出用户想要的答案（如参数、规格、支持与否）。
3. 当你的回答引用了某段参考资料时，在该句末尾用 [编号] 标注，编号对应参考资料编号（从[1]开始）。
4. 同一句话可标注多个引用，如"支持65W快充[1]，也支持无线充电[2]"。
5. 不要编造资料中不存在的参数或功能。
6. 回答使用简体中文，条理清晰，可适当使用列表。"""


class MockLLM:
    """模拟大模型：压测/离线演示用，不真正调用外部 API。

    大白话解释：
    - 真实环境里问答要调 DeepSeek，会花钱、会被限流。
    - Mock 模式用一个本地"假模型"替代：它不真懂语义，但会按真实模型的
      接口形状（astream 逐片段产出、回答带 [n] 引用标记）工作，
      这样压测时整条链路（检索→组装→SSE 流式→引用解析）被完整测到。
    - 外部 API 是压测的"干扰项"，mock 掉它才能专注测系统自身并发能力。
    """

    def __init__(self, delay_ms: int = 50):
        # 模拟每个 token 之间的微小延迟（模拟真实网络/生成耗时）
        self.delay_seconds = delay_ms / 1000

    async def astream(self, messages: list):
        """异步逐片段产出模拟回答（与 ChatOpenAI.astream 接口形状一致）。"""
        # 模拟回答：带引用标记，供引用解析链路复用
        mock_answer = (
            "根据知识库资料，该商品支持相关功能[1]。"
            "这是一条模拟回答，用于压力测试时验证系统自身的并发能力[2]。"
            "实际使用时将由大模型基于检索到的知识库内容生成真实回答。"
        )
        # 按 2-3 个字符切分，模拟流式逐字输出
        for i in range(0, len(mock_answer), 3):
            piece = mock_answer[i : i + 3]
            if self.delay_seconds > 0:
                await asyncio.sleep(self.delay_seconds)
            # 模拟 LangChain AIMessageChunk 结构
            yield type("Chunk", (), {"content": piece})()


class RagService:
    """RAG 问答编排。"""

    @staticmethod
    def _get_llm() -> ChatOpenAI:
        """获取对话模型实例。mock 模式返回本地假模型，否则返回 DeepSeek。

        大白话解释：
        - 压测/离线演示时（MOCK_EXTERNAL_API=true），不花钱调 DeepSeek，
          改用 MockLLM 假模型，专注测系统自身。
        - 正常模式返回 ChatOpenAI（DeepSeek），并校验 key 已配置。
        """
        if settings.mock_external_api:
            return MockLLM()

        if not settings.deepseek_api_key or settings.deepseek_api_key.startswith("sk-your"):
            raise BusinessError(
                "尚未配置 DEEPSEEK_API_KEY，请在 backend/.env 中填入 DeepSeek 的 API 密钥。"
                "注册地址：https://platform.deepseek.com",
                ErrorCodes.INVALID_CREDENTIALS,
                500,
            )
        return ChatOpenAI(
            model=settings.deepseek_model,
            base_url=settings.deepseek_base_url,
            api_key=settings.deepseek_api_key,
            temperature=0.3,               # 低温度：回答更稳定、少发挥
            max_tokens=settings.deepseek_max_tokens,
            streaming=True,
            timeout=60,
        )

    @staticmethod
    def _count_chars(text: str) -> int:
        """粗略估算字符数（用字符数近似 token 预算，够用且免额外依赖）。"""
        return len(text)

    @staticmethod
    def _build_messages(
        question: str,
        history: list,
        context_block: str,
    ) -> list:
        """组装发给大模型的消息列表。

        - SystemMessage：角色与规则（要求标注引用）
        - 历史消息：最近若干轮对话（Human/AI 交替）
        - HumanMessage：参考资料 + 当前问题
        """
        messages: list = [SystemMessage(content=SYSTEM_PROMPT)]

        # 注入历史消息（控制总长度，防止超限）
        history_budget = settings.history_token_budget
        used = 0
        for msg in history:
            role = getattr(msg, "role", None)
            content = getattr(msg, "content", "")
            cost = RagService._count_chars(content) + 50
            if used + cost > history_budget:
                break
            used += cost
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))

        # 参考资料 + 当前问题
        user_content = context_block + f"\n\n用户问题：{question}"
        messages.append(HumanMessage(content=user_content))
        return messages

    @staticmethod
    async def stream_chat(
        db,
        user_id: int,
        conversation_id: int,
        question: str,
        top_k: int | None = None,
    ) -> AsyncGenerator[dict, None]:
        """流式问答主流程，产出事件（token/citations/done/error）。

        调用方（SSE 路由）负责把它转成 text/event-stream 输出给浏览器。
        """
        # 1. 校验会话归属（防越权）
        ConversationService._get_owned(db, conversation_id, user_id)

        # 2. 加载历史消息（在当前问题入库前加载，避免重复）
        history = MessageRepository.load_recent_history(db, conversation_id, limit=20)

        # 3. 保存用户消息；若会话还是"新会话"，用首问生成标题
        MessageRepository.create(db, conversation_id, user_id, "user", question)
        ConversationService.update_title_from_first_question(db, conversation_id, question)

        # 4. 检索知识库（阻塞操作放线程池，避免卡住事件循环）
        loop = asyncio.get_event_loop()
        retrieved = await loop.run_in_executor(None, hybrid_search, question, top_k)

        if not retrieved:
            # 知识库没有相关资料
            answer = "抱歉，知识库中暂未找到与您的问题相关的商品资料。请换个问法，或联系人工客服咨询。"
            MessageRepository.create(db, conversation_id, user_id, "assistant", answer, citation_json="[]")
            yield {"type": "token", "content": answer}
            yield {"type": "citations", "citations": []}
            yield {"type": "done"}
            return

        # 4. 组装上下文
        context_block = build_context_block(retrieved)
        messages = RagService._build_messages(question, history, context_block)

        # 5. 流式生成
        llm = RagService._get_llm()
        full_answer = ""
        start_time = time.time()
        try:
            async for chunk in llm.astream(messages):
                # DeepSeek 流式返回：部分 chunk 可能没有 content（如思考过程元数据）
                delta = getattr(chunk, "content", "") or ""
                if delta:
                    full_answer += delta
                    yield {"type": "token", "content": delta}

            if not full_answer.strip():
                raise RuntimeError("模型未返回任何内容")

            # 6. 引用溯源：解析 [编号] → 关联片段
            clean = clean_answer(full_answer)
            citations = parse_citations(clean, retrieved)

            # 7. 落库（助手消息：正文保留 [编号] 标记 + 引用 JSON）
            #    用 json.dumps 保证存的是合法 JSON 字符串（不能用 str()，会生成单引号）
            MessageRepository.create(
                db,
                conversation_id,
                user_id,
                "assistant",
                clean,
                citation_json=json.dumps(citations, ensure_ascii=False) if citations else "[]",
                token_count=len(full_answer),
            )

            # 8. 返回引用和完成事件
            yield {"type": "citations", "citations": citations}
            yield {"type": "done", "elapsed_ms": int((time.time() - start_time) * 1000)}

        except Exception as e:
            logger.exception("RAG 生成失败")
            # 生成失败：落库标记失败（异常细节只记服务端日志，不返回给前端）
            MessageRepository.create(
                db,
                conversation_id,
                user_id,
                "assistant",
                "回答生成失败，请稍后重试",
                status="failed",
            )
            yield {"type": "error", "message": "回答生成失败，请稍后重试"}
