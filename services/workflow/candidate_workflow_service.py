#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
候选人工作流服务
Sprint 5.1: Workflow基础设施建设
"""

from models.workflow import CandidateWorkflow, WorkflowEvent


class CandidateWorkflowService:
    """候选人工作流服务"""

    SOURCE_RESUME_SERVICE = "ResumeService"
    SOURCE_MATCHING_SERVICE = "MatchingService"
    SOURCE_INTERVIEW_INVITATION_SERVICE = "InterviewInvitationService"
    SOURCE_INTERVIEW_SERVICE = "InterviewService"
    SOURCE_EVALUATION_SERVICE = "EvaluationService"

    # ------------------------------------------------------------------
    # 查询方法
    # ------------------------------------------------------------------

    def get_workflow(self, candidate_id):
        """获取候选人工作流"""
        return CandidateWorkflow.get_by_candidate_id(candidate_id)

    def get_or_create_workflow(self, candidate_id):
        """获取或创建工作流"""
        return CandidateWorkflow.get_or_create(candidate_id)

    def get_workflow_dict(self, candidate_id):
        """获取工作流字典"""
        workflow = self.get_workflow(candidate_id)
        if not workflow:
            return None
        return workflow.to_dict()

    def get_events(self, candidate_id):
        """获取工作流事件历史"""
        return WorkflowEvent.get_by_candidate(candidate_id)

    def get_events_dict(self, candidate_id):
        """获取工作流事件历史字典列表"""
        events = self.get_events(candidate_id)
        return [event.to_dict() for event in events]

    def get_current_stage(self, candidate_id):
        """获取当前阶段"""
        workflow = self.get_workflow(candidate_id)
        if not workflow:
            return CandidateWorkflow.CURRENT_STAGE_REGISTERED
        return workflow.current_stage

    def get_stage_summary(self, candidate_id):
        """获取阶段摘要"""
        workflow = self.get_workflow(candidate_id)
        if not workflow:
            return {
                "resume_stage": CandidateWorkflow.RESUME_STAGE_NOT_STARTED,
                "matching_stage": CandidateWorkflow.MATCHING_STAGE_NOT_STARTED,
                "interview_stage": CandidateWorkflow.INTERVIEW_STAGE_NOT_STARTED,
                "evaluation_stage": CandidateWorkflow.EVALUATION_STAGE_NOT_STARTED,
                "current_stage": CandidateWorkflow.CURRENT_STAGE_REGISTERED,
            }
        return {
            "resume_stage": workflow.resume_stage,
            "matching_stage": workflow.matching_stage,
            "interview_stage": workflow.interview_stage,
            "evaluation_stage": workflow.evaluation_stage,
            "current_stage": workflow.current_stage,
        }

    # ------------------------------------------------------------------
    # 阶段更新方法
    # ------------------------------------------------------------------

    def _update_stage(self, candidate_id, stage_field, stage_label, new_status,
                     stage_type, source, description=None):
        """内部统一更新方法"""
        workflow = self.get_or_create_workflow(candidate_id)
        old_status = getattr(workflow, stage_field)

        if old_status == new_status:
            return workflow

        setattr(workflow, stage_field, new_status)
        workflow.update_current_stage()

        WorkflowEvent.create_event(
            candidate_id=candidate_id,
            workflow_id=workflow.id,
            stage_type=stage_type,
            event_type=WorkflowEvent.EVENT_TYPE_STAGE_CHANGE,
            old_status=old_status,
            new_status=new_status,
            source=source,
            description=description or f"{stage_label}: {old_status} -> {new_status}"
        )
        return workflow

    def update_resume_stage(self, candidate_id, new_status, source=None, description=None):
        """更新简历阶段"""
        return self._update_stage(
            candidate_id, "resume_stage", "简历阶段", new_status,
            WorkflowEvent.STAGE_TYPE_RESUME,
            source or self.SOURCE_RESUME_SERVICE,
            description
        )

    def update_matching_stage(self, candidate_id, new_status, source=None, description=None):
        """更新匹配阶段"""
        return self._update_stage(
            candidate_id, "matching_stage", "匹配阶段", new_status,
            WorkflowEvent.STAGE_TYPE_MATCHING,
            source or self.SOURCE_MATCHING_SERVICE,
            description
        )

    def update_interview_stage(self, candidate_id, new_status, source=None, description=None):
        """更新面试阶段"""
        return self._update_stage(
            candidate_id, "interview_stage", "面试阶段", new_status,
            WorkflowEvent.STAGE_TYPE_INTERVIEW,
            source or self.SOURCE_INTERVIEW_SERVICE,
            description
        )

    def update_evaluation_stage(self, candidate_id, new_status, source=None, description=None):
        """更新评估阶段"""
        return self._update_stage(
            candidate_id, "evaluation_stage", "评估阶段", new_status,
            WorkflowEvent.STAGE_TYPE_EVALUATION,
            source or self.SOURCE_EVALUATION_SERVICE,
            description
        )


candidate_workflow_service = CandidateWorkflowService()
