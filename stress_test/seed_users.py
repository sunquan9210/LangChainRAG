# -*- coding: utf-8 -*-
"""
预创建压测用户脚本。

大白话解释：
- 压测时如果让 100 个用户同时注册，注册本身的写库操作会干扰并发读数。
- 所以这里提前把 100 个测试用户创建好，压测时只做"登录 + 问答"，读数更干净。
- 每个用户预创建 1 个会话、放入几条历史消息，让"历史加载"任务也有数据可读。
"""
import os
import sys
import time
from pathlib import Path

# 把项目根目录加入搜索路径，便于导入后端模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import requests  # noqa: E402

# ===== 配置 =====
BASE_URL = os.environ.get("STRESS_BASE_URL", "http://localhost:8000/api")
USER_COUNT = int(os.environ.get("STRESS_USER_COUNT", "100"))
USER_PASSWORD = "test123"
START_USER_INDEX = 1

# 测试知识库中的问题（压测时随机问这些）
QUESTIONS = [
    "手机支持快充吗？",
    "电池续航怎么样？",
    "手机防水吗？",
    "屏幕参数是什么？",
    "支持无线充电吗？",
]


def seed_admin_token() -> str:
    """获取管理员 token（用于创建用户）。"""
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": "admin", "password": "123456"}, timeout=10)
    resp.raise_for_status()
    return resp.json()["data"]["access_token"]


def ensure_user(admin_token: str, username: str) -> bool:
    """确保用户存在。已存在返回 False，新创建返回 True。"""
    headers = {"Authorization": f"Bearer {admin_token}"}
    # 尝试登录（用户可能已存在）
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": USER_PASSWORD}, timeout=10)
    if resp.json().get("code") == 0:
        return False  # 已存在
    # 不存在则注册
    resp = requests.post(
        f"{BASE_URL}/auth/register",
        json={"username": username, "password": USER_PASSWORD, "nickname": f"压测用户{username}"},
        timeout=10,
    )
    return resp.json().get("code") == 0


def seed_user_data(user_token: str) -> None:
    """为用户预创建会话 + 历史消息。"""
    headers = {"Authorization": f"Bearer {user_token}"}
    # 已有会话就不重复建
    resp = requests.get(f"{BASE_URL}/conversations", headers=headers, timeout=10)
    if resp.json()["data"]["total"] > 0:
        return
    # 创建 1 个会话
    resp = requests.post(f"{BASE_URL}/conversations", json={"title": "压测会话"}, headers=headers, timeout=10)
    conv_id = resp.json()["data"]["id"]
    # 预放几条历史消息（模拟真实对话历史，供"历史加载"任务读取）
    for q in QUESTIONS[:2]:
        requests.post(
            f"{BASE_URL}/messages/stream",
            json={"conversation_id": conv_id, "content": q},
            headers=headers,
            timeout=30,
            stream=True,
        )


def main() -> None:
    print(f"目标地址: {BASE_URL}")
    print(f"准备创建 {USER_COUNT} 个用户...")
    admin_token = seed_admin_token()
    print("✅ 管理员登录成功")

    created = 0
    existing = 0
    start = time.time()
    for i in range(START_USER_INDEX, START_USER_INDEX + USER_COUNT):
        username = f"user_{i:03d}"
        is_new = ensure_user(admin_token, username)
        if is_new:
            created += 1
        else:
            existing += 1

        # 为新用户预建会话数据
        if is_new:
            resp = requests.post(
                f"{BASE_URL}/auth/login", json={"username": username, "password": USER_PASSWORD}, timeout=10
            )
            token = resp.json()["data"]["access_token"]
            try:
                seed_user_data(token)
            except Exception as e:
                print(f"  用户 {username} 数据预建失败: {e}")

        if (i - START_USER_INDEX + 1) % 20 == 0:
            print(f"  进度: {i - START_USER_INDEX + 1}/{USER_COUNT}")

    print(f"\n完成! 新创建: {created}, 已存在: {existing}, 耗时: {time.time() - start:.1f}s")
    print("现在可以启动 Locust 压测了。")


if __name__ == "__main__":
    main()
