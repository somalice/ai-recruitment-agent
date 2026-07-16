#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模型模块初始化
导入所有模型类，确保SQLAlchemy能够发现并创建表
"""

from .base_model import BaseModel, db
from .user import User
from .candidate import Candidate
from .job import Job
from .interview import Interview
from .score import Score
from .agent_log import AgentLog
from .conversation import Conversation
from .resume import Resume, ResumeReport
from .evaluation_report import EvaluationReport
from .matching_result import MatchingResult
from .interview_invitation import InterviewInvitation
from .workflow import CandidateWorkflow, WorkflowEvent