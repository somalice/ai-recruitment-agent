#!/usr/bin/env python3
# -*- coding: utf-8 -*-


from .base_model import BaseModel, db


class Resume(BaseModel):
    """简历模型"""
    
    __tablename__ = 'resumes'
    
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, comment='候选人ID')
    file_name = db.Column(db.String(255), nullable=False, comment='文件名')
    file_path = db.Column(db.String(500), nullable=False, comment='文件存储路径')
    file_type = db.Column(db.String(20), nullable=False, comment='文件类型(pdf/docx)')
    status = db.Column(db.String(50), nullable=False, default='uploaded', comment='处理状态')
    raw_text = db.Column(db.Text, nullable=True, comment='原始文本')
    name = db.Column(db.String(100), nullable=True, comment='姓名')
    phone = db.Column(db.String(20), nullable=True, comment='手机号')
    email = db.Column(db.String(100), nullable=True, comment='邮箱')
    work_years = db.Column(db.Integer, default=0, comment='工作年限')
    skills = db.Column(db.Text, nullable=True, comment='技能列表(JSON)')
    projects = db.Column(db.Text, nullable=True, comment='项目经历(JSON)')
    work_experience = db.Column(db.Text, nullable=True, comment='工作经历(JSON)')
    education = db.Column(db.Text, nullable=True, comment='教育经历')
    embedding_vector = db.Column(db.Text, nullable=True, comment='Embedding向量(JSON)')
    
    reports = db.relationship('ResumeReport', backref='resume', lazy='dynamic', cascade='all, delete-orphan')
    
    STATUS_UPLOADED = 'uploaded'
    STATUS_OCR = 'ocr'
    STATUS_PARSING = 'parsing'
    STATUS_STRUCTURED = 'structured'
    STATUS_EMBEDDING = 'embedding'
    STATUS_ANALYZING = 'analyzing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    
    def to_dict(self):
        result = super().to_dict()
        result['reports'] = [report.to_dict() for report in self.reports.all()]
        return result
    
    @classmethod
    def get_by_candidate(cls, candidate_id):
        return cls.query.filter_by(candidate_id=candidate_id).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_by_status(cls, status):
        return cls.query.filter_by(status=status).all()
    
    @classmethod
    def get_by_candidate_status(cls, candidate_id, status):
        return cls.query.filter_by(candidate_id=candidate_id, status=status).all()


class ResumeReport(BaseModel):
    """简历分析报告模型"""

    __tablename__ = 'resume_reports'

    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False, comment='简历ID')
    report_type = db.Column(db.String(50), nullable=False, default='analysis', comment='报告类型')
    advantages = db.Column(db.Text, nullable=True, comment='优势(JSON)')
    skills_summary = db.Column(db.Text, nullable=True, comment='技能总结')
    project_evaluation = db.Column(db.Text, nullable=True, comment='项目评价')
    career_advice = db.Column(db.Text, nullable=True, comment='职业建议')
    analysis_text = db.Column(db.Text, nullable=True, comment='完整分析文本')
    comprehensive_score = db.Column(db.Integer, nullable=True, comment='综合评分(0-100)')
    skill_profile = db.Column(db.Text, nullable=True, comment='技能画像(JSON)')
    work_experience_summary = db.Column(db.Text, nullable=True, comment='工作经历总结')
    project_experience_summary = db.Column(db.Text, nullable=True, comment='项目经历总结')
    technical_analysis = db.Column(db.Text, nullable=True, comment='技术能力分析')
    risk_analysis = db.Column(db.Text, nullable=True, comment='风险分析(JSON)')
    growth_suggestion = db.Column(db.Text, nullable=True, comment='成长建议')

    def to_dict(self):
        return super().to_dict()