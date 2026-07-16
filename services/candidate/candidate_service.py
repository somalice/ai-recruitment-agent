#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate服务层
提供候选人相关业务逻辑
"""

import json
import re
from typing import Dict, List, Any

from models.candidate import Candidate
from models.interview import Interview, InterviewSession, InterviewMessage
from models.score import Score
from models.resume import Resume, ResumeReport
from models.evaluation_report import EvaluationReport
from models.interview_invitation import InterviewInvitation


class CandidateService:
    """候选人服务"""

    def get_dashboard_data(self, candidate_id: int = None) -> Dict[str, Any]:
        """获取Dashboard数据"""
        candidate = self._get_candidate(candidate_id)
        if candidate:
            candidate_id = candidate.id

        resume_stats = self._get_resume_stats(candidate_id)
        profile = self._get_profile(candidate, candidate_id)

        data = {
            'welcome': self._get_welcome_info(candidate, profile),
            'resume_stats': resume_stats,
            'recent_resumes': self._get_recent_resumes(candidate_id),
            'recent_interviews': self._get_recent_interviews(candidate_id),
            'interview_invitations': self._get_interview_invitations(candidate_id),
            'recent_evaluations': self._get_recent_evaluations(candidate_id),
            'quick_actions': self._get_quick_actions(),
            'profile': profile
        }

        return data

    def _get_resume_stats(self, candidate_id: int = None) -> Dict[str, Any]:
        """获取简历统计数据 - 从 Resume 表读取"""
        try:
            query = Resume.query
            if candidate_id:
                query = query.filter_by(candidate_id=candidate_id)

            total = query.count()
            completed_query = query.filter_by(status=Resume.STATUS_COMPLETED)
            completed = completed_query.count()
            processing = query.filter(
                Resume.status.notin_([Resume.STATUS_COMPLETED, Resume.STATUS_FAILED])
            ).count()
            failed = query.filter_by(status=Resume.STATUS_FAILED).count()

            latest = query.order_by(Resume.created_at.desc()).first()
            latest_completed_resume = completed_query.order_by(Resume.updated_at.desc()).first()

            avg_score = 0
            score_count = 0
            if completed > 0:
                completed_resumes = completed_query.all()
                total_score = 0
                for r in completed_resumes:
                    report = r.reports.first()
                    if report and report.comprehensive_score and report.comprehensive_score > 0:
                        total_score += report.comprehensive_score
                        score_count += 1
                if score_count > 0:
                    avg_score = round(total_score / score_count)

            latest_score = 0
            if latest_completed_resume:
                latest_report = latest_completed_resume.reports.first()
                if latest_report and latest_report.comprehensive_score:
                    latest_score = latest_report.comprehensive_score

            return {
                'total': total,
                'completed': completed,
                'processing': processing,
                'failed': failed,
                'avg_score': avg_score,
                'latest_score': latest_score,
                'score_count': score_count,
                'latest_upload_time': latest.created_at.isoformat() if latest else None,
                'latest_analysis_time': latest_completed_resume.updated_at.isoformat() if latest_completed_resume else None,
                'latest_status': latest.status if latest else None,
                'latest_resume_name': latest.name if latest else None,
                'latest_file_name': latest.file_name if latest else None
            }
        except Exception as e:
            print(f"[Dashboard] 获取简历统计失败: {e}")
            return {
                'total': 0, 'completed': 0, 'processing': 0, 'failed': 0,
                'avg_score': 0, 'latest_score': 0, 'score_count': 0,
                'latest_upload_time': None, 'latest_analysis_time': None,
                'latest_status': None, 'latest_resume_name': None, 'latest_file_name': None
            }

    def _get_candidate(self, candidate_id: int = None) -> Candidate:
        """获取候选人信息"""
        if candidate_id:
            return Candidate.get_by_id(candidate_id)

        candidates = Candidate.get_all()
        if candidates:
            return candidates[0]

        return None

    def _get_welcome_info(self, candidate: Candidate, profile: Dict = None) -> Dict[str, str]:
        """获取欢迎信息 - 优先从最新简历数据读取"""
        name = '候选人'
        if profile and profile.get('name'):
            name = profile['name']
        elif candidate and candidate.name:
            name = candidate.name
        return {
            'greeting': f'欢迎回来，{name}！',
            'subtitle': '这是您的招聘工作台，查看您的招聘进度和历史记录',
            'date': ''
        }

    def _get_recent_resumes(self, candidate_id: int = None) -> List[Dict[str, Any]]:
        """获取最近上传简历 - 从 Resume 表读取"""
        try:
            query = Resume.query
            if candidate_id:
                query = query.filter_by(candidate_id=candidate_id)

            resumes = query.order_by(Resume.created_at.desc()).limit(5).all()

            recent_resumes = []
            for r in resumes:
                recent_resumes.append({
                    'id': r.id,
                    'name': r.name or '未识别',
                    'file_name': r.file_name or '',
                    'work_years': r.work_years or 0,
                    'skills': self._parse_json(r.skills),
                    'created_at': r.created_at.isoformat() if r.created_at else '',
                    'updated_at': r.updated_at.isoformat() if r.updated_at else '',
                    'status': r.status or ''
                })

            return recent_resumes
        except Exception as e:
            print(f"[Dashboard] 获取最近简历失败: {e}")
            return []

    def _get_recent_interviews(self, candidate_id: int = None) -> List[Dict[str, Any]]:
        """获取最近面试记录"""
        if candidate_id:
            sessions = InterviewSession.get_by_candidate(candidate_id)
        else:
            sessions = InterviewSession.get_all()
        
        recent_interviews = []
        for session in sessions:
            answered_count = InterviewMessage.query.filter_by(
                session_id=session.id,
                role='answer'
            ).count()
            
            resume_name = '未知简历'
            if hasattr(session, 'resume') and session.resume:
                resume_name = session.resume.file_name
            
            interview_info = {
                'id': session.id,
                'job_title': 'AI模拟面试',
                'status': session.status,
                'questions_count': session.total_questions,
                'answered_count': answered_count,
                'resume_name': resume_name,
                'scheduled_at': session.started_at.isoformat() if session.started_at else '',
                'created_at': session.created_at.isoformat() if session.created_at else ''
            }
            recent_interviews.append(interview_info)
        
        return sorted(recent_interviews, key=lambda x: x['created_at'], reverse=True)[:5]

    def _get_interview_invitations(self, candidate_id: int = None) -> List[Dict[str, Any]]:
        """获取面试邀请列表"""
        if not candidate_id:
            return []
        
        invitations = InterviewInvitation.get_by_candidate(candidate_id)
        
        interview_invitations = []
        for inv in invitations:
            invitation_info = {
                'id': inv.id,
                'interview_title': inv.interview_title,
                'job_title': inv.job.title if inv.job else '-',
                'job_department': inv.job.department if inv.job else '',
                'interview_time': inv.interview_time.isoformat() if inv.interview_time else '',
                'interview_platform': inv.interview_platform or '',
                'meeting_url': inv.meeting_url or '',
                'message': inv.message or '',
                'status': inv.status or 'pending',
                'created_at': inv.created_at.isoformat() if inv.created_at else ''
            }
            interview_invitations.append(invitation_info)
        
        return sorted(interview_invitations, key=lambda x: x['created_at'], reverse=True)[:5]

    def _get_recent_evaluations(self, candidate_id: int = None) -> List[Dict[str, Any]]:
        """获取最近评估 - 从 EvaluationReport 读取"""
        if candidate_id:
            reports = EvaluationReport.get_by_candidate(candidate_id)
        else:
            reports = EvaluationReport.query.order_by(EvaluationReport.created_at.desc()).all()
        
        recent_evaluations = []
        for report in reports:
            resume_name = '未知简历'
            if report.interview_id:
                session = InterviewSession.get_by_id(report.interview_id)
                if session and session.resume_id:
                    from models.resume import Resume
                    resume = Resume.get_by_id(session.resume_id)
                    if resume:
                        resume_name = resume.file_name
            
            evaluation_info = {
                'id': report.id,
                'interview_id': report.interview_id,
                'job_title': resume_name,
                'total_score': report.overall_score,
                'overall_score': report.overall_score,
                'technical_score': report.technical_score,
                'project_score': report.project_score,
                'communication_score': report.communication_score,
                'recommendation': '推荐' if report.overall_score >= 70 else '待定' if report.overall_score >= 50 else '不推荐',
                'overall_summary': report.evaluation_content[:100] + '...' if report.evaluation_content else '',
                'created_at': report.created_at.isoformat() if report.created_at else ''
            }
            recent_evaluations.append(evaluation_info)
        
        return recent_evaluations[:5]

    def _get_quick_actions(self) -> List[Dict[str, str]]:
        """获取快捷入口"""
        return [
            {
                'icon': '💬',
                'title': '智能咨询',
                'description': '获取招聘相关问题解答',
                'url': '/consult'
            },
            {
                'icon': '📄',
                'title': '上传简历',
                'description': '上传并分析您的简历',
                'url': '/resume'
            },
            {
                'icon': '🎯',
                'title': 'AI面试',
                'description': '开始模拟面试',
                'url': '/interview'
            },
            {
                'icon': '📊',
                'title': '查看报告',
                'description': '查看面试评估报告',
                'url': '/report'
            }
        ]

    def _get_profile(self, candidate: Candidate, candidate_id: int = None) -> Dict[str, Any]:
        """获取个人信息 - 优先从最新完成分析的简历读取

        数据优先级：
        1. 最新 completed 状态的 Resume（最准确）
        2. Candidate 表（兜底）
        3. 默认值
        """
        default_profile = {
            'name': '访客',
            'email': '',
            'phone': '',
            'work_years': 0,
            'skills': [],
            'education': '',
            'last_updated': None,
            'source': 'default'
        }

        try:
            query = Resume.query.filter_by(status=Resume.STATUS_COMPLETED)
            if candidate_id:
                query = query.filter_by(candidate_id=candidate_id)

            latest_completed = query.order_by(Resume.updated_at.desc()).first()

            if latest_completed:
                work_years = latest_completed.work_years or 0
                if not work_years:
                    work_years = self._calculate_work_years(latest_completed)

                profile = {
                    'name': latest_completed.name or (candidate.name if candidate and candidate.name else '候选人'),
                    'email': latest_completed.email or (candidate.email if candidate else ''),
                    'phone': latest_completed.phone or (candidate.phone if candidate else ''),
                    'work_years': work_years,
                    'skills': self._parse_json(latest_completed.skills),
                    'education': latest_completed.education or (candidate.education if candidate else ''),
                    'last_updated': latest_completed.updated_at.isoformat() if latest_completed.updated_at else None,
                    'source': 'resume'
                }
                return profile
        except Exception as e:
            print(f"[Dashboard] 从简历读取Profile失败: {e}")

        if candidate:
            return {
                'name': candidate.name or '候选人',
                'email': candidate.email or '',
                'phone': candidate.phone or '',
                'work_years': candidate.work_years or 0,
                'skills': self._parse_json(candidate.skills),
                'education': getattr(candidate, 'education', '') or '',
                'last_updated': candidate.updated_at.isoformat() if candidate.updated_at else None,
                'source': 'candidate'
            }

        return default_profile

    def _calculate_work_years(self, resume: Resume) -> int:
        """根据工作经历自动计算工作年限"""
        try:
            work_exp = self._parse_json(resume.work_experience)
            if not work_exp or not isinstance(work_exp, list):
                return 0

            from datetime import datetime
            current_year = datetime.now().year
            earliest_start = None
            latest_end = current_year

            time_pattern = r'(20\d{2})\s*[-—~至.]?\s*(20\d{2}|至今|now|present)'

            for exp in work_exp:
                time_str = exp.get('time', '') if isinstance(exp, dict) else str(exp)
                if not time_str:
                    continue

                match = re.search(time_pattern, time_str, re.IGNORECASE)
                if match:
                    start_year = int(match.group(1))
                    end_str = match.group(2)

                    if earliest_start is None or start_year < earliest_start:
                        earliest_start = start_year

                    if end_str in ['至今', 'now', 'present']:
                        latest_end = current_year
                    else:
                        end_year = int(end_str)
                        if end_year > latest_end:
                            latest_end = end_year

            if earliest_start and earliest_start <= latest_end:
                years = latest_end - earliest_start
                return max(0, min(years, 50))
        except Exception as e:
            print(f"[Dashboard] 计算工作年限失败: {e}")

        return 0

    def _parse_json(self, json_str: str) -> Any:
        """安全解析JSON"""
        if not json_str:
            return []
        try:
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError):
            return []


candidate_service = CandidateService()