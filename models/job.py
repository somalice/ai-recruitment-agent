#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
岗位模型
Phase 4.2: HR岗位管理中心
"""

from .base_model import BaseModel, db


class Job(BaseModel):
    """岗位模型"""

    __tablename__ = 'jobs'

    title = db.Column(db.String(200), nullable=False, comment='岗位名称')
    department = db.Column(db.String(100), nullable=True, comment='所属部门')
    description = db.Column(db.Text, nullable=True, comment='岗位描述')

    type = db.Column(db.String(50), nullable=False, default='general', comment='岗位类型(保留兼容)')
    requirements = db.Column(db.Text, nullable=True, comment='岗位要求(保留兼容)')

    required_skills = db.Column(db.Text, nullable=True, comment='技能要求(JSON数组)')
    experience = db.Column(db.String(100), nullable=True, comment='经验要求')
    education = db.Column(db.String(100), nullable=True, comment='学历要求')

    hr_id = db.Column(db.Integer, nullable=True, index=True, comment='创建HR用户ID')
    status = db.Column(db.String(20), nullable=False, default='draft', index=True, comment='状态:draft/published/closed')

    scores = db.relationship('Score', backref='job', lazy='dynamic')
    interviews = db.relationship('Interview', backref='job', lazy='dynamic')

    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CLOSED = 'closed'

    STATUS_LABELS = {
        STATUS_DRAFT: '草稿',
        STATUS_PUBLISHED: '已发布',
        STATUS_CLOSED: '已关闭'
    }

    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        result['status_label'] = self.STATUS_LABELS.get(self.status, self.status)
        return result

    def to_simple_dict(self):
        """转换为简版字典（列表用）"""
        required_skills = []
        if self.required_skills:
            try:
                import json
                required_skills = json.loads(self.required_skills)
            except (json.JSONDecodeError, TypeError):
                required_skills = []
        
        return {
            'id': self.id,
            'title': self.title,
            'department': self.department,
            'experience': self.experience,
            'education': self.education,
            'required_skills': required_skills,
            'description': self.description,
            'status': self.status,
            'status_label': self.STATUS_LABELS.get(self.status, self.status),
            'hr_id': self.hr_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def is_draft(self):
        return self.status == self.STATUS_DRAFT

    def is_published(self):
        return self.status == self.STATUS_PUBLISHED

    def is_closed(self):
        return self.status == self.STATUS_CLOSED

    @classmethod
    def get_by_hr(cls, hr_id):
        """根据HR ID查询岗位列表"""
        return cls.query.filter_by(hr_id=hr_id).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_by_hr_and_status(cls, hr_id, status):
        """根据HR ID和状态查询"""
        return cls.query.filter_by(hr_id=hr_id, status=status).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_by_title(cls, title):
        """根据岗位名称查询"""
        return cls.query.filter_by(title=title).first()

    @classmethod
    def get_by_type(cls, type):
        """根据岗位类型查询"""
        return cls.query.filter_by(type=type).all()

    @classmethod
    def search(cls, keyword):
        """搜索岗位"""
        return cls.query.filter(
            cls.title.contains(keyword) |
            cls.requirements.contains(keyword) |
            cls.description.contains(keyword)
        ).all()