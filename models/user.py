#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户模型 - User
支持角色: candidate / hr
用于Phase 4.1 用户体系与HR登录入口
"""

from .base_model import BaseModel, db


class User(BaseModel):
    """用户模型（认证与角色隔离）"""

    __tablename__ = 'users'

    username = db.Column(db.String(100), unique=True, nullable=False, index=True, comment='用户名')
    password_hash = db.Column(db.String(255), nullable=False, comment='密码哈希(明文禁止存储)')
    role = db.Column(db.String(20), nullable=False, default='candidate', comment='角色: candidate/hr')

    # 角色常量
    ROLE_CANDIDATE = 'candidate'
    ROLE_HR = 'hr'

    def to_dict(self):
        """转换为字典（不返回密码哈希）"""
        result = super().to_dict()
        result.pop('password_hash', None)
        return result

    def to_public_dict(self):
        """返回对外公开信息"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    @classmethod
    def get_by_username(cls, username):
        """根据用户名查询用户"""
        return cls.query.filter_by(username=username).first()

    @classmethod
    def get_by_id(cls, user_id):
        """根据ID查询用户"""
        return cls.query.get(user_id)

    @classmethod
    def get_by_role(cls, role):
        """根据角色查询用户列表"""
        return cls.query.filter_by(role=role).all()

    def is_hr(self):
        """是否为HR角色"""
        return self.role == self.ROLE_HR

    def is_candidate(self):
        """是否为Candidate角色"""
        return self.role == self.ROLE_CANDIDATE
