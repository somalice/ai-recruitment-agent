#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR人才库服务 (TalentService)
Phase 4.3: HR人才库

职责:
  - 聚合 Candidate 已有数据（Resume / ResumeReport / InterviewSession / EvaluationReport）
  - 提供候选人列表、详情、搜索、筛选能力
  - 动态计算候选人统一状态（UPLOADED/PARSED/INTERVIEWING/INTERVIEW_FINISHED/EVALUATED）

数据原则（强制）:
  - HR 只读，不得重新 OCR / 解析 / Embedding / 生成分析报告
  - 所有数据直接读取 Candidate 已存在的记录
  - Candidate 负责生产数据，HR 负责消费数据

禁止:
  - 调用 ResumeService / InterviewService / EvaluationService 的写入方法
  - 岗位匹配 / AI 排序 / 推荐算法
  - 修改任何 Candidate 数据

为 Sprint 4.4（岗位匹配）预留扩展能力。
"""

import json
import os
from typing import Dict, Any, List, Optional

from models.candidate import Candidate
from models.resume import Resume, ResumeReport
from models.interview import InterviewSession, InterviewMessage
from models.evaluation_report import EvaluationReport
from core.logger import StructuredLogger

logger = StructuredLogger('hr-talent-service')


# ====================================
# 候选人统一状态常量
# 为 Sprint 4.4（岗位匹配）及后续阶段预留
# ====================================
class CandidateStatus:
    """候选人统一状态（动态计算，不存储）"""

    UPLOADED = 'uploaded'                  # 已上传简历
    PARSED = 'parsed'                      # 简历解析完成
    INTERVIEWING = 'interviewing'          # 面试进行中
    INTERVIEW_FINISHED = 'interview_finished'  # 面试已完成
    EVALUATED = 'evaluated'                # 已生成评估报告
    MATCHED = 'matched'                    # 已匹配（Sprint 4.4 预留）
    OFFERED = 'offered'                    # 已发Offer（后续预留）

    STATUS_LABELS = {
        UPLOADED: '已上传简历',
        PARSED: '已完成解析',
        INTERVIEWING: '面试中',
        INTERVIEW_FINISHED: '面试完成',
        EVALUATED: '已评估',
        MATCHED: '已匹配',
        OFFERED: '已发Offer',
    }

    @classmethod
    def get_label(cls, status: str) -> str:
        return cls.STATUS_LABELS.get(status, status)


class TalentService:
    """HR人才库服务（只读聚合）"""

    # ====================================
    # 列表查询
    # ====================================
    def get_talent_list(self,
                        keyword: str = None,
                        education: str = None,
                        experience: str = None,
                        interview_status: str = None,
                        has_evaluation: str = None,
                        status: str = None) -> Dict[str, Any]:
        """
        获取人才库候选人列表

        Args:
            keyword: 搜索关键词（姓名/手机号/邮箱/技能）
            education: 学历筛选
            experience: 工作年限筛选
            interview_status: 面试状态筛选 (none/ongoing/completed)
            has_evaluation: 是否有评估 (yes/no)
            status: 候选人统一状态筛选

        Returns:
            {'success': bool, 'talents': list, 'total': int}
        """
        try:
            # 只查询有简历记录的候选人（人才库入口）
            query = Candidate.query.filter(
                Candidate.id.in_(
                    Resume.query.with_entities(Resume.candidate_id).distinct()
                )
            )

            # 关键词搜索（姓名/手机号/邮箱/技能）
            # 同时搜索 Candidate 表和 Resume 表（因为解析后的数据存储在 Resume 表中）
            if keyword:
                kw = keyword.strip()
                if kw:
                    # 搜索 Candidate 表字段
                    candidate_filter = (
                        Candidate.name.contains(kw) |
                        Candidate.phone.contains(kw) |
                        Candidate.email.contains(kw) |
                        Candidate.skills.contains(kw)
                    )

                    # 同时搜索 Resume 表字段（解析后的最新数据）
                    matching_candidate_ids = [
                        r[0] for r in Resume.query.with_entities(Resume.candidate_id).filter(
                            Resume.name.contains(kw) |
                            Resume.phone.contains(kw) |
                            Resume.email.contains(kw) |
                            Resume.skills.contains(kw)
                        ).distinct().all()
                    ]

                    if matching_candidate_ids:
                        query = query.filter(
                            candidate_filter | Candidate.id.in_(matching_candidate_ids)
                        )
                    else:
                        query = query.filter(candidate_filter)

            # 学历筛选（同时搜索 Candidate 表和 Resume 表）
            if education:
                edu_matching_ids = [
                    r[0] for r in Resume.query.with_entities(Resume.candidate_id).filter(
                        Resume.education.contains(education)
                    ).distinct().all()
                ]
                if edu_matching_ids:
                    query = query.filter(
                        Candidate.education.contains(education) |
                        Candidate.id.in_(edu_matching_ids)
                    )
                else:
                    query = query.filter(Candidate.education.contains(education))

            # 工作年限筛选（同时搜索 Candidate 表和 Resume 表）
            if experience:
                exp_filter = self._build_experience_filter(experience)
                exp_matching_ids = self._build_resume_experience_filter(experience)
                if exp_filter is not None and exp_matching_ids:
                    query = query.filter(
                        exp_filter | Candidate.id.in_(exp_matching_ids)
                    )
                elif exp_filter is not None:
                    query = query.filter(exp_filter)
                elif exp_matching_ids:
                    query = query.filter(Candidate.id.in_(exp_matching_ids))

            candidates = query.order_by(Candidate.updated_at.desc()).all()

            talents = []
            for c in candidates:
                # 聚合每个候选人的摘要信息
                summary = self._build_talent_summary(c)

                # 面试状态筛选
                if interview_status and not self._match_interview_filter(summary, interview_status):
                    continue

                # 评估筛选
                if has_evaluation and not self._match_evaluation_filter(summary, has_evaluation):
                    continue

                # 统一状态筛选
                if status and summary['status'] != status:
                    continue

                talents.append(summary)

            return {
                'success': True,
                'talents': talents,
                'total': len(talents)
            }

        except Exception as e:
            logger.error('获取人才库列表异常', extra={'error': str(e)})
            return {'success': False, 'message': f'获取人才库列表异常: {str(e)}', 'talents': [], 'total': 0}

    # ====================================
    # 详情查询
    # ====================================
    def get_talent_detail(self, candidate_id: int) -> Dict[str, Any]:
        """
        获取候选人完整详情

        聚合数据来源（全部只读）:
          - Candidate: 基础信息
          - Resume: 最新简历 + 解析数据
          - ResumeReport: 简历分析报告
          - InterviewSession: 最近面试记录
          - EvaluationReport: 评估报告

        Returns:
            {'success': bool, 'talent': dict}
        """
        try:
            candidate = Candidate.get_by_id(candidate_id)
            if candidate is None:
                return {'success': False, 'message': '候选人不存在'}

            # 1. 最新简历（已完成解析的优先）
            latest_resume = self._get_latest_resume(candidate_id)

            # 2. 简历分析报告
            resume_report = None
            if latest_resume:
                resume_report = self._get_resume_report(latest_resume.id)

            # 3. 最近面试记录
            latest_interview = self._get_latest_interview(candidate_id)

            # 4. 评估报告
            latest_evaluation = None
            if latest_interview:
                latest_evaluation = self._get_evaluation(latest_interview['id'])

            # 5. 计算统一状态
            status = self._compute_status(candidate_id, latest_resume, latest_interview, latest_evaluation)

            # 6. 所有简历列表
            all_resumes = Resume.get_by_candidate(candidate_id)

            # 7. 组装详情
            talent = {
                'id': candidate.id,
                'basic_info': self._build_basic_info(candidate, latest_resume),
                'status': status,
                'status_label': CandidateStatus.get_label(status),
                'resume': self._build_resume_info(latest_resume),
                'resumes': [self._build_resume_info(r) for r in all_resumes],
                'resume_count': len(all_resumes),
                'resume_report': self._build_report_info(resume_report),
                'skills': self._parse_json(latest_resume.skills) if latest_resume else [],
                'projects': self._parse_json(latest_resume.projects) if latest_resume else [],
                'work_experience': self._parse_json(latest_resume.work_experience) if latest_resume else [],
                'education': latest_resume.education if latest_resume else (candidate.education or ''),
                'latest_interview': latest_interview,
                'latest_evaluation': self._build_evaluation_info(latest_evaluation),
                'updated_at': candidate.updated_at.isoformat() if candidate.updated_at else None,
            }

            return {'success': True, 'talent': talent}

        except Exception as e:
            logger.error('获取人才库详情异常', extra={'candidate_id': candidate_id, 'error': str(e)})
            return {'success': False, 'message': f'获取人才库详情异常: {str(e)}'}

    # ====================================
    # 统计数据
    # ====================================
    def get_stats(self) -> Dict[str, Any]:
        """
        获取人才库统计数据

        Returns:
            {'success': bool, 'stats': dict}
        """
        try:
            # 有简历的候选人才进入人才库
            candidate_ids = [
                r[0] for r in Resume.query.with_entities(Resume.candidate_id).distinct().all()
            ]
            total = len(candidate_ids)

            # 按状态统计
            status_counts = {
                CandidateStatus.UPLOADED: 0,
                CandidateStatus.PARSED: 0,
                CandidateStatus.INTERVIEWING: 0,
                CandidateStatus.INTERVIEW_FINISHED: 0,
                CandidateStatus.EVALUATED: 0,
            }

            for cid in candidate_ids:
                candidate = Candidate.get_by_id(cid)
                if not candidate:
                    continue
                latest_resume = self._get_latest_resume(cid)
                latest_interview = self._get_latest_interview(cid)
                latest_evaluation = None
                if latest_interview:
                    latest_evaluation = self._get_evaluation(latest_interview['id'])
                status = self._compute_status(cid, latest_resume, latest_interview, latest_evaluation)
                status_counts[status] = status_counts.get(status, 0) + 1

            stats = {
                'total': total,
                **status_counts
            }

            return {'success': True, 'stats': stats}

        except Exception as e:
            logger.error('获取人才库统计异常', extra={'error': str(e)})
            return {'success': False, 'stats': {'total': 0}}

    # ====================================
    # 简历文件下载（只读）
    # ====================================
    def get_resume_file_path(self, candidate_id: int, resume_id: int) -> Optional[str]:
        """
        获取简历文件路径（供下载使用，只读）

        Returns:
            文件路径字符串，不存在返回 None
        """
        try:
            resume = Resume.get_by_id(resume_id)
            if resume is None:
                return None

            if resume.candidate_id != candidate_id:
                logger.warning('越权下载简历', extra={
                    'candidate_id': candidate_id,
                    'resume_id': resume_id
                })
                return None

            if not resume.file_path or not os.path.exists(resume.file_path):
                return None

            return resume.file_path

        except Exception as e:
            logger.error('获取简历文件路径异常', extra={
                'candidate_id': candidate_id,
                'resume_id': resume_id,
                'error': str(e)
            })
            return None

    # ====================================
    # 简历文件下载（只读）
    # ====================================

    # ====================================
    # 内部工具：数据聚合
    # ====================================
    def _build_talent_summary(self, candidate: Candidate) -> Dict[str, Any]:
        """构建候选人摘要信息（列表用）"""
        latest_resume = self._get_latest_resume(candidate.id)
        latest_interview = self._get_latest_interview(candidate.id)
        latest_evaluation = None
        if latest_interview:
            latest_evaluation = self._get_evaluation(latest_interview['id'])

        status = self._compute_status(candidate.id, latest_resume, latest_interview, latest_evaluation)

        # 技能取前三项
        skills = []
        if latest_resume and latest_resume.skills:
            skills = self._parse_json(latest_resume.skills)[:3]

        # 学历
        education = ''
        if latest_resume and latest_resume.education:
            education = latest_resume.education
        elif candidate.education:
            education = candidate.education

        # 工作年限
        work_years = 0
        if latest_resume and latest_resume.work_years:
            work_years = latest_resume.work_years
        elif candidate.work_years:
            work_years = candidate.work_years

        # 姓名/联系方式（优先从简历读取，但排除"未识别"等无效值）
        name = candidate.name or '未识别'
        phone = candidate.phone or ''
        email = candidate.email or ''
        if latest_resume:
            if latest_resume.name and latest_resume.name != '未识别':
                name = latest_resume.name
            if latest_resume.phone:
                phone = latest_resume.phone
            if latest_resume.email:
                email = latest_resume.email

        return {
            'id': candidate.id,
            'name': name,
            'phone': phone,
            'email': email,
            'education': education,
            'work_years': work_years,
            'skills': skills,
            'status': status,
            'status_label': CandidateStatus.get_label(status),
            'has_interview': latest_interview is not None,
            'interview_status': latest_interview['status'] if latest_interview else None,
            'interview_status_label': self._interview_status_label(latest_interview['status']) if latest_interview else '待面试',
            'has_evaluation': latest_evaluation is not None,
            'resume_count': Resume.query.filter_by(candidate_id=candidate.id).count(),
            'latest_resume_id': latest_resume.id if latest_resume else None,
            'latest_resume_name': latest_resume.file_name if latest_resume else None,
            'latest_resume_time': latest_resume.created_at.isoformat() if latest_resume and latest_resume.created_at else None,
            'updated_at': candidate.updated_at.isoformat() if candidate.updated_at else None,
        }

    def _build_basic_info(self, candidate: Candidate, latest_resume: Resume) -> Dict[str, Any]:
        """构建基础信息"""
        name = candidate.name or '未识别'
        phone = candidate.phone or ''
        email = candidate.email or ''
        work_years = candidate.work_years or 0

        if latest_resume:
            if latest_resume.name and latest_resume.name != '未识别':
                name = latest_resume.name
            if latest_resume.phone:
                phone = latest_resume.phone
            if latest_resume.email:
                email = latest_resume.email
            if latest_resume.work_years:
                work_years = latest_resume.work_years

        return {
            'name': name,
            'phone': phone,
            'email': email,
            'work_years': work_years,
        }

    def _build_resume_info(self, resume: Resume) -> Optional[Dict[str, Any]]:
        """构建简历信息"""
        if resume is None:
            return None

        return {
            'id': resume.id,
            'file_name': resume.file_name,
            'file_type': resume.file_type,
            'status': resume.status,
            'status_label': self._resume_status_label(resume.status),
            'created_at': resume.created_at.isoformat() if resume.created_at else None,
            'updated_at': resume.updated_at.isoformat() if resume.updated_at else None,
        }

    def _build_report_info(self, report: ResumeReport) -> Optional[Dict[str, Any]]:
        """构建简历分析报告信息"""
        if report is None:
            return None

        return {
            'id': report.id,
            'comprehensive_score': report.comprehensive_score,
            'skills_summary': report.skills_summary,
            'project_experience_summary': report.project_experience_summary,
            'work_experience_summary': report.work_experience_summary,
            'technical_analysis': report.technical_analysis,
            'advantages': self._parse_json(report.advantages),
            'career_advice': report.career_advice,
            'growth_suggestion': report.growth_suggestion,
            'analysis_text': report.analysis_text,
            'created_at': report.created_at.isoformat() if report.created_at else None,
        }

    def _build_evaluation_info(self, evaluation: EvaluationReport) -> Optional[Dict[str, Any]]:
        """构建评估报告信息"""
        if evaluation is None:
            return None

        return {
            'id': evaluation.id,
            'interview_id': evaluation.interview_id,
            'overall_score': evaluation.overall_score,
            'technical_score': evaluation.technical_score,
            'project_score': evaluation.project_score,
            'communication_score': evaluation.communication_score,
            'strengths': evaluation.strengths,
            'weaknesses': evaluation.weaknesses,
            'suggestions': evaluation.suggestions,
            'evaluation_content': evaluation.evaluation_content,
            'created_at': evaluation.created_at.isoformat() if evaluation.created_at else None,
        }

    # ====================================
    # 内部工具：数据查询
    # ====================================
    def _get_latest_resume(self, candidate_id: int) -> Optional[Resume]:
        """获取候选人最新简历（completed 优先，否则取最新一条）"""
        # 优先取 completed 状态的最新简历
        latest_completed = Resume.query.filter_by(
            candidate_id=candidate_id,
            status=Resume.STATUS_COMPLETED
        ).order_by(Resume.updated_at.desc()).first()

        if latest_completed:
            return latest_completed

        # 兜底取最新一条
        return Resume.query.filter_by(
            candidate_id=candidate_id
        ).order_by(Resume.created_at.desc()).first()

    def _get_resume_report(self, resume_id: int) -> Optional[ResumeReport]:
        """获取简历分析报告"""
        return ResumeReport.query.filter_by(resume_id=resume_id).order_by(
            ResumeReport.created_at.desc()
        ).first()

    def _get_latest_interview(self, candidate_id: int) -> Optional[Dict[str, Any]]:
        """获取最近面试记录"""
        session = InterviewSession.query.filter_by(
            candidate_id=candidate_id
        ).order_by(InterviewSession.created_at.desc()).first()

        if session is None:
            return None

        # 统计消息数
        assistant_count = InterviewMessage.query.filter_by(
            session_id=session.id,
            role=InterviewMessage.ROLE_ASSISTANT
        ).count()
        user_count = InterviewMessage.query.filter_by(
            session_id=session.id,
            role=InterviewMessage.ROLE_USER
        ).count()

        return {
            'id': session.id,
            'status': session.status,
            'status_label': self._interview_status_label(session.status),
            'total_questions': session.total_questions,
            'current_question_no': session.current_question_no,
            'answered_count': user_count,
            'question_count': assistant_count,
            'started_at': session.started_at.isoformat() if session.started_at else None,
            'finished_at': session.finished_at.isoformat() if session.finished_at else None,
            'created_at': session.created_at.isoformat() if session.created_at else None,
        }

    def _get_evaluation(self, interview_id: int) -> Optional[EvaluationReport]:
        """获取评估报告"""
        return EvaluationReport.query.filter_by(interview_id=interview_id).first()

    # ====================================
    # 内部工具：状态计算
    # ====================================
    def _compute_status(self,
                        candidate_id: int,
                        latest_resume: Optional[Resume],
                        latest_interview: Optional[Dict],
                        latest_evaluation: Optional[EvaluationReport]) -> str:
        """
        动态计算候选人统一状态

        优先级（从高到低）:
          EVALUATED > INTERVIEW_FINISHED > INTERVIEWING > PARSED > UPLOADED
        """
        # 已评估
        if latest_evaluation is not None:
            return CandidateStatus.EVALUATED

        # 面试已完成
        if latest_interview and latest_interview['status'] == InterviewSession.STATUS_COMPLETED:
            return CandidateStatus.INTERVIEW_FINISHED

        # 面试进行中
        if latest_interview and latest_interview['status'] in (
            InterviewSession.STATUS_ONGOING,
            InterviewSession.STATUS_IN_PROGRESS,
            InterviewSession.STATUS_WAITING,
            InterviewSession.STATUS_PROCESSING
        ):
            return CandidateStatus.INTERVIEWING

        # 简历解析完成
        if latest_resume and latest_resume.status == Resume.STATUS_COMPLETED:
            return CandidateStatus.PARSED

        # 已上传简历
        if latest_resume:
            return CandidateStatus.UPLOADED

        return CandidateStatus.UPLOADED

    # ====================================
    # 内部工具：筛选与解析
    # ====================================
    def _build_experience_filter(self, experience: str):
        """构建工作年限筛选条件"""
        try:
            # 支持格式: "3"（精确）, "3年"（精确）, "3-5年"（范围）
            import re
            # 提取数字
            numbers = re.findall(r'\d+', experience)
            if not numbers:
                return None

            if len(numbers) >= 2:
                # 范围筛选
                low, high = int(numbers[0]), int(numbers[1])
                return Candidate.work_years.between(low, high)
            else:
                # 精确筛选（大于等于）
                min_years = int(numbers[0])
                return Candidate.work_years >= min_years
        except Exception:
            return None

    def _build_resume_experience_filter(self, experience: str) -> list:
        """构建 Resume 表的工作年限筛选，返回匹配的 candidate_id 列表"""
        try:
            import re
            numbers = re.findall(r'\d+', experience)
            if not numbers:
                return []

            query = Resume.query.with_entities(Resume.candidate_id).filter(Resume.work_years.isnot(None))
            if len(numbers) >= 2:
                low, high = int(numbers[0]), int(numbers[1])
                query = query.filter(Resume.work_years.between(low, high))
            else:
                min_years = int(numbers[0])
                query = query.filter(Resume.work_years >= min_years)

            return [r[0] for r in query.distinct().all()]
        except Exception:
            return []

    def _match_interview_filter(self, summary: Dict, interview_status: str) -> bool:
        """面试状态筛选匹配"""
        if interview_status == 'none':
            return not summary.get('has_interview')
        elif interview_status == 'ongoing':
            return summary.get('has_interview') and summary.get('interview_status') in (
                InterviewSession.STATUS_ONGOING,
                InterviewSession.STATUS_IN_PROGRESS,
                InterviewSession.STATUS_WAITING
            )
        elif interview_status == 'completed':
            return summary.get('has_interview') and summary.get('interview_status') == InterviewSession.STATUS_COMPLETED
        return True

    def _match_evaluation_filter(self, summary: Dict, has_evaluation: str) -> bool:
        """评估筛选匹配"""
        if has_evaluation == 'yes':
            return summary.get('has_evaluation') is True
        elif has_evaluation == 'no':
            return summary.get('has_evaluation') is False
        return True

    def _parse_json(self, json_str: str) -> Any:
        """安全解析 JSON"""
        if not json_str:
            return []
        try:
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError):
            return []

    def _interview_status_label(self, status: str) -> str:
        """面试状态标签"""
        labels = {
            InterviewSession.STATUS_WAITING: '等待开始',
            InterviewSession.STATUS_PROCESSING: '处理中',
            InterviewSession.STATUS_ONGOING: '进行中',
            InterviewSession.STATUS_IN_PROGRESS: '进行中',
            InterviewSession.STATUS_COMPLETED: '已完成',
            InterviewSession.STATUS_ABANDONED: '已放弃',
            InterviewSession.STATUS_EXPIRED: '已过期',
            InterviewSession.STATUS_CREATED: '已创建',
        }
        return labels.get(status, status)

    def _resume_status_label(self, status: str) -> str:
        """简历状态标签"""
        labels = {
            Resume.STATUS_UPLOADED: '已上传',
            Resume.STATUS_OCR: 'OCR识别中',
            Resume.STATUS_PARSING: '解析中',
            Resume.STATUS_STRUCTURED: '结构化中',
            Resume.STATUS_EMBEDDING: '向量化中',
            Resume.STATUS_ANALYZING: '分析中',
            Resume.STATUS_COMPLETED: '已完成',
            Resume.STATUS_FAILED: '处理失败',
        }
        return labels.get(status, status)


# 单例
talent_service = TalentService()
