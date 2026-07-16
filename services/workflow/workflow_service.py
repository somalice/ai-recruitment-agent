#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流服务
提供工作流编排和业务逻辑服务
"""

import json
from typing import Dict, Any, Optional
from workflow.transitions import resume_workflow
from core.tool_registry import tool_registry
from models.candidate import Candidate
from models.job import Job
from models.score import Score
from models.interview import Interview


class WorkflowService:
    """工作流服务"""
    
    def process_resume(self, file_bytes: Optional[bytes] = None, 
                      file_type: str = 'pdf', 
                      resume_text: str = '', 
                      target_position: str = '') -> Dict[str, Any]:
        """处理简历完整流程"""
        initial_data = {
            'file_bytes': file_bytes,
            'file_type': file_type,
            'raw_text': resume_text,
            'target_position': target_position
        }
        
        task_id = resume_workflow.start_workflow(initial_data)
        result = resume_workflow.run_workflow(task_id)
        
        if result.get('success') and result.get('state') == 'completed':
            data = result.get('data', {})
            
            self._save_to_database(data, target_position)
            
            return {
                'success': True,
                'task_id': task_id,
                'candidate': data.get('resume_info', {}),
                'analysis': data.get('score_result', {}),
                'interview_questions': data.get('interview_questions', [])
            }
        
        return {
            'success': False,
            'task_id': task_id,
            'error': result.get('error', '处理失败')
        }
    
    def _save_to_database(self, data: Dict[str, Any], target_position: str) -> None:
        """保存结果到数据库"""
        try:
            resume_info = data.get('resume_info', {})
            score_result = data.get('score_result', {})
            
            if not resume_info or not resume_info.get('name'):
                return
            
            candidate = Candidate(
                name=resume_info.get('name', '未识别'),
                phone=resume_info.get('phone', ''),
                email=resume_info.get('email', ''),
                work_years=resume_info.get('work_years', 0),
                skills=json.dumps(resume_info.get('skills', []), ensure_ascii=False),
                education=resume_info.get('education', ''),
                projects=json.dumps(resume_info.get('projects', []), ensure_ascii=False),
                resume_text=resume_info.get('raw_text', ''),
                status='processed'
            )
            candidate.save()
            
            job = Job.get_by_title(target_position)
            if not job:
                job = Job(
                    title=target_position,
                    type=self._detect_position_type(target_position),
                    description=f'目标岗位: {target_position}'
                )
                job.save()
            
            if score_result:
                score = Score(
                    candidate_id=candidate.id,
                    job_id=job.id,
                    total_score=score_result.get('score', 0),
                    skill_match=score_result.get('skill_match', ''),
                    project_match=score_result.get('project_match', ''),
                    experience_match=score_result.get('experience_match', ''),
                    education_match=score_result.get('education_match', ''),
                    matched_skills=json.dumps(score_result.get('matched_skills', []), ensure_ascii=False),
                    advantages=json.dumps(score_result.get('advantages', []), ensure_ascii=False),
                    disadvantages=json.dumps(score_result.get('disadvantages', []), ensure_ascii=False),
                    risk_points=json.dumps(score_result.get('risk_points', []), ensure_ascii=False),
                    recommendation=score_result.get('recommendation', '建议进一步评估'),
                    overall_summary=score_result.get('overall_summary', '')
                )
                score.save()
                
                if score_result.get('recommendation') == '推荐面试':
                    interview = Interview(
                        candidate_id=candidate.id,
                        job_id=job.id,
                        status='scheduled',
                        questions=json.dumps(score_result.get('interview_questions', []), ensure_ascii=False)
                    )
                    interview.save()
        
        except Exception as e:
            pass
    
    def _detect_position_type(self, target_position: str) -> str:
        """检测岗位类型"""
        position_lower = target_position.lower()
        
        position_types = {
            'python': ['python', '后端', 'backend', 'server', 'api'],
            'ai': ['ai', '机器学习', '深度学习', 'ml', 'deep learning', '算法'],
            'data': ['数据', '数据分析', 'data analyst', 'data analysis', 'bi']
        }
        
        for pos_type, keywords in position_types.items():
            for keyword in keywords:
                if keyword in position_lower:
                    return pos_type
        
        return 'general'


workflow_service = WorkflowService()