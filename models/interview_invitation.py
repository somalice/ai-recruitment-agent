#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试邀请模型 - InterviewInvitation
用于HR发送面试邀请给候选人
真实企业招聘流程，非AI模拟面试
"""

from .base_model import BaseModel, db


class InterviewInvitation(BaseModel):
    """面试邀请模型"""

    __tablename__ = 'interview_invitations'

    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False, index=True, comment='候选人ID')
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False, index=True, comment='岗位ID')
    hr_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True, comment='HR用户ID')
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=True, index=True, comment='绑定的简历ID')
    
    candidate = db.relationship('Candidate', backref='interview_invitations', lazy='joined')
    job = db.relationship('Job', backref='interview_invitations', lazy='joined')

    interview_title = db.Column(db.String(200), nullable=False, comment='面试标题')
    interview_time = db.Column(db.DateTime, nullable=True, comment='面试时间')
    interview_platform = db.Column(db.String(100), nullable=True, comment='面试平台')
    meeting_url = db.Column(db.String(500), nullable=True, comment='会议链接')
    message = db.Column(db.Text, nullable=True, comment='邀请说明')

    status = db.Column(db.String(20), nullable=False, default='pending', index=True, comment='状态:pending/accepted/scheduled/ongoing/completed/cancelled')
    candidate_response = db.Column(db.String(20), nullable=False, default='pending', index=True, comment='候选人响应:pending/accepted/rejected')
    is_archived = db.Column(db.Boolean, nullable=False, default=False, index=True, comment='是否已归档')
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True, comment='是否已删除')

    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_SCHEDULED = 'scheduled'
    STATUS_ONGOING = 'ongoing'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'

    RESPONSE_PENDING = 'pending'
    RESPONSE_ACCEPTED = 'accepted'
    RESPONSE_REJECTED = 'rejected'

    STATUS_LABELS = {
        STATUS_PENDING: '待确认',
        STATUS_ACCEPTED: '已接受',
        STATUS_SCHEDULED: '已安排',
        STATUS_ONGOING: '进行中',
        STATUS_COMPLETED: '已完成',
        STATUS_CANCELLED: '已取消'
    }

    STATUS_COLORS = {
        STATUS_PENDING: '#f59e0b',
        STATUS_ACCEPTED: '#10b981',
        STATUS_SCHEDULED: '#3b82f6',
        STATUS_ONGOING: '#8b5cf6',
        STATUS_COMPLETED: '#6b7280',
        STATUS_CANCELLED: '#9ca3af'
    }

    STATUS_ORDER = {
        STATUS_ONGOING: 0,
        STATUS_SCHEDULED: 1,
        STATUS_PENDING: 2,
        STATUS_ACCEPTED: 2,
        STATUS_COMPLETED: 3,
        STATUS_CANCELLED: 3
    }

    def to_dict(self):
        result = super().to_dict()
        result['status_label'] = self.STATUS_LABELS.get(self.status, '未知状态')
        result['status_color'] = self.STATUS_COLORS.get(self.status, '#666')

        if self.candidate:
            result['candidate_name'] = self.candidate.name
            result['candidate_email'] = self.candidate.email
            result['candidate_phone'] = self.candidate.phone

        if self.job:
            result['job_title'] = self.job.title
            result['job_department'] = self.job.department

        if self.resume_id:
            from models.resume import Resume
            resume = Resume.get_by_id(self.resume_id)
            if resume:
                result['resume_file_name'] = resume.file_name
                result['resume_status'] = resume.status

        return result

    def to_detail_dict(self):
        result = self.to_dict()

        from models.user import User
        hr = User.get_by_id(self.hr_id)
        if hr:
            result['hr_name'] = hr.username

        return result

    @classmethod
    def get_by_hr(cls, hr_id):
        from sqlalchemy import case
        return cls.query.filter_by(hr_id=hr_id, is_archived=False, is_deleted=False).order_by(
            case(
                (cls.status == cls.STATUS_ONGOING, 0),
                (cls.status == cls.STATUS_SCHEDULED, 1),
                (cls.status == cls.STATUS_PENDING, 2),
                (cls.status == cls.STATUS_ACCEPTED, 2),
                (cls.status == cls.STATUS_COMPLETED, 3),
                (cls.status == cls.STATUS_CANCELLED, 3),
                else_=4
            ),
            cls.interview_time.desc()
        ).all()

    @classmethod
    def get_by_candidate(cls, candidate_id):
        return cls.query.filter_by(candidate_id=candidate_id, is_deleted=False).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_archived_by_hr(cls, hr_id):
        return cls.query.filter_by(hr_id=hr_id, is_archived=True, is_deleted=False).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_by_job(cls, job_id):
        return cls.query.filter_by(job_id=job_id).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_by_status(cls, status):
        return cls.query.filter_by(status=status).all()

    @classmethod
    def get_by_hr_and_status(cls, hr_id, status):
        return cls.query.filter_by(hr_id=hr_id, status=status).order_by(cls.created_at.desc()).all()

    @classmethod
    def get_by_candidate_and_status(cls, candidate_id, status):
        return cls.query.filter_by(candidate_id=candidate_id, status=status).order_by(cls.created_at.desc()).all()

    def can_update_status(self, new_status):
        allowed_transitions = {
            self.STATUS_PENDING: [self.STATUS_ACCEPTED, self.STATUS_SCHEDULED, self.STATUS_CANCELLED],
            self.STATUS_ACCEPTED: [self.STATUS_SCHEDULED, self.STATUS_CANCELLED],
            self.STATUS_SCHEDULED: [self.STATUS_ONGOING, self.STATUS_COMPLETED, self.STATUS_CANCELLED],
            self.STATUS_ONGOING: [self.STATUS_COMPLETED, self.STATUS_CANCELLED],
            self.STATUS_COMPLETED: [],
            self.STATUS_CANCELLED: []
        }
        return new_status in allowed_transitions.get(self.status, [])

    def is_pending(self):
        return self.status == self.STATUS_PENDING

    def is_accepted(self):
        return self.status == self.STATUS_ACCEPTED

    def is_scheduled(self):
        return self.status == self.STATUS_SCHEDULED

    def is_ongoing(self):
        return self.status == self.STATUS_ONGOING

    def is_completed(self):
        return self.status == self.STATUS_COMPLETED

    def is_cancelled(self):
        return self.status == self.STATUS_CANCELLED

    def is_rejected(self):
        return self.candidate_response == self.RESPONSE_REJECTED

    def can_candidate_respond(self):
        return self.status == self.STATUS_PENDING and self.candidate_response == self.RESPONSE_PENDING
