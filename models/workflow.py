#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流模型 - Workflow
Sprint 5.1: Workflow基础设施建设
"""

from .base_model import BaseModel, db


class CandidateWorkflow(BaseModel):
    """候选人工作流模型"""

    __tablename__ = 'candidate_workflows'

    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, unique=True, index=True, comment='候选人ID')
    
    candidate = db.relationship('Candidate', backref='workflow', uselist=False)

    resume_stage = db.Column(db.String(30), nullable=False, default='not_started', index=True, comment='简历阶段')
    matching_stage = db.Column(db.String(30), nullable=False, default='not_started', index=True, comment='匹配阶段')
    interview_stage = db.Column(db.String(30), nullable=False, default='not_started', index=True, comment='面试阶段')
    evaluation_stage = db.Column(db.String(30), nullable=False, default='not_started', index=True, comment='评估阶段')
    current_stage = db.Column(db.String(30), nullable=False, default='registered', index=True, comment='当前阶段')

    RESUME_STAGE_NOT_STARTED = 'not_started'
    RESUME_STAGE_UPLOADED = 'uploaded'
    RESUME_STAGE_PROCESSING = 'processing'
    RESUME_STAGE_READY = 'ready'
    RESUME_STAGE_FAILED = 'failed'

    MATCHING_STAGE_NOT_STARTED = 'not_started'
    MATCHING_STAGE_MATCHING = 'matching'
    MATCHING_STAGE_MATCHED = 'matched'
    MATCHING_STAGE_FAILED = 'failed'

    INTERVIEW_STAGE_NOT_STARTED = 'not_started'
    INTERVIEW_STAGE_INVITED = 'invited'
    INTERVIEW_STAGE_ACCEPTED = 'accepted'
    INTERVIEW_STAGE_ONGOING = 'ongoing'
    INTERVIEW_STAGE_COMPLETED = 'completed'
    INTERVIEW_STAGE_CANCELLED = 'cancelled'

    EVALUATION_STAGE_NOT_STARTED = 'not_started'
    EVALUATION_STAGE_EVALUATING = 'evaluating'
    EVALUATION_STAGE_COMPLETED = 'completed'
    EVALUATION_STAGE_FAILED = 'failed'

    CURRENT_STAGE_REGISTERED = 'registered'
    CURRENT_STAGE_RESUME = 'resume'
    CURRENT_STAGE_MATCHING = 'matching'
    CURRENT_STAGE_INTERVIEW = 'interview'
    CURRENT_STAGE_EVALUATION = 'evaluation'
    CURRENT_STAGE_OFFER = 'offer'

    STAGE_ORDER = {
        CURRENT_STAGE_EVALUATION: 0,
        CURRENT_STAGE_INTERVIEW: 1,
        CURRENT_STAGE_MATCHING: 2,
        CURRENT_STAGE_RESUME: 3,
        CURRENT_STAGE_REGISTERED: 4,
        CURRENT_STAGE_OFFER: 5
    }

    def update_current_stage(self):
        """根据各阶段状态更新当前阶段"""
        if self.evaluation_stage == self.EVALUATION_STAGE_COMPLETED:
            self.current_stage = self.CURRENT_STAGE_EVALUATION
        elif self.interview_stage in [self.INTERVIEW_STAGE_ONGOING, self.INTERVIEW_STAGE_ACCEPTED]:
            self.current_stage = self.CURRENT_STAGE_INTERVIEW
        elif self.interview_stage == self.INTERVIEW_STAGE_COMPLETED:
            self.current_stage = self.CURRENT_STAGE_EVALUATION
        elif self.matching_stage == self.MATCHING_STAGE_MATCHED:
            self.current_stage = self.CURRENT_STAGE_MATCHING
        elif self.resume_stage == self.RESUME_STAGE_READY:
            self.current_stage = self.CURRENT_STAGE_RESUME
        elif self.resume_stage in [self.RESUME_STAGE_UPLOADED, self.RESUME_STAGE_PROCESSING]:
            self.current_stage = self.CURRENT_STAGE_RESUME
        else:
            self.current_stage = self.CURRENT_STAGE_REGISTERED

    @classmethod
    def get_by_candidate_id(cls, candidate_id):
        """根据候选人ID获取工作流"""
        return cls.query.filter_by(candidate_id=candidate_id).first()

    @classmethod
    def get_or_create(cls, candidate_id):
        """获取或创建工作流"""
        workflow = cls.get_by_candidate_id(candidate_id)
        if not workflow:
            workflow = cls(candidate_id=candidate_id)
            workflow.save()
        return workflow

    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        result.update({
            'resume_stage': self.resume_stage,
            'matching_stage': self.matching_stage,
            'interview_stage': self.interview_stage,
            'evaluation_stage': self.evaluation_stage,
            'current_stage': self.current_stage
        })
        return result


class WorkflowEvent(BaseModel):
    """工作流事件模型"""

    __tablename__ = 'workflow_events'

    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, index=True, comment='候选人ID')
    workflow_id = db.Column(db.Integer, db.ForeignKey('candidate_workflows.id'), nullable=False, index=True, comment='工作流ID')
    
    candidate = db.relationship('Candidate', backref='workflow_events')
    workflow = db.relationship('CandidateWorkflow', backref='events')

    stage_type = db.Column(db.String(30), nullable=False, index=True, comment='阶段类型: resume/matching/interview/evaluation')
    event_type = db.Column(db.String(30), nullable=False, index=True, comment='事件类型: stage_change')
    old_status = db.Column(db.String(50), nullable=True, comment='旧状态')
    new_status = db.Column(db.String(50), nullable=True, comment='新状态')
    source = db.Column(db.String(100), nullable=True, comment='触发来源')
    description = db.Column(db.Text, nullable=True, comment='事件描述')

    STAGE_TYPE_RESUME = 'resume'
    STAGE_TYPE_MATCHING = 'matching'
    STAGE_TYPE_INTERVIEW = 'interview'
    STAGE_TYPE_EVALUATION = 'evaluation'

    EVENT_TYPE_STAGE_CHANGE = 'stage_change'

    @classmethod
    def get_by_candidate(cls, candidate_id):
        """根据候选人ID获取事件列表"""
        return cls.query.filter_by(candidate_id=candidate_id).order_by(cls.created_at.desc()).all()

    @classmethod
    def create_event(cls, candidate_id, workflow_id, stage_type, event_type,
                     old_status=None, new_status=None, source=None, description=None):
        """创建事件"""
        event = cls(
            candidate_id=candidate_id,
            workflow_id=workflow_id,
            stage_type=stage_type,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            source=source,
            description=description
        )
        event.save()
        return event

    def to_dict(self):
        """转换为字典"""
        result = super().to_dict()
        result.update({
            'candidate_id': self.candidate_id,
            'workflow_id': self.workflow_id,
            'stage_type': self.stage_type,
            'event_type': self.event_type,
            'old_status': self.old_status,
            'new_status': self.new_status,
            'source': self.source,
            'description': self.description
        })
        return result