# -*- coding: utf-8 -*-
"""认证相关测试。"""
import pytest


def test_register_success(client):
    """注册成功。"""
    r = client.post(
        "/api/auth/register",
        json={"username": "register_user", "password": "pass123", "nickname": "注册用户"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["code"] == 0
    assert data["data"]["username"] == "register_user"
    assert data["data"]["role"] == "user"
    # 绝不返回密码哈希
    assert "password" not in str(data["data"])


def test_register_duplicate_username(client):
    """重复用户名注册失败。"""
    client.post("/api/auth/register", json={"username": "dup_user", "password": "pass123"})
    r = client.post("/api/auth/register", json={"username": "dup_user", "password": "pass123"})
    assert r.json()["code"] == 4001  # USERNAME_EXISTS


def test_register_short_password(client):
    """密码过短校验失败。"""
    r = client.post("/api/auth/register", json={"username": "short_pwd", "password": "123"})
    assert r.status_code == 422


def test_login_success_admin(client):
    """管理员默认账号登录成功。"""
    r = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
    assert r.json()["code"] == 0
    data = r.json()["data"]
    assert data["access_token"]
    assert data["user"]["role"] == "admin"


def test_login_wrong_password(client):
    """错误密码登录失败。"""
    r = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.json()["code"] == 4002  # INVALID_CREDENTIALS


def test_change_password(client):
    """修改密码：旧密码正确则成功，随后用新密码可登录。"""
    # 注册用户
    client.post("/api/auth/register", json={"username": "pwd_user", "password": "old123"})
    r = client.post("/api/auth/login", json={"username": "pwd_user", "password": "old123"})
    token = r.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 修改密码
    r = client.post(
        "/api/auth/change-password",
        json={"old_password": "old123", "new_password": "new123"},
        headers=headers,
    )
    assert r.json()["code"] == 0

    # 旧密码不能登录，新密码可以
    r = client.post("/api/auth/login", json={"username": "pwd_user", "password": "old123"})
    assert r.json()["code"] == 4002
    r = client.post("/api/auth/login", json={"username": "pwd_user", "password": "new123"})
    assert r.json()["code"] == 0


def test_change_password_wrong_old(client):
    """修改密码：旧密码错误则失败。"""
    client.post("/api/auth/register", json={"username": "pwd_user2", "password": "old123"})
    r = client.post("/api/auth/login", json={"username": "pwd_user2", "password": "old123"})
    headers = {"Authorization": f"Bearer {r.json()['data']['access_token']}"}
    r = client.post(
        "/api/auth/change-password",
        json={"old_password": "wrong", "new_password": "new123"},
        headers=headers,
    )
    assert r.json()["code"] == 4004  # OLD_PASSWORD_WRONG
