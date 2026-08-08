# -*- coding: utf-8 -*-
"""
Locust 压测脚本：模拟 100 用户并发使用问答系统。

大白话解释：
- Locust 是 Python 写的一款压力测试工具：它模拟一批"虚拟用户"，
  每个用户按真实操作（登录、提问、翻历史）循环访问系统。
- 本脚本定义了两类虚拟用户：
  1. RagUser（普通问答用户，权重高）—— 模拟真实用户问答行为
  2. AdminUser（管理员）—— 模拟管理员查询知识库
- 核心压测点：SSE 流式问答接口（POST /api/messages/stream），
  记录"首 token 到达时间"（TTFB）和"流式是否正常完成"。

启动方式：
    locust -f stress_test/locustfile.py
然后浏览器打开 http://localhost:8089 配置并发数和 Host。
"""
import json
import random
import time

from locust import HttpUser, between, task

# 压测问题池（来自测试知识库，mock 模式也能检索到）
QUESTIONS = [
    "手机支持快充吗？",
    "电池续航怎么样？",
    "手机防水吗？",
    "屏幕参数是什么？",
    "支持无线充电吗？",
]

# 会话 ID 池：每个用户在 on_start 时从自己的会话里挑一个用
# （真实用户通常在一个会话里连续提问）


class RagUser(HttpUser):
    """普通问答用户：登录后循环执行问答/翻历史/新建会话。"""

    # 每个任务之间的思考时间（1~3 秒，模拟真人打字/思考间隔）
    wait_time = between(1, 3)

    def on_start(self):
        """每个虚拟用户开始时：登录拿 token，准备会话。"""
        # 从预设的压测用户里选一个（user_001 ~ user_100）
        user_num = random.randint(1, 100)
        self.username = f"user_{user_num:03d}"
        self.password = "test123"

        resp = self.client.post(
            "/api/auth/login",
            json={"username": self.username, "password": self.password},
        )
        data = resp.json()
        if data.get("code") != 0:
            # 登录失败：可能是用户没预建，标记用户失败并停止任务
            self.token = None
            resp.failure(f"登录失败: {data.get('message')}")
            self.stop()
            return
        self.token = data["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

        # 拉取自己的会话列表，选一个会话用
        conv_resp = self.client.get("/api/conversations", headers=self.headers)
        convs = conv_resp.json()["data"]["list"]
        if convs:
            self.conv_id = random.choice(convs)["id"]
        else:
            # 没有会话就新建一个
            new_resp = self.client.post(
                "/api/conversations", json={"title": "压测会话"}, headers=self.headers
            )
            self.conv_id = new_resp.json()["data"]["id"]

    # ===== 任务 1：流式问答（核心，权重 7）=====
    @task(7)
    def ask_question(self):
        """发送问题，走 SSE 流式接收回答，记录首 token 延迟和完成情况。"""
        if self.token is None:
            return
        question = random.choice(QUESTIONS)
        start = time.time()
        first_token_time = None
        token_count = 0

        with self.client.post(
            "/api/messages/stream",
            json={"conversation_id": self.conv_id, "content": question},
            headers=self.headers,
            stream=True,
            catch_response=True,
            name="/api/messages/stream (问答)",
        ) as resp:
            try:
                for line in resp.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data:"):
                        continue
                    event = json.loads(line[5:].strip())
                    if event["type"] == "token":
                        if first_token_time is None:
                            # 记录首 token 到达时间（TTFB）
                            first_token_time = time.time() - start
                        token_count += 1
                    elif event["type"] == "error":
                        resp.failure(f"服务端返回错误: {event.get('message')}")
                        return
            except Exception as e:
                resp.failure(f"流式中断: {e}")
                return

        # 统计：首 token 延迟、总 token 数（用环境变量传给主进程报表）
        self.environment.events.request.fire(
            request_type="TTFB",
            name="首token延迟",
            response_time=(first_token_time or 0) * 1000,
            response_length=token_count,
            exception=None if first_token_time is not None else Exception("无token输出"),
        )

    # ===== 任务 2：查看会话历史（权重 3）=====
    @task(3)
    def view_history(self):
        """加载某个会话的历史消息（模拟用户翻看之前的对话）。"""
        if self.token is None:
            return
        self.client.get(
            f"/api/conversations/{self.conv_id}/messages",
            params={"page_size": 50},
            headers=self.headers,
            name="/api/conversations/{id}/messages (历史)",
        )

    # ===== 任务 3：会话列表（权重 2）=====
    @task(2)
    def list_conversations(self):
        """查看自己的会话列表（模拟用户点开左侧栏）。"""
        if self.token is None:
            return
        self.client.get("/api/conversations", headers=self.headers)

    # ===== 任务 4：新建会话（权重 1）=====
    @task(1)
    def create_conversation(self):
        """新建会话（模拟用户点"新建会话"按钮）。"""
        if self.token is None:
            return
        resp = self.client.post(
            "/api/conversations", json={"title": "新会话"}, headers=self.headers
        )
        if resp.json().get("code") == 0:
            self.conv_id = resp.json()["data"]["id"]


class AdminUser(HttpUser):
    """管理员用户：查询知识库统计和文档列表。"""

    # 管理员操作频率低，思考时间更长
    wait_time = between(3, 6)

    def on_start(self):
        """管理员登录。"""
        resp = self.client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "123456"},
        )
        data = resp.json()
        if data.get("code") != 0:
            self.token = None
            resp.failure(f"管理员登录失败: {data.get('message')}")
            self.stop()
            return
        self.token = data["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(1)
    def knowledge_stats(self):
        """查看知识库统计。"""
        if self.token is None:
            return
        self.client.get("/api/knowledge/stats", headers=self.headers)

    @task(1)
    def knowledge_docs(self):
        """查看知识库文档列表。"""
        if self.token is None:
            return
        self.client.get("/api/knowledge/documents", headers=self.headers)
