#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试模型 - InterviewSession 和 InterviewMessage
"""

from datetime import datetime
from .base_model import BaseModel, db


class Interview(BaseModel):
    """面试模型（旧版，保留兼容）"""
    
    __tablename__ = 'interviews'
    
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, comment='候选人ID')
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False, comment='岗位ID')
    status = db.Column(db.String(50), nullable=False, default='scheduled', comment='面试状态')
    questions = db.Column(db.Text, nullable=True, comment='面试问题(JSON)')
    answers = db.Column(db.Text, nullable=True, comment='面试回答(JSON)')
    feedback = db.Column(db.Text, nullable=True, comment='面试反馈')
    scheduled_at = db.Column(db.DateTime, nullable=True, comment='面试时间')
    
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
    def get_by_status(cls, status):
        """根据状态查询"""
        return cls.query.filter_by(status=status).all()


class InterviewSession(BaseModel):
    """面试会话模型"""
    
    __tablename__ = 'interview_sessions'
    
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, comment='候选人ID')
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False, comment='简历ID')
    status = db.Column(db.String(50), nullable=False, default='waiting', comment='面试状态')
    current_question_no = db.Column(db.Integer, default=0, comment='当前问题序号')
    total_questions = db.Column(db.Integer, default=8, comment='总问题数')
    started_at = db.Column(db.DateTime, nullable=True, comment='开始时间')
    finished_at = db.Column(db.DateTime, nullable=True, comment='结束时间')
    conversation_summary = db.Column(db.Text, nullable=True, comment='对话摘要')
    last_question = db.Column(db.Text, nullable=True, comment='最后一个问题')
    last_answer = db.Column(db.Text, nullable=True, comment='最后一个回答')
    last_active_time = db.Column(db.DateTime, nullable=True, comment='最后活跃时间')
    
    messages = db.relationship('InterviewMessage', backref='session', lazy='dynamic', cascade='all, delete-orphan')
    
    STATUS_WAITING = 'waiting'
    STATUS_PROCESSING = 'processing'
    STATUS_ONGOING = 'ongoing'
    STATUS_COMPLETED = 'completed'
    STATUS_ABANDONED = 'abandoned'
    STATUS_EXPIRED = 'expired'
    
    STATUS_CREATED = 'created'
    STATUS_IN_PROGRESS = 'in_progress'
    
    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        if self.candidate:
            result['candidate_name'] = self.candidate.name
        if self.resume:
            result['resume_file_name'] = self.resume.file_name
        result['messages'] = [msg.to_dict() for msg in self.messages.order_by(InterviewMessage.created_at.asc()).all()]
        return result
    
    @classmethod
    def get_by_candidate(cls, candidate_id):
        """根据候选人ID查询所有会话"""
        return cls.query.filter_by(candidate_id=candidate_id).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_active_session(cls, candidate_id):
        """获取候选人的当前进行中会话（包括ongoing和in_progress状态）"""
        return cls.query.filter(
            cls.candidate_id == candidate_id,
            cls.status.in_([cls.STATUS_ONGOING, cls.STATUS_IN_PROGRESS])
        ).first()
    
    @classmethod
    def check_and_expire_sessions(cls):
        """检查并标记过期会话"""
        from datetime import datetime, timedelta
        expired_threshold = datetime.now() - timedelta(minutes=30)
        expired_sessions = cls.query.filter(
            cls.status.in_([cls.STATUS_ONGOING, cls.STATUS_IN_PROGRESS]),
            cls.last_active_time.isnot(None),
            cls.last_active_time < expired_threshold
        ).all()
        
        for session in expired_sessions:
            session.update(status=cls.STATUS_EXPIRED)
            print(f"[InterviewSession] 会话已过期: session_id={session.id}")
        
        return len(expired_sessions)
    
    @classmethod
    def get_by_id(cls, session_id):
        """根据会话ID查询"""
        return cls.query.get(session_id)


class InterviewMessage(BaseModel):
    """面试消息模型 - 记录聊天消息"""
    
    __tablename__ = 'interview_messages'
    
    session_id = db.Column(db.Integer, db.ForeignKey('interview_sessions.id'), nullable=False, comment='会话ID')
    question_no = db.Column(db.Integer, default=0, comment='问题序号')
    question_type = db.Column(db.String(50), nullable=True, comment='问题类型')
    role = db.Column(db.String(20), nullable=False, comment='角色(assistant/user)')
    content = db.Column(db.Text, nullable=False, comment='内容')
    
    ROLE_ASSISTANT = 'assistant'
    ROLE_USER = 'user'
    
    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        return {
            'id': result['id'],
            'session_id': result['session_id'],
            'role': result['role'],
            'content': result['content'],
            'question_no': result.get('question_no', 0),
            'question_type': result.get('question_type', ''),
            'created_at': result.get('created_at', '')
        }
    
    @classmethod
    def get_by_session(cls, session_id):
        """根据会话ID查询所有消息"""
        return cls.query.filter_by(session_id=session_id).order_by(cls.created_at.asc()).all()
    
    @classmethod
    def get_by_session_and_question(cls, session_id, question_no):
        """根据会话ID和问题序号查询消息"""
        return cls.query.filter_by(session_id=session_id, question_no=question_no).order_by(cls.created_at.asc()).all()
    
    @classmethod
    def create_message(cls, session_id, role, content, question_no=0, question_type=''):
        """创建消息"""
        msg = cls(
            session_id=session_id,
            role=role,
            content=content,
            question_no=question_no,
            question_type=question_type
        )
        msg.save()
        return msg