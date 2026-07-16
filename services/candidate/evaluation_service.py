#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate评估服务
负责：读取InterviewSummary、调用EvaluationAgent、保存评估报告
"""

from datetime import datetime

from models.base_model import db
from models.interview import InterviewSession, InterviewMessage
from models.resume import Resume
from models.evaluation_report import EvaluationReport
from agents.evaluation_agent import EvaluationAgent
from services.workflow.candidate_workflow_service import candidate_workflow_service


class EvaluationService:
    
    def __init__(self):
        self.evaluation_agent = EvaluationAgent()
    
    def generate_report(self, interview_id, candidate_id):
        """生成评估报告"""
        session = InterviewSession.get_by_id(interview_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        if session.status != InterviewSession.STATUS_COMPLETED:
            return {'success': False, 'error': '面试未完成，请先完成模拟面试'}
        
        existing_report = EvaluationReport.get_by_interview(interview_id)
        if existing_report:
            return {
                'success': True,
                'message': '评估报告已存在',
                'report': existing_report.to_dict()
            }
        
        try:
            interview_summary = self._build_interview_summary(session)
            conversation_history = self._get_conversation_history(session.id)

            try:
                candidate_workflow_service.update_evaluation_stage(candidate_id, 'evaluating')
            except Exception as e:
                print(f"[EvaluationService] Workflow更新失败: {str(e)}")

            agent_result = self.evaluation_agent.evaluate(
                interview_info=interview_summary['interview_info'],
                conversation_summary=interview_summary['conversation_summary'],
                conversation_history=conversation_history
            )
            
            if not agent_result.get('success'):
                report = EvaluationReport(
                    interview_id=interview_id,
                    candidate_id=candidate_id,
                    status=EvaluationReport.STATUS_FAILED,
                    error_message=agent_result.get('error', '生成失败')
                )
                report.save()
                return {'success': False, 'error': agent_result.get('error', '生成失败')}
            
            evaluation = agent_result.get('evaluation', {})
            
            report = EvaluationReport(
                interview_id=interview_id,
                candidate_id=candidate_id,
                technical_score=evaluation.get('technical_score', 0),
                project_score=evaluation.get('project_score', 0),
                communication_score=evaluation.get('communication_score', 0),
                overall_score=evaluation.get('overall_score', 0),
                strengths=evaluation.get('strengths', ''),
                weaknesses=evaluation.get('weaknesses', ''),
                suggestions=evaluation.get('suggestions', ''),
                evaluation_content=evaluation.get('evaluation_content', ''),
                status=EvaluationReport.STATUS_GENERATED
            )
            report.save()
            
            try:
                candidate_workflow_service.update_evaluation_stage(candidate_id, 'completed')
                print(f"[EvaluationService] Workflow更新: evaluation_stage=completed, candidate_id={candidate_id}")
            except Exception as e:
                print(f"[EvaluationService] Workflow更新失败: {str(e)}")
            
            print(f"[EvaluationService] 评估报告生成成功: interview_id={interview_id}, report_id={report.id}")
            
            return {
                'success': True,
                'message': '评估报告生成成功',
                'report': report.to_dict()
            }
        
        except Exception as e:
            report = EvaluationReport(
                interview_id=interview_id,
                candidate_id=candidate_id,
                status=EvaluationReport.STATUS_FAILED,
                error_message=str(e)
            )
            report.save()
            return {'success': False, 'error': str(e)}
    
    def get_report(self, interview_id, candidate_id):
        """查看评估报告"""
        report = EvaluationReport.get_by_interview(interview_id)
        
        if not report:
            return {'success': False, 'error': '评估报告不存在'}
        
        if report.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此报告'}
        
        return {
            'success': True,
            'report': report.to_dict()
        }
    
    def get_report_list(self, candidate_id):
        """查看历史评估列表"""
        reports = EvaluationReport.get_by_candidate(candidate_id)
        
        result = []
        for report in reports:
            session = InterviewSession.get_by_id(report.interview_id)
            resume_file_name = ''
            if session:
                resume = Resume.get_by_id(session.resume_id)
                resume_file_name = resume.file_name if resume else ''
            
            result.append({
                'id': report.id,
                'interview_id': report.interview_id,
                'status': report.status,
                'overall_score': report.overall_score,
                'created_at': report.created_at.isoformat() if report.created_at else None,
                'resume_file_name': resume_file_name
            })
        
        return {'success': True, 'reports': result}
    
    def _build_interview_summary(self, session):
        """构建面试摘要"""
        answered_count = InterviewMessage.query.filter_by(
            session_id=session.id,
            role=InterviewMessage.ROLE_USER
        ).count()
        
        completion_status = f"已完成 {answered_count}/{session.total_questions} 题"
        
        interview_time = session.started_at.isoformat() if session.started_at else ''
        
        interview_info = {
            'interview_id': session.id,
            'candidate_id': session.candidate_id,
            'resume_id': session.resume_id,
            'interview_time': interview_time,
            'question_count': session.total_questions,
            'completion_status': completion_status
        }
        
        conversation_summary = session.conversation_summary or ''
        
        return {
            'interview_info': interview_info,
            'conversation_summary': conversation_summary
        }
    
    def _get_conversation_history(self, session_id):
        """获取会话历史记录"""
        messages = InterviewMessage.get_by_session(session_id)
        
        history = []
        for msg in messages:
            history.append({
                'role': msg.role,
                'content': msg.content,
                'question_no': msg.question_no,
                'question_type': msg.question_type
            })
        
        return history


evaluation_service = EvaluationService()