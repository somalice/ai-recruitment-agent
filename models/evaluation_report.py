#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
评估报告模型 - EvaluationReport
"""

from .base_model import BaseModel, db


class EvaluationReport(BaseModel):
    """评估报告模型"""
    
    __tablename__ = 'evaluation_reports'
    
    interview_id = db.Column(db.Integer, db.ForeignKey('interview_sessions.id'), nullable=False, comment='面试会话ID')
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, comment='候选人ID')
    
    technical_score = db.Column(db.Integer, default=0, comment='技术能力评分(0-100)')
    project_score = db.Column(db.Integer, default=0, comment='项目能力评分(0-100)')
    communication_score = db.Column(db.Integer, default=0, comment='表达能力评分(0-100)')
    overall_score = db.Column(db.Integer, default=0, comment='综合评分(0-100)')
    
    strengths = db.Column(db.Text, nullable=True, comment='优势分析')
    weaknesses = db.Column(db.Text, nullable=True, comment='不足分析')
    suggestions = db.Column(db.Text, nullable=True, comment='提升建议')
    
    evaluation_content = db.Column(db.Text, nullable=True, comment='完整评估内容')
    
    status = db.Column(db.String(50), nullable=False, default='generated', comment='报告状态')
    error_message = db.Column(db.Text, nullable=True, comment='生成失败原因')
    
    STATUS_GENERATED = 'generated'
    STATUS_FAILED = 'failed'
    
    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        return result
    
    @classmethod
    def get_by_interview(cls, interview_id):
        """根据面试会话ID查询评估报告"""
        return cls.query.filter_by(interview_id=interview_id).first()
    
    @classmethod
    def get_by_candidate(cls, candidate_id):
        """根据候选人ID查询所有评估报告"""
        return cls.query.filter_by(candidate_id=candidate_id).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_by_id(cls, report_id):
        """根据ID查询评估报告"""
        return cls.query.get(report_id)