#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
岗位匹配结果模型
Sprint 4.4: HR岗位匹配与候选人排序

职责:
  - 存储岗位与候选人的匹配结果
  - 包含评分明细和匹配原因
"""

from .base_model import BaseModel, db


class MatchingResult(BaseModel):
    """岗位匹配结果模型"""

    __tablename__ = 'matching_results'

    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False, index=True, comment='岗位ID')
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, index=True, comment='候选人ID')
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=True, index=True, comment='匹配使用的简历ID')
    
    total_score = db.Column(db.Float, nullable=False, default=0.0, comment='总匹配分数(0-100)')
    
    skill_score = db.Column(db.Float, nullable=False, default=0.0, comment='技能匹配分(0-100)')
    project_score = db.Column(db.Float, nullable=False, default=0.0, comment='项目匹配分(0-100)')
    experience_score = db.Column(db.Float, nullable=False, default=0.0, comment='经验匹配分(0-100)')
    education_score = db.Column(db.Float, nullable=False, default=0.0, comment='学历匹配分(0-100)')
    other_score = db.Column(db.Float, nullable=False, default=0.0, comment='其他匹配分(0-100)')
    
    score_details = db.Column(db.Text, nullable=True, comment='评分明细(JSON)')
    match_reason = db.Column(db.Text, nullable=True, comment='匹配原因')
    weakness_analysis = db.Column(db.Text, nullable=True, comment='不足分析')
    
    status = db.Column(db.String(20), nullable=False, default='matched', comment='状态: matched/evaluated/interview_invited')
    
    STATUS_MATCHED = 'matched'
    STATUS_EVALUATED = 'evaluated'
    STATUS_INTERVIEW_INVITED = 'interview_invited'

    STATUS_LABELS = {
        STATUS_MATCHED: '已匹配',
        STATUS_EVALUATED: '已评估',
        STATUS_INTERVIEW_INVITED: '已邀请面试'
    }

    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        result['status_label'] = self.STATUS_LABELS.get(self.status, self.status)
        return result

    def to_simple_dict(self):
        """转换为简版字典（列表用）"""
        return {
            'id': self.id,
            'job_id': self.job_id,
            'candidate_id': self.candidate_id,
            'resume_id': self.resume_id,
            'total_score': self.total_score,
            'skill_score': self.skill_score,
            'project_score': self.project_score,
            'experience_score': self.experience_score,
            'education_score': self.education_score,
            'other_score': self.other_score,
            'match_reason': self.match_reason,
            'weakness_analysis': self.weakness_analysis,
            'status': self.status,
            'status_label': self.STATUS_LABELS.get(self.status, self.status),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    @classmethod
    def get_by_job(cls, job_id):
        """根据岗位ID查询匹配结果，按分数降序排列"""
        return cls.query.filter_by(job_id=job_id).order_by(cls.total_score.desc()).all()

    @classmethod
    def get_by_job_and_candidate(cls, job_id, candidate_id):
        """根据岗位ID和候选人ID查询匹配结果"""
        return cls.query.filter_by(job_id=job_id, candidate_id=candidate_id).first()

    @classmethod
    def delete_by_job(cls, job_id):
        """删除指定岗位的所有匹配结果"""
        cls.query.filter_by(job_id=job_id).delete()
        db.session.commit()

    @classmethod
    def exists(cls, job_id, candidate_id):
        """检查匹配结果是否已存在"""
        return cls.query.filter_by(job_id=job_id, candidate_id=candidate_id).first() is not None