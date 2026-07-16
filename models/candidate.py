#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
候选人模型
"""

from .base_model import BaseModel, db


class Candidate(BaseModel):
    """候选人模型"""

    __tablename__ = 'candidates'

    name = db.Column(db.String(100), nullable=False, comment='姓名')
    phone = db.Column(db.String(20), unique=True, nullable=True, comment='手机号')
    email = db.Column(db.String(100), unique=True, nullable=True, comment='邮箱')
    work_years = db.Column(db.Integer, default=0, comment='工作年限')
    skills = db.Column(db.Text, nullable=True, comment='技能列表(JSON)')
    education = db.Column(db.Text, nullable=True, comment='教育经历')
    projects = db.Column(db.Text, nullable=True, comment='项目经历(JSON)')
    resume_text = db.Column(db.Text, nullable=True, comment='原始简历文本')
    status = db.Column(db.String(50), default='pending', comment='状态')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True, comment='关联用户ID')

    scores = db.relationship('Score', backref='candidate', lazy='dynamic')
    interviews = db.relationship('Interview', backref='candidate', lazy='dynamic')

    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        result['scores'] = [score.to_dict() for score in self.scores.all()]
        result['interviews'] = [interview.to_dict() for interview in self.interviews.all()]
        return result

    @classmethod
    def get_by_name(cls, name):
        """根据姓名查询"""
        return cls.query.filter_by(name=name).first()

    @classmethod
    def get_by_email(cls, email):
        """根据邮箱查询"""
        return cls.query.filter_by(email=email).first()

    @classmethod
    def get_by_phone(cls, phone):
        """根据手机号查询"""
        return cls.query.filter_by(phone=phone).first()

    @classmethod
    def search(cls, keyword):
        """搜索候选人"""
        return cls.query.filter(
            cls.name.contains(keyword) |
            cls.skills.contains(keyword) |
            cls.education.contains(keyword)
        ).all()

    @classmethod
    def get_or_create_by_user(cls, user):
        """
        根据登录用户获取或创建Candidate档案
        一个User只对应一个Candidate，避免重复创建
        """
        if user is None:
            return None

        # 优先通过 user_id 查找
        candidate = cls.query.filter_by(user_id=user.id).first()
        if candidate:
            return candidate

        # 兼容旧数据：通过用户名匹配姓名
        candidate = cls.query.filter_by(name=user.username).first()
        if candidate:
            candidate.update(user_id=user.id)
            return candidate

        # 创建新Candidate档案
        candidate = cls(
            name=user.username,
            user_id=user.id,
            status='pending'
        )
        candidate.save()
        return candidate

    @classmethod
    def get_by_user_id(cls, user_id):
        """根据用户ID查询候选人"""
        return cls.query.filter_by(user_id=user_id).first()
