# -*- coding: utf-8 -*-
"""会话管理 + 权限控制测试。"""


def test_create_and_list_conversations(client, user_token):
    """用户能创建会话并列出自己的会话。"""
    headers = {"Authorization": f"Bearer {user_token}"}
    r = client.post("/api/conversations", json={"title": "我的会话"}, headers=headers)
    assert r.json()["code"] == 0
    conv_id = r.json()["data"]["id"]

    r = client.get("/api/conversations", headers=headers)
    assert r.json()["code"] == 0
    assert r.json()["data"]["total"] >= 1
    assert r.json()["data"]["list"][0]["id"] == conv_id


def test_conversation_isolation(client, user_token):
    """用户A不能访问用户B的会话（防越权）。"""
    headers_a = {"Authorization": f"Bearer {user_token}"}

    # 用户B（独立注册）
    client.post("/api/auth/register", json={"username": "other_user", "password": "test123"})
    r = client.post("/api/auth/login", json={"username": "other_user", "password": "test123"})
    headers_b = {"Authorization": f"Bearer {r.json()['data']['access_token']}"}

    # B 创建会话
    r = client.post("/api/conversations", json={"title": "B的会话"}, headers=headers_b)
    conv_id_b = r.json()["data"]["id"]

    # A 尝试读取/改名/删除 B 的会话 → 全部被拒（403）
    r = client.get(f"/api/conversations/{conv_id_b}/messages", headers=headers_a)
    assert r.json()["code"] == 4007  # OWNER_MISMATCH

    r = client.patch(f"/api/conversations/{conv_id_b}", json={"title": "篡改"}, headers=headers_a)
    assert r.json()["code"] == 4007

    r = client.delete(f"/api/conversations/{conv_id_b}", headers=headers_a)
    assert r.json()["code"] == 4007

    # 确认 B 的会话还在
    r = client.get("/api/conversations", headers=headers_b)
    assert any(c["id"] == conv_id_b for c in r.json()["data"]["list"])


def test_admin_only_knowledge_api(client, user_token, admin_token):
    """知识库接口：普通用户 403，管理员 200。"""
    user_headers = {"Authorization": f"Bearer {user_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    r = client.get("/api/knowledge/stats", headers=user_headers)
    assert r.json()["code"] == 4005  # FORBIDDEN

    r = client.get("/api/knowledge/stats", headers=admin_headers)
    assert r.json()["code"] == 0


def test_unauthorized_access(client):
    """无 token 访问受保护接口 → 401。"""
    r = client.get("/api/conversations")
    assert r.status_code == 401
