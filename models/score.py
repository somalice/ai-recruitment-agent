#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
评分模型
"""

from .base_model import BaseModel, db


class Score(BaseModel):
    """评分模型"""
    
    __tablename__ = 'scores'
    
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, comment='候选人ID')
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False, comment='岗位ID')
    total_score = db.Column(db.Integer, nullable=False, comment='总分(0-100)')
    skill_match = db.Column(db.String(500), nullable=True, comment='技能匹配度描述')
    project_match = db.Column(db.String(500), nullable=True, comment='项目匹配度描述')
    experience_match = db.Column(db.String(500), nullable=True, comment='经验匹配度描述')
    education_match = db.Column(db.String(500), nullable=True, comment='教育匹配度描述')
    matched_skills = db.Column(db.Text, nullable=True, comment='匹配技能(JSON)')
    advantages = db.Column(db.Text, nullable=True, comment='优势(JSON)')
    disadvantages = db.Column(db.Text, nullable=True, comment='不足(JSON)')
    risk_points = db.Column(db.Text, nullable=True, comment='风险点(JSON)')
    recommendation = db.Column(db.String(50), nullable=False, comment='推荐建议')
    overall_summary = db.Column(db.Text, nullable=True, comment='综合评价')
    
    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        if self.candidate:
            result['candidate_name'] = self.candidate.name
        if self.job:
            result['job_title'] = self.job.title
        return result
    
    @classmethod
    def get_by_candidate(cls, candidate_id):
        """根据候选人ID查询"""
        return cls.query.filter_by(candidate_id=candidate_id).all()
    
    @classmethod
    def get_by_job(cls, job_id):
        """根据岗位ID查询"""
        return cls.query.filter_by(job_id=job_id).all()
    
    @classmethod
    def get_by_candidate_job(cls, candidate_id, job_id):
        """根据候选人和岗位查询"""
        return cls.query.filter_by(candidate_id=candidate_id, job_id=job_id).first()
    
    @classmethod
    def get_high_scores(cls, job_id, threshold=75):
        """获取高分候选人"""
        return cls.query.filter(
            cls.job_id == job_id,
            cls.total_score >= threshold
        ).order_by(cls.total_score.desc()).all()