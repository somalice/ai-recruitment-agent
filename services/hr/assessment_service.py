#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR评估报告服务 (HRAssessmentService)
Sprint 4.4 优化: HR评估报告入口

职责:
  - 聚合候选人全链路数据（基础信息、简历解析、岗位匹配、面试记录、评估报告）
  - 生成HR综合评估报告
  - 提供风险分析和录用建议

数据原则（强制）:
  - 所有数据直接读取已存在的记录
  - 禁止修改Candidate Evaluation逻辑
  - 禁止重新解析简历
  - 禁止重新生成Embedding

报告内容:
  1. 候选人基础信息
  2. 岗位匹配结果
  3. 技能匹配分析
  4. 面试表现
  5. 风险分析
  6. 录用建议
"""

import json
from typing import Dict, Any, List, Optional

from models.candidate import Candidate
from models.resume import Resume, ResumeReport
from models.interview import InterviewSession, InterviewMessage
from models.evaluation_report import EvaluationReport
from models.matching_result import MatchingResult
from models.job import Job
from services.hr.talent_service import talent_service
from services.hr.matching_service import matching_service
from core.logger import StructuredLogger

logger = StructuredLogger('hr-assessment-service')


class HRAssessmentService:
    """HR评估报告服务"""

    def generate_assessment(self, candidate_id: int, job_id: int = None) -> Dict[str, Any]:
        """
        生成HR评估报告

        Args:
            candidate_id: 候选人ID
            job_id: 岗位ID（可选，用于获取匹配结果）

        Returns:
            {'success': bool, 'assessment': dict}
        """
        try:
            candidate = Candidate.get_by_id(candidate_id)
            if candidate is None:
                return {'success': False, 'message': '候选人不存在'}

            talent_result = talent_service.get_talent_detail(candidate_id)
            if not talent_result['success']:
                return talent_result

            talent = talent_result['talent']

            matching_result = None
            if job_id:
                matching_result = self._get_matching_result(job_id, candidate_id)

            assessment = self._build_assessment_report(talent, matching_result, job_id)

            logger.info('HR评估报告生成完成', extra={
                'candidate_id': candidate_id,
                'job_id': job_id,
                'overall_score': assessment.get('overall_score', 0)
            })

            return {'success': True, 'assessment': assessment}

        except Exception as e:
            logger.error('生成HR评估报告异常', extra={
                'candidate_id': candidate_id,
                'job_id': job_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'生成评估报告异常: {str(e)}'}

    def get_assessment(self, candidate_id: int, job_id: int = None) -> Dict[str, Any]:
        """
        获取HR评估报告

        Args:
            candidate_id: 候选人ID
            job_id: 岗位ID（可选）

        Returns:
            {'success': bool, 'assessment': dict}
        """
        return self.generate_assessment(candidate_id, job_id)

    # ====================================
    # 内部方法：数据获取
    # ====================================
    def _get_matching_result(self, job_id: int, candidate_id: int) -> Optional[Dict[str, Any]]:
        """获取岗位匹配结果"""
        try:
            from services.auth.auth_service import auth_service
            user = auth_service.get_current_hr()
            hr_id = user.id if user else None
            result = matching_service.get_matching_detail(job_id, candidate_id, hr_id)
            if result.get('success'):
                return result.get('result')
        except Exception as e:
            logger.warning('获取匹配结果失败', extra={
                'job_id': job_id,
                'candidate_id': candidate_id,
                'error': str(e)
            })
        return None

    def _get_job_info(self, job_id: int) -> Optional[Dict[str, Any]]:
        """获取岗位信息"""
        try:
            job = Job.get_by_id(job_id)
            if job:
                job_dict = job.to_simple_dict()
                if job.required_skills:
                    try:
                        job_dict['required_skills'] = json.loads(job.required_skills)
                    except (json.JSONDecodeError, TypeError):
                        job_dict['required_skills'] = []
                else:
                    job_dict['required_skills'] = []
                return job_dict
        except Exception as e:
            logger.warning('获取岗位信息失败', extra={'job_id': job_id, 'error': str(e)})
        return None

    # ====================================
    # 内部方法：报告构建
    # ====================================
    def _build_assessment_report(self, talent: Dict, matching_result: Optional[Dict], job_id: Optional[int]) -> Dict[str, Any]:
        """构建HR评估报告"""
        basic_info = self._build_basic_info(talent)
        matching_section = self._build_matching_section(matching_result, job_id)
        skill_analysis = self._build_skill_analysis(talent, matching_result)
        interview_section = self._build_interview_section(talent)
        risk_analysis = self._build_risk_analysis(talent, matching_result)
        hiring_suggestion = self._build_hiring_suggestion(talent, matching_result)

        overall_score = self._calculate_overall_score(matching_result, interview_section)

        return {
            'candidate_id': talent.get('id'),
            'job_id': job_id,
            'overall_score': overall_score,
            'overall_level': self._get_score_level(overall_score),
            'basic_info': basic_info,
            'matching': matching_section,
            'skill_analysis': skill_analysis,
            'interview': interview_section,
            'risk_analysis': risk_analysis,
            'hiring_suggestion': hiring_suggestion,
            'generated_at': talent.get('updated_at')
        }

    def _build_basic_info(self, talent: Dict) -> Dict[str, Any]:
        """构建候选人基础信息"""
        basic = talent.get('basic_info', {})
        return {
            'name': basic.get('name', '未识别'),
            'phone': basic.get('phone', ''),
            'email': basic.get('email', ''),
            'work_years': basic.get('work_years', 0),
            'education': talent.get('education', ''),
            'skills': talent.get('skills', []),
            'status': talent.get('status', ''),
            'status_label': talent.get('status_label', '')
        }

    def _build_matching_section(self, matching_result: Optional[Dict], job_id: Optional[int]) -> Dict[str, Any]:
        """构建岗位匹配结果"""
        if not matching_result:
            return {
                'has_matching': False,
                'message': '暂无岗位匹配记录'
            }

        job_info = self._get_job_info(job_id) if job_id else {}

        return {
            'has_matching': True,
            'job_title': job_info.get('title', '') if job_info else '',
            'total_score': matching_result.get('total_score', 0),
            'skill_score': matching_result.get('skill_score', 0),
            'project_score': matching_result.get('project_score', 0),
            'experience_score': matching_result.get('experience_score', 0),
            'education_score': matching_result.get('education_score', 0),
            'match_reason': matching_result.get('match_reason', ''),
            'weakness_analysis': matching_result.get('weakness_analysis', ''),
            'score_level': self._get_score_level(matching_result.get('total_score', 0))
        }

    def _build_skill_analysis(self, talent: Dict, matching_result: Optional[Dict]) -> Dict[str, Any]:
        """构建技能匹配分析"""
        skills = talent.get('skills', [])
        resume_report = talent.get('resume_report', {})

        matched_skills = []
        required_skills = []
        if matching_result and matching_result.get('job'):
            required_skills = matching_result['job'].get('required_skills', [])
            for skill in skills:
                for req_skill in required_skills:
                    if skill.lower() in req_skill.lower() or req_skill.lower() in skill.lower():
                        matched_skills.append(skill)
                        break

        return {
            'total_skills': len(skills),
            'candidate_skills': skills,
            'required_skills': required_skills,
            'matched_skills': matched_skills,
            'matched_count': len(matched_skills),
            'match_ratio': round(len(matched_skills) / len(required_skills), 2) if required_skills else 0,
            'skills_summary': resume_report.get('skills_summary', '')
        }

    def _build_interview_section(self, talent: Dict) -> Dict[str, Any]:
        """构建面试表现"""
        interview = talent.get('latest_interview', None)
        evaluation = talent.get('latest_evaluation', None)

        if not interview:
            return {
                'has_interview': False,
                'message': '暂无面试记录'
            }

        return {
            'has_interview': True,
            'interview_id': interview.get('id'),
            'status': interview.get('status', ''),
            'status_label': interview.get('status_label', ''),
            'total_questions': interview.get('total_questions', 0),
            'answered_count': interview.get('answered_count', 0),
            'started_at': interview.get('started_at', ''),
            'finished_at': interview.get('finished_at', ''),
            'has_evaluation': evaluation is not None,
            'overall_score': evaluation.get('overall_score', 0) if evaluation else 0,
            'technical_score': evaluation.get('technical_score', 0) if evaluation else 0,
            'project_score': evaluation.get('project_score', 0) if evaluation else 0,
            'communication_score': evaluation.get('communication_score', 0) if evaluation else 0,
            'strengths': evaluation.get('strengths', '') if evaluation else '',
            'weaknesses': evaluation.get('weaknesses', '') if evaluation else '',
            'suggestions': evaluation.get('suggestions', '') if evaluation else '',
            'evaluation_content': evaluation.get('evaluation_content', '') if evaluation else ''
        }

    def _build_risk_analysis(self, talent: Dict, matching_result: Optional[Dict]) -> Dict[str, Any]:
        """构建风险分析"""
        risks = []
        warnings = []

        work_years = talent.get('basic_info', {}).get('work_years', 0)
        if work_years == 0:
            risks.append('工作经验为0，可能缺乏实际项目经验')
        elif work_years < 1:
            warnings.append('工作经验较少')

        if not talent.get('basic_info', {}).get('phone'):
            warnings.append('缺少联系电话')

        if not talent.get('basic_info', {}).get('email'):
            warnings.append('缺少邮箱')

        if matching_result:
            weakness = matching_result.get('weakness_analysis', '')
            if weakness:
                risks.append(weakness)

        interview = talent.get('latest_interview', None)
        if interview and interview.get('status') != InterviewSession.STATUS_COMPLETED:
            warnings.append('面试未完成，建议完成面试后再评估')

        evaluation = talent.get('latest_evaluation', None)
        if evaluation:
            weaknesses = evaluation.get('weaknesses', '')
            if weaknesses:
                risks.append(weaknesses)

        return {
            'has_risk': len(risks) > 0,
            'risks': risks,
            'warnings': warnings,
            'risk_level': 'high' if len(risks) >= 3 else ('medium' if len(risks) >= 1 else 'low')
        }

    def _build_hiring_suggestion(self, talent: Dict, matching_result: Optional[Dict]) -> Dict[str, Any]:
        """构建录用建议"""
        overall_score = self._calculate_overall_score(matching_result, talent.get('latest_interview', None))

        if overall_score >= 85:
            suggestion = '强烈建议录用'
            reason = '候选人综合表现优秀，技能匹配度高，面试表现良好'
            confidence = 'high'
        elif overall_score >= 70:
            suggestion = '建议录用'
            reason = '候选人基本符合岗位要求，可以进入下一步面试'
            confidence = 'medium'
        elif overall_score >= 60:
            suggestion = '可考虑录用'
            reason = '候选人部分条件符合要求，建议进一步评估'
            confidence = 'medium'
        else:
            suggestion = '暂不建议录用'
            reason = '候选人与岗位匹配度较低，建议考虑其他候选人'
            confidence = 'low'

        return {
            'suggestion': suggestion,
            'reason': reason,
            'confidence': confidence,
            'overall_score': overall_score
        }

    def _calculate_overall_score(self, matching_result: Optional[Dict], interview_section: Optional[Dict]) -> float:
        """计算综合评分"""
        scores = []

        if matching_result:
            scores.append(matching_result.get('total_score', 0))

        if interview_section and isinstance(interview_section, dict) and interview_section.get('has_interview'):
            scores.append(interview_section.get('overall_score', 0))

        if not scores:
            return 0.0

        return round(sum(scores) / len(scores), 2)

    def _get_score_level(self, score: float) -> str:
        """获取评分等级"""
        if score >= 90:
            return '优秀'
        elif score >= 80:
            return '良好'
        elif score >= 70:
            return '中等'
        elif score >= 60:
            return '及格'
        else:
            return '较差'


assessment_service = HRAssessmentService()
