#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR岗位匹配服务 (MatchingService)
Sprint 4.4: HR岗位匹配与候选人排序

职责:
  - Job与Candidate的匹配
  - 评分计算（技能40%、项目25%、经验20%、学历10%、其他5%）
  - AI生成匹配原因
  - 排序展示

数据原则（强制）:
  - 直接读取人才库已存在的数据（Candidate + Resume）
  - 禁止重新解析简历、禁止重新OCR、禁止重新生成简历分析报告
  - 禁止调用ResumeService
  - 禁止使用Interview Evaluation作为匹配依据
  - 直接读取Resume已有Embedding进行召回

评分规则:
  - 技能匹配: 40%
  - 项目经历: 25%
  - 工作经验: 20%
  - 学历: 10%
  - 其他: 5%

召回流程:
  Job JD → Embedding → Vector Similarity → TopK Candidates → AI分析 → 排序
"""

import json
import os
import math
from typing import Dict, Any, List, Optional

from models.job import Job
from models.candidate import Candidate
from models.resume import Resume
from models.matching_result import MatchingResult
from core.logger import StructuredLogger
from services.workflow.candidate_workflow_service import candidate_workflow_service

logger = StructuredLogger('hr-matching-service')


SCORE_WEIGHTS = {
    'skill': 0.40,
    'project': 0.25,
    'experience': 0.20,
    'education': 0.10,
    'other': 0.05
}

TOP_K = 50


class MatchingService:
    """HR岗位匹配服务"""

    def start_matching(self, job_id: int, hr_id: int = None) -> Dict[str, Any]:
        """
        启动岗位匹配

        Args:
            job_id: 岗位ID
            hr_id: HR用户ID（可选，用于权限校验）

        Returns:
            {'success': bool, 'message': str, 'job_id': int, 'matched_count': int}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if hr_id and job.hr_id != hr_id:
                return {'success': False, 'message': '无权操作该岗位'}

            if job.is_draft():
                return {'success': False, 'message': '草稿岗位不能进行匹配，请先发布'}

            candidates = self._get_candidates_from_talent_pool()
            if not candidates:
                return {'success': False, 'message': '人才库暂无候选人'}

            job_data = self._build_job_data(job)
            
            candidate_with_resumes = []
            for candidate in candidates:
                resume = self._get_latest_resume(candidate.id)
                if resume:
                    candidate_with_resumes.append((candidate, resume))

            if not candidate_with_resumes:
                return {'success': False, 'message': '人才库中暂无已解析的简历'}

            recall_candidates = self._embedding_recall(job_data, candidate_with_resumes)

            MatchingResult.delete_by_job(job_id)

            for candidate, resume in recall_candidates:
                try:
                    candidate_workflow_service.update_matching_stage(candidate.id, 'matching')
                except Exception as e:
                    logger.error(f'Workflow更新失败(matching): candidate_id={candidate.id}, error={str(e)}')

            matched_results = []
            for candidate, resume in recall_candidates:
                candidate_data = self._build_candidate_data(candidate, resume)

                rule_scores = self._calculate_match_score(job_data, candidate_data)
                
                ai_result = self._analyze_with_ai(job_data, candidate_data, rule_scores)

                match_reason = '；'.join(ai_result.get('reasons', []))
                weakness_analysis = '；'.join(ai_result.get('weaknesses', []))

                matching_result = MatchingResult(
                    job_id=job_id,
                    candidate_id=candidate.id,
                    resume_id=resume.id,
                    total_score=round(ai_result.get('total_score', rule_scores['total_score']), 2),
                    skill_score=round(ai_result.get('skill_score', rule_scores['skill_score']), 2),
                    project_score=round(ai_result.get('project_score', rule_scores['project_score']), 2),
                    experience_score=round(ai_result.get('experience_score', rule_scores['experience_score']), 2),
                    education_score=round(ai_result.get('education_score', rule_scores['education_score']), 2),
                    other_score=rule_scores['other_score'],
                    score_details=json.dumps(rule_scores['details'], ensure_ascii=False),
                    match_reason=match_reason,
                    weakness_analysis=weakness_analysis,
                    status=MatchingResult.STATUS_MATCHED
                )
                matching_result.save()
                matched_results.append(matching_result.to_simple_dict())

            matched_results.sort(key=lambda x: x['total_score'], reverse=True)

            for candidate, resume in recall_candidates:
                try:
                    candidate_workflow_service.update_matching_stage(candidate.id, 'matched')
                    logger.info(f'Workflow更新: matching_stage=matched, candidate_id={candidate.id}')
                except Exception as e:
                    logger.error(f'Workflow更新失败: candidate_id={candidate.id}, error={str(e)}')

            logger.info('岗位匹配完成', extra={
                'job_id': job_id,
                'job_title': job.title,
                'matched_count': len(matched_results)
            })

            return {
                'success': True,
                'message': f'匹配完成，共找到 {len(matched_results)} 位候选人',
                'job_id': job_id,
                'job_title': job.title,
                'matched_count': len(matched_results),
                'results': matched_results
            }

        except Exception as e:
            logger.error('启动匹配异常', extra={'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'匹配异常: {str(e)}'}

    def get_matching_results(self, job_id: int, hr_id: int = None) -> Dict[str, Any]:
        """
        获取岗位匹配结果列表

        Args:
            job_id: 岗位ID
            hr_id: HR用户ID（可选，用于权限校验）

        Returns:
            {'success': bool, 'results': list, 'job': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if hr_id and job.hr_id != hr_id:
                return {'success': False, 'message': '无权访问该岗位'}

            results = MatchingResult.get_by_job(job_id)
            
            job_dict = job.to_simple_dict()
            if job.required_skills:
                try:
                    job_dict['required_skills'] = json.loads(job.required_skills)
                except (json.JSONDecodeError, TypeError):
                    job_dict['required_skills'] = []
            else:
                job_dict['required_skills'] = []

            result_list = []
            for result in results:
                result_dict = result.to_simple_dict()
                candidate_info = self._get_candidate_info(result.candidate_id)
                result_dict['candidate'] = candidate_info
                result_dict['resume'] = self._get_resume_info(result.resume_id)
                result_list.append(result_dict)

            return {
                'success': True,
                'job': job_dict,
                'results': result_list,
                'total': len(result_list)
            }

        except Exception as e:
            logger.error('获取匹配结果异常', extra={'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'获取匹配结果异常: {str(e)}', 'results': []}

    def get_matching_detail(self, job_id: int, candidate_id: int, hr_id: int = None) -> Dict[str, Any]:
        """
        获取单个匹配详情

        Args:
            job_id: 岗位ID
            candidate_id: 候选人ID
            hr_id: HR用户ID（可选，用于权限校验）

        Returns:
            {'success': bool, 'result': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if hr_id and job.hr_id != hr_id:
                return {'success': False, 'message': '无权访问该岗位'}

            result = MatchingResult.get_by_job_and_candidate(job_id, candidate_id)
            if result is None:
                return {'success': False, 'message': '匹配记录不存在'}

            result_dict = result.to_dict()

            candidate_info = self._get_candidate_info(candidate_id)
            result_dict['candidate'] = candidate_info
            result_dict['resume'] = self._get_resume_info(result.resume_id)

            job_dict = job.to_simple_dict()
            if job.required_skills:
                try:
                    job_dict['required_skills'] = json.loads(job.required_skills)
                except (json.JSONDecodeError, TypeError):
                    job_dict['required_skills'] = []
            else:
                job_dict['required_skills'] = []
            result_dict['job'] = job_dict

            if result.score_details:
                try:
                    result_dict['score_details'] = json.loads(result.score_details)
                except (json.JSONDecodeError, TypeError):
                    result_dict['score_details'] = {}

            return {
                'success': True,
                'result': result_dict
            }

        except Exception as e:
            logger.error('获取匹配详情异常', extra={
                'job_id': job_id,
                'candidate_id': candidate_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取匹配详情异常: {str(e)}'}

    # ====================================
    # 内部方法：数据准备
    # ====================================
    def _get_candidates_from_talent_pool(self) -> List[Candidate]:
        """从人才库获取候选人（有简历记录的）"""
        candidate_ids = [
            r[0] for r in Resume.query.with_entities(Resume.candidate_id).distinct().all()
        ]
        
        candidates = []
        for cid in candidate_ids:
            candidate = Candidate.get_by_id(cid)
            if candidate:
                candidates.append(candidate)
        
        return candidates

    def _get_latest_resume(self, candidate_id: int) -> Optional[Resume]:
        """获取候选人最新简历"""
        return Resume.query.filter_by(
            candidate_id=candidate_id
        ).order_by(Resume.created_at.desc()).first()

    def _build_job_data(self, job: Job) -> Dict[str, Any]:
        """构建岗位数据结构"""
        required_skills = []
        if job.required_skills:
            try:
                required_skills = json.loads(job.required_skills)
            except (json.JSONDecodeError, TypeError):
                required_skills = []

        return {
            'id': job.id,
            'title': job.title,
            'department': job.department,
            'description': job.description,
            'required_skills': required_skills,
            'experience': job.experience,
            'education': job.education,
            'jd_text': self._build_jd_text(job, required_skills)
        }

    def _build_jd_text(self, job: Job, required_skills: List[str]) -> str:
        """构建岗位JD文本（用于Embedding）"""
        parts = [job.title or '']
        if job.department:
            parts.append(job.department)
        if job.experience:
            parts.append(f'经验要求: {job.experience}')
        if job.education:
            parts.append(f'学历要求: {job.education}')
        if required_skills:
            parts.append(f'技能要求: {", ".join(required_skills)}')
        if job.description:
            parts.append(job.description)
        return ' '.join(parts)

    def _build_candidate_data(self, candidate: Candidate, resume: Resume) -> Dict[str, Any]:
        """构建候选人数据结构（从已解析的Resume读取）"""
        skills = []
        projects = []
        work_experience = []
        education = ''
        work_years = 0
        name = candidate.name or '未识别'
        phone = candidate.phone or ''
        email = candidate.email or ''
        embedding_vector = None

        if resume.skills:
            try:
                skills = json.loads(resume.skills)
            except (json.JSONDecodeError, TypeError):
                skills = []
        
        if resume.projects:
            try:
                projects = json.loads(resume.projects)
            except (json.JSONDecodeError, TypeError):
                projects = []
        
        if resume.work_experience:
            try:
                work_experience = json.loads(resume.work_experience)
            except (json.JSONDecodeError, TypeError):
                work_experience = []
        
        education = resume.education or ''
        work_years = resume.work_years or 0
        name = resume.name or name
        phone = resume.phone or phone
        email = resume.email or email

        if resume.embedding_vector:
            try:
                embedding_vector = json.loads(resume.embedding_vector)
            except (json.JSONDecodeError, TypeError):
                embedding_vector = None

        return {
            'id': candidate.id,
            'name': name,
            'phone': phone,
            'email': email,
            'skills': skills,
            'projects': projects,
            'work_experience': work_experience,
            'education': education,
            'work_years': work_years,
            'has_resume': True,
            'resume_id': resume.id,
            'embedding_vector': embedding_vector,
            'resume_text': self._build_resume_text(resume, skills, projects)
        }

    def _build_resume_text(self, resume: Resume, skills: List[str], projects: List[str]) -> str:
        """构建简历文本（用于Embedding）"""
        parts = [resume.name or '']
        if skills:
            parts.append(f'技能: {", ".join(skills)}')
        if resume.work_years:
            parts.append(f'工作经验: {resume.work_years}年')
        if resume.education:
            parts.append(f'学历: {resume.education}')
        if projects:
            for p in projects[:3]:
                if isinstance(p, dict):
                    parts.append(p.get('name', '') + ' ' + (p.get('description', '')[:100] if p.get('description') else ''))
                else:
                    parts.append(str(p)[:100])
        if resume.work_experience:
            for exp in resume.work_experience[:3]:
                if isinstance(exp, dict):
                    parts.append(exp.get('company', '') + ' ' + (exp.get('position', '') or ''))
                else:
                    parts.append(str(exp)[:50])
        return ' '.join(parts)

    def _get_candidate_info(self, candidate_id: int) -> Dict[str, Any]:
        """获取候选人基础信息"""
        candidate = Candidate.get_by_id(candidate_id)
        if candidate is None:
            return {}

        latest_resume = Resume.query.filter_by(
            candidate_id=candidate_id
        ).order_by(Resume.created_at.desc()).first()

        skills = []
        if latest_resume and latest_resume.skills:
            try:
                skills = json.loads(latest_resume.skills)[:3]
            except (json.JSONDecodeError, TypeError):
                skills = []

        education = ''
        work_years = 0
        name = candidate.name or '未识别'
        phone = candidate.phone or ''
        email = candidate.email or ''

        if latest_resume:
            education = latest_resume.education or education
            work_years = latest_resume.work_years or work_years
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
            'skills': skills
        }

    def _get_resume_info(self, resume_id: int) -> Optional[Dict[str, Any]]:
        """获取匹配使用的简历信息"""
        if not resume_id:
            return None
        resume = Resume.get_by_id(resume_id)
        if resume is None:
            return None
        return {
            'id': resume.id,
            'file_name': resume.file_name,
            'file_type': resume.file_type,
            'status': resume.status,
            'created_at': resume.created_at.isoformat() if resume.created_at else None,
        }

    # ====================================
    # 内部方法：Embedding召回
    # ====================================
    def _embedding_recall(self, job_data: Dict, candidate_with_resumes: List) -> List:
        """
        使用Embedding进行候选人召回
        
        Args:
            job_data: 岗位数据
            candidate_with_resumes: 候选人及简历列表

        Returns:
            TopK个候选人及简历列表
        """
        job_text = job_data.get('jd_text', '')
        
        if not job_text:
            return candidate_with_resumes

        scored_candidates = []
        
        for candidate, resume in candidate_with_resumes:
            candidate_data = self._build_candidate_data(candidate, resume)
            embedding_vector = candidate_data.get('embedding_vector')
            resume_text = candidate_data.get('resume_text', '')

            if embedding_vector and isinstance(embedding_vector, list) and len(embedding_vector) > 0:
                job_vector = self._text_to_vector(job_text, len(embedding_vector))
                similarity = self._cosine_similarity(job_vector, embedding_vector)
            else:
                similarity = self._text_similarity(job_text, resume_text)

            scored_candidates.append((candidate, resume, similarity))

        scored_candidates.sort(key=lambda x: x[2], reverse=True)
        
        return [(c, r) for c, r, s in scored_candidates[:TOP_K]]

    def _text_to_vector(self, text: str, dim: int = 384) -> List[float]:
        """将文本转换为向量（简单哈希方案）"""
        import hashlib
        import random
        
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        seed = int.from_bytes(hash_bytes[:4], 'big')
        random.seed(seed)
        
        return [random.uniform(-1.0, 1.0) for _ in range(dim)]

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        if not vec1 or not vec2:
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)

    def _text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（基于词重叠）"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union)

    # ====================================
    # 内部方法：评分计算
    # ====================================
    def _calculate_match_score(self, job_data: Dict, candidate_data: Dict) -> Dict[str, Any]:
        """计算匹配分数（规则评分）"""
        skill_score = self._calculate_skill_score(job_data['required_skills'], candidate_data['skills'])
        project_score = self._calculate_project_score(job_data, candidate_data['projects'])
        experience_score = self._calculate_experience_score(job_data['experience'], candidate_data['work_years'])
        education_score = self._calculate_education_score(job_data['education'], candidate_data['education'])
        other_score = self._calculate_other_score(job_data, candidate_data)

        total_score = (
            skill_score * SCORE_WEIGHTS['skill'] +
            project_score * SCORE_WEIGHTS['project'] +
            experience_score * SCORE_WEIGHTS['experience'] +
            education_score * SCORE_WEIGHTS['education'] +
            other_score * SCORE_WEIGHTS['other']
        )

        details = {
            'skill': {
                'score': skill_score,
                'weight': SCORE_WEIGHTS['skill'],
                'contribution': round(skill_score * SCORE_WEIGHTS['skill'], 2),
                'matched_count': self._count_matched_skills(job_data['required_skills'], candidate_data['skills']),
                'total_required': len(job_data['required_skills'])
            },
            'project': {
                'score': project_score,
                'weight': SCORE_WEIGHTS['project'],
                'contribution': round(project_score * SCORE_WEIGHTS['project'], 2),
                'project_count': len(candidate_data['projects'])
            },
            'experience': {
                'score': experience_score,
                'weight': SCORE_WEIGHTS['experience'],
                'contribution': round(experience_score * SCORE_WEIGHTS['experience'], 2),
                'candidate_years': candidate_data['work_years'],
                'job_requirement': job_data['experience']
            },
            'education': {
                'score': education_score,
                'weight': SCORE_WEIGHTS['education'],
                'contribution': round(education_score * SCORE_WEIGHTS['education'], 2),
                'candidate_education': candidate_data['education'],
                'job_requirement': job_data['education']
            },
            'other': {
                'score': other_score,
                'weight': SCORE_WEIGHTS['other'],
                'contribution': round(other_score * SCORE_WEIGHTS['other'], 2)
            }
        }

        return {
            'total_score': round(total_score, 2),
            'skill_score': round(skill_score, 2),
            'project_score': round(project_score, 2),
            'experience_score': round(experience_score, 2),
            'education_score': round(education_score, 2),
            'other_score': round(other_score, 2),
            'details': details
        }

    def _calculate_skill_score(self, required_skills: List[str], candidate_skills: List[str]) -> float:
        """计算技能匹配分数（权重40%）"""
        if not required_skills:
            return 70.0

        required_lower = [s.lower().strip() for s in required_skills if s.strip()]
        candidate_lower = [s.lower().strip() for s in candidate_skills if s.strip()]

        if not required_lower:
            return 70.0

        matched_count = 0
        for req_skill in required_lower:
            for cand_skill in candidate_lower:
                if req_skill in cand_skill or cand_skill in req_skill:
                    matched_count += 1
                    break

        match_ratio = matched_count / len(required_lower)
        return match_ratio * 100.0

    def _count_matched_skills(self, required_skills: List[str], candidate_skills: List[str]) -> int:
        """计算匹配的技能数量"""
        if not required_skills:
            return 0

        required_lower = [s.lower().strip() for s in required_skills if s.strip()]
        candidate_lower = [s.lower().strip() for s in candidate_skills if s.strip()]

        matched_count = 0
        for req_skill in required_lower:
            for cand_skill in candidate_lower:
                if req_skill in cand_skill or cand_skill in req_skill:
                    matched_count += 1
                    break

        return matched_count

    def _calculate_project_score(self, job_data: Dict, projects: List[Any]) -> float:
        """计算项目匹配分数（权重25%）"""
        if not projects:
            return 30.0

        job_keywords = []
        if job_data.get('title'):
            job_keywords.extend(job_data['title'].lower().split())
        if job_data.get('description'):
            job_keywords.extend(job_data['description'].lower().split())
        if job_data.get('required_skills'):
            job_keywords.extend([s.lower() for s in job_data['required_skills']])

        matched_projects = 0
        for project in projects:
            project_text = ''
            if isinstance(project, dict):
                project_text = json.dumps(project, ensure_ascii=False).lower()
            elif isinstance(project, str):
                project_text = project.lower()

            if project_text:
                for keyword in job_keywords:
                    if keyword in project_text:
                        matched_projects += 1
                        break

        project_count = len(projects)
        match_ratio = matched_projects / project_count if project_count > 0 else 0

        base_score = 50.0
        bonus_score = match_ratio * 50.0

        if project_count >= 3:
            bonus_score += 10.0
        elif project_count >= 1:
            bonus_score += 5.0

        return min(100.0, base_score + bonus_score)

    def _calculate_experience_score(self, experience_requirement: str, candidate_work_years: int) -> float:
        """计算经验匹配分数（权重20%）"""
        if not experience_requirement:
            return 60.0

        import re
        numbers = re.findall(r'\d+', experience_requirement)
        
        if not numbers:
            return 60.0

        if len(numbers) >= 2:
            low, high = int(numbers[0]), int(numbers[1])
            if candidate_work_years >= high:
                return 100.0
            elif candidate_work_years >= low:
                return 80.0
            elif candidate_work_years >= low * 0.5:
                return 50.0
            else:
                return 20.0
        else:
            min_years = int(numbers[0])
            if candidate_work_years >= min_years:
                return 100.0
            elif candidate_work_years >= min_years * 0.7:
                return 70.0
            elif candidate_work_years >= min_years * 0.5:
                return 50.0
            else:
                return 30.0

    def _calculate_education_score(self, education_requirement: str, candidate_education: str) -> float:
        """计算学历匹配分数（权重10%）"""
        if not education_requirement:
            return 70.0

        edu_levels = ['初中', '高中', '中专', '大专', '本科', '硕士', '博士']
        
        def get_level(edu_str):
            if not edu_str:
                return 0
            for i, level in enumerate(edu_levels):
                if level in edu_str:
                    return i + 1
            return 0

        req_level = get_level(education_requirement)
        cand_level = get_level(candidate_education)

        if cand_level >= req_level:
            return 100.0
        elif cand_level == req_level - 1:
            return 70.0
        elif cand_level == req_level - 2:
            return 40.0
        else:
            return 20.0

    def _calculate_other_score(self, job_data: Dict, candidate_data: Dict) -> float:
        """计算其他匹配分数（权重5%）"""
        score = 50.0

        email = candidate_data.get('email', '')
        if email and '@' in email:
            score += 20.0

        phone = candidate_data.get('phone', '')
        if phone and len(phone) >= 11:
            score += 20.0

        if candidate_data.get('projects') and len(candidate_data['projects']) >= 2:
            score += 10.0

        return min(100.0, score)

    # ====================================
    # 内部方法：AI分析
    # ====================================
    def _analyze_with_ai(self, job_data: Dict, candidate_data: Dict, rule_scores: Dict) -> Dict:
        """调用AI进行匹配分析"""
        from services.common.matching_deepseek_service import matching_deepseek_service
        return matching_deepseek_service.analyze_matching(job_data, candidate_data, rule_scores)


matching_service = MatchingService()