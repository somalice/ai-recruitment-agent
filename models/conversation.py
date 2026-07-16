#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
会话模型
保存Candidate与AI的聊天记录
"""

from .base_model import BaseModel, db


class Conversation(BaseModel):
    """会话模型"""
    
    __tablename__ = 'conversations'
    
    session_id = db.Column(db.String(64), nullable=False, index=True, comment='会话ID')
    question = db.Column(db.Text, nullable=False, comment='用户问题')
    answer = db.Column(db.Text, nullable=True, comment='AI回答')
    has_context = db.Column(db.Boolean, default=False, comment='是否使用知识库')
    trace_id = db.Column(db.String(64), nullable=True, comment='追踪ID')
    candidate_id = db.Column(db.Integer, nullable=True, comment='候选人ID')
    
    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        return result
    
    @classmethod
    def get_by_session(cls, session_id):
        """根据会话ID查询"""
        return cls.query.filter_by(session_id=session_id).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_by_candidate(cls, candidate_id):
        """根据候选人ID查询"""
        return cls.query.filter_by(candidate_id=candidate_id).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_recent_by_session(cls, session_id, limit=10):
        """获取最近的会话记录"""
        return cls.query.filter_by(session_id=session_id).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def create_conversation(cls, session_id, question, answer=None, has_context=False, trace_id=None, candidate_id=None):
        """创建会话记录"""
        conversation = cls(
            session_id=session_id,
            question=question,
            answer=answer,
            has_context=has_context,
            trace_id=trace_id,
            candidate_id=candidate_id
        )
        conversation.save()
        return conversation