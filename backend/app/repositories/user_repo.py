# -*- coding: utf-8 -*-
"""
用户数据访问层：所有对 users 表的数据库操作都集中在这里。

大白话解释：
- "仓储模式"：把"怎么查数据库"的细节收进一个文件，业务代码只调用方法
  （比如 user_repo.get_by_username(db, "张三")），不关心 SQL 怎么写。
- 好处：改数据库操作只改这个文件，别的文件不受影响；也方便测试时替换。
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """用户表操作。"""

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> User | None:
        """按主键查用户。"""
        return db.get(User, user_id)

    @staticmethod
    def get_by_username(db: Session, username: str) -> User | None:
        """按用户名查用户（登录/查重用）。"""
        return db.scalar(select(User).where(User.username == username))

    @staticmethod
    def create(
        db: Session,
        username: str,
        password_hash: str,
        role: str = "user",
        nickname: str | None = None,
    ) -> User:
        """新建用户并提交。"""
        user = User(username=username, password_hash=password_hash, role=role, nickname=nickname)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update(db: Session, user: User, **fields) -> User:
        """按字段更新用户（如改昵称、改密码、记录登录时间）。"""
        for key, value in fields.items():
            if value is not None:
                setattr(user, key, value)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def list_users(db: Session, page: int = 1, page_size: int = 20, keyword: str | None = None):
        """用户列表（管理页用，分页 + 可选按用户名搜索）。"""
        query = select(User)
        if keyword:
            query = query.where(User.username.like(f"%{keyword}%"))
        total = len(db.scalars(query).all())
        users = db.scalars(
            query.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return users, total
