#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate面试服务
负责：检查Resume、开始面试、生成问题、记录回答、结束面试
"""

import json
from datetime import datetime

from models.base_model import db
from models.resume import Resume
from models.interview import InterviewSession, InterviewMessage
from agents.interview_agent import InterviewAgent
from services.workflow.candidate_workflow_service import candidate_workflow_service


class InterviewService:
    
    QUESTION_TYPES = [
        {'phase': '背景了解', 'type': '工作背景', 'count': 2},
        {'phase': '项目深挖', 'type': '项目经历', 'count': 3},
        {'phase': '技术能力', 'type': '技术问题', 'count': 2},
        {'phase': '综合能力', 'type': '综合问题', 'count': 1}
    ]
    
    TOTAL_QUESTIONS = 8
    
    def __init__(self):
        self.interview_agent = InterviewAgent()
    
    def check_available_resume(self, candidate_id):
        """获取候选人最近解析完成的简历列表（最多5份）"""
        completed_resumes = Resume.get_by_candidate_status(candidate_id, Resume.STATUS_COMPLETED)
        completed_resumes.sort(key=lambda r: r.created_at, reverse=True)
        
        resume_list = []
        for resume in completed_resumes[:5]:
            skills = []
            try:
                skills = json.loads(resume.skills) if resume.skills else []
            except:
                pass
            
            resume_list.append({
                'id': resume.id,
                'file_name': resume.file_name,
                'status': resume.status,
                'created_at': resume.created_at.isoformat() if resume.created_at else '',
                'skills': skills,
                'work_years': resume.work_years or 0
            })
        
        return {
            'success': True,
            'has_resume': len(resume_list) > 0,
            'resumes': resume_list
        }
    
    def check_active_interview(self, candidate_id):
        """检查是否有进行中的面试会话"""
        InterviewSession.check_and_expire_sessions()
        
        active_session = InterviewSession.get_active_session(candidate_id)
        if not active_session:
            return {'success': True, 'has_active': False}
        
        resume = Resume.get_by_id(active_session.resume_id)
        answered_count = InterviewMessage.query.filter_by(
            session_id=active_session.id,
            role=InterviewMessage.ROLE_USER
        ).count()
        
        return {
            'success': True,
            'has_active': True,
            'session': {
                'id': active_session.id,
                'status': active_session.status,
                'current_question_no': active_session.current_question_no,
                'total_questions': active_session.total_questions,
                'answered_count': answered_count,
                'resume_file_name': resume.file_name if resume else '',
                'started_at': active_session.started_at.isoformat() if active_session.started_at else None,
                'last_active_time': active_session.last_active_time.isoformat() if active_session.last_active_time else None,
                'conversation_summary': active_session.conversation_summary or ''
            }
        }
    
    def heartbeat(self, session_id, candidate_id):
        """更新面试活跃时间"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        session.update(last_active_time=datetime.now())
        
        return {'success': True}
    
    def resume_interview(self, candidate_id, session_id):
        """恢复进行中的面试"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        if session.status not in [InterviewSession.STATUS_ONGOING, InterviewSession.STATUS_IN_PROGRESS]:
            return {'success': False, 'error': '该面试已结束或未开始'}
        
        session.update(
            status=InterviewSession.STATUS_ONGOING,
            last_active_time=datetime.now()
        )
        
        current_no = session.current_question_no
        question = InterviewMessage.query.filter_by(
            session_id=session_id,
            question_no=current_no,
            role=InterviewMessage.ROLE_ASSISTANT
        ).first()
        
        messages = InterviewMessage.get_by_session(session_id)
        chat_messages = []
        for msg in messages:
            chat_messages.append({
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'question_no': msg.question_no,
                'question_type': msg.question_type,
                'created_at': msg.created_at.isoformat() if msg.created_at else None
            })
        
        resume = Resume.get_by_id(session.resume_id)
        
        return {
            'success': True,
            'session_id': session_id,
            'resume_id': session.resume_id,
            'total_questions': session.total_questions,
            'current_question_no': current_no,
            'status': session.status,
            'question': {
                'type': question.question_type,
                'content': question.content
            } if question else None,
            'messages': chat_messages,
            'resume_file_name': resume.file_name if resume else '',
            'conversation_summary': session.conversation_summary or ''
        }
    
    def start_interview(self, candidate_id, resume_id):
        """开始面试"""
        if not resume_id:
            return {'success': False, 'error': '请先选择简历'}
        
        resume = Resume.get_by_id(resume_id)
        if not resume or resume.status != Resume.STATUS_COMPLETED:
            return {'success': False, 'error': '简历不存在或未解析完成'}
        
        if resume.candidate_id != candidate_id:
            return {'success': False, 'error': '无权使用该简历'}
        
        InterviewSession.check_and_expire_sessions()
        
        active_session = InterviewSession.get_active_session(candidate_id)
        if active_session:
            return {
                'success': False,
                'error': '已有进行中的面试，请先完成或结束当前面试',
                'session_id': active_session.id
            }
        
        session = InterviewSession(
            candidate_id=candidate_id,
            resume_id=resume_id,
            status=InterviewSession.STATUS_WAITING,
            current_question_no=0,
            total_questions=self.TOTAL_QUESTIONS,
            last_active_time=datetime.now()
        )
        session.save()
        
        print(f"[InterviewService] 面试会话创建成功: session_id={session.id}, candidate_id={candidate_id}, resume_id={resume_id}")
        
        first_question = self._generate_first_question(resume, session.id)
        
        session.update(
            status=InterviewSession.STATUS_ONGOING,
            current_question_no=1,
            started_at=datetime.now(),
            last_active_time=datetime.now(),
            last_question=first_question.get('content', '')
        )
        
        try:
            candidate_workflow_service.update_interview_stage(candidate_id, 'ongoing')
            print(f"[InterviewService] Workflow更新: interview_stage=ongoing, candidate_id={candidate_id}")
        except Exception as e:
            print(f"[InterviewService] Workflow更新失败: {str(e)}")
        
        return {
            'success': True,
            'session_id': session.id,
            'resume_id': resume_id,
            'total_questions': self.TOTAL_QUESTIONS,
            'current_question_no': 1,
            'question': first_question
        }
    
    def _generate_first_question(self, resume, session_id):
        """生成第一道面试问题"""
        resume_info = self._build_resume_info(resume)
        
        try:
            question = self.interview_agent.generate_next_question(
                resume_info=resume_info,
                question_no=1,
                total_questions=self.TOTAL_QUESTIONS
            )
            
            if not question:
                question = self._generate_fallback_next_question(resume_info, 1)
            
            phase_info = self._get_phase_info(1)
            
            msg = InterviewMessage(
                session_id=session_id,
                question_no=1,
                question_type=question.get('type', phase_info['type']),
                role=InterviewMessage.ROLE_ASSISTANT,
                content=question.get('content', '')
            )
            msg.save()
            
            print(f"[InterviewService] 成功生成第1题")
            return question
        
        except Exception as e:
            print(f"[InterviewService] 生成第1题失败: {str(e)}")
            return self._generate_fallback_next_question(resume_info, 1)
    
    def _generate_questions(self, resume, session_id):
        """根据简历生成10道面试问题（四阶段）"""
        resume_info = self._build_resume_info(resume)
        
        try:
            agent_result = self.interview_agent.execute_interview(resume_info, question_count=self.TOTAL_QUESTIONS)
            
            if agent_result.get('success') and agent_result.get('questions'):
                questions = agent_result['questions']
            else:
                questions = self._generate_fallback_questions(resume_info)
            
            if len(questions) != self.TOTAL_QUESTIONS:
                questions = questions[:self.TOTAL_QUESTIONS]
                while len(questions) < self.TOTAL_QUESTIONS:
                    questions.append(self._generate_extra_question(resume_info, len(questions) + 1))
            
            for idx, question in enumerate(questions):
                phase_info = self._get_phase_info(idx + 1)
                msg = InterviewMessage(
                    session_id=session_id,
                    question_no=idx + 1,
                    question_type=question.get('type', phase_info['type']),
                    role=InterviewMessage.ROLE_ASSISTANT,
                    content=question.get('content', '')
                )
                msg.save()
            
            print(f"[InterviewService] 成功生成 {len(questions)} 道面试问题")
            return questions
        
        except Exception as e:
            print(f"[InterviewService] 生成问题失败: {str(e)}")
            return self._generate_fallback_questions(resume_info)
    
    def _get_phase_info(self, question_no):
        """根据问题序号获取阶段信息"""
        current = 0
        for phase in self.QUESTION_TYPES:
            current += phase['count']
            if question_no <= current:
                return phase
        return self.QUESTION_TYPES[-1]
    
    def _generate_extra_question(self, resume_info, question_no):
        """生成额外问题"""
        phase_info = self._get_phase_info(question_no)
        phase = phase_info['phase']
        
        if phase == '背景了解':
            return {
                'type': '工作背景',
                'content': '请介绍您在职业生涯中遇到的最大挑战是什么？'
            }
        elif phase == '项目深挖':
            projects = resume_info.get('projects', [])
            if projects:
                return {
                    'type': '项目经历',
                    'content': '请谈谈您在项目中的技术选型思考过程。'
                }
            return {
                'type': '项目经历',
                'content': '请描述一个您参与的团队协作项目。'
            }
        elif phase == '技术能力':
            skills = resume_info.get('skills', [])
            if skills:
                return {
                    'type': '技术问题',
                    'content': f'您掌握{skills[0]}，请谈谈您在实际项目中的应用经验。'
                }
            return {
                'type': '技术问题',
                'content': '请谈谈您对技术架构设计的理解。'
            }
        else:
            return {
                'type': '综合问题',
                'content': '您未来3-5年的职业规划是什么？'
            }
    
    def _build_resume_info(self, resume):
        """构建简历信息字典"""
        skills = []
        projects = []
        work_exp = []
        
        try:
            skills = json.loads(resume.skills) if resume.skills else []
        except:
            pass
        
        try:
            projects = json.loads(resume.projects) if resume.projects else []
        except:
            pass
        
        try:
            work_exp = json.loads(resume.work_experience) if resume.work_experience else []
        except:
            pass
        
        return {
            'name': resume.name or '',
            'work_years': resume.work_years or 0,
            'skills': skills,
            'projects': projects,
            'work_experience': work_exp,
            'education': resume.education or '',
            'raw_text': resume.raw_text or ''
        }
    
    def _generate_fallback_questions(self, resume_info):
        """生成备用问题（当Agent调用失败时）"""
        questions = []
        
        questions.append({
            'type': '自我介绍',
            'content': '请做一个简短的自我介绍，包括您的工作经历、核心技能和职业目标。'
        })
        
        questions.append({
            'type': '工作经历',
            'content': '请介绍您最近一份工作的职责和主要成就。'
        })
        
        project_desc = resume_info.get('projects', [])
        if project_desc:
            project_names = [p.get('name', '') for p in project_desc if isinstance(p, dict)]
            project_list = ', '.join(project_names[:3])
            questions.append({
                'type': '项目经历',
                'content': f'您在简历中提到了项目：{project_list}。请选择一个您认为最有代表性的项目，详细介绍您的角色、技术栈和取得的成果。'
            })
        else:
            questions.append({
                'type': '项目经历',
                'content': '请介绍一个您参与过的最具挑战性的项目，以及您在其中的贡献。'
            })
        
        skills_list = ', '.join(resume_info.get('skills', [])[:5])
        if skills_list:
            questions.append({
                'type': '技术问题',
                'content': f'您的技能包括：{skills_list}。请深入谈谈您对其中一项核心技术的理解和实践经验。'
            })
        else:
            questions.append({
                'type': '技术问题',
                'content': '请谈谈您最擅长的技术领域，以及您是如何保持技术能力持续提升的。'
            })
        
        questions.append({
            'type': '场景问题',
            'content': '假设您在项目中遇到了一个技术难题，团队成员意见分歧，您会如何处理？请举例说明。'
        })
        
        questions.append({
            'type': '候选人提问',
            'content': '您对本次面试或我们公司有什么问题想问吗？'
        })
        
        return questions
    
    def submit_answer(self, session_id, candidate_id, question_no, answer):
        """提交回答"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        if session.status not in [InterviewSession.STATUS_ONGOING, InterviewSession.STATUS_IN_PROGRESS]:
            return {'success': False, 'error': '面试已结束'}
        
        if question_no != session.current_question_no:
            return {'success': False, 'error': f'请先回答第 {session.current_question_no} 题'}
        
        answer_msg = InterviewMessage(
            session_id=session_id,
            question_no=question_no,
            question_type=self._get_current_question_type(session_id, question_no),
            role=InterviewMessage.ROLE_USER,
            content=answer.strip()
        )
        answer_msg.save()
        
        print(f"[InterviewService] 回答保存成功: session_id={session_id}, question_no={question_no}")
        
        conversation_history = self._get_conversation_history(session_id)
        resume_info = self._get_resume_info(session)
        conversation_summary = self._generate_conversation_summary(conversation_history, question_no)
        
        update_data = {
            'last_active_time': datetime.now(),
            'last_answer': answer.strip()
        }
        
        if conversation_summary:
            update_data['conversation_summary'] = conversation_summary
        
        if question_no >= session.total_questions:
            update_data.update({
                'status': InterviewSession.STATUS_COMPLETED,
                'current_question_no': question_no,
                'finished_at': datetime.now()
            })
            session.update(**update_data)
            return {
                'success': True,
                'session_id': session_id,
                'question_no': question_no,
                'is_last': True,
                'message': '面试已完成'
            }
        
        session.update(**update_data)
        
        followup_count = self._get_followup_count(session_id, question_no)
        
        if followup_count < 1:
            followup_result = self._generate_followup(session, question_no, answer, conversation_history, conversation_summary)
            
            if followup_result['success']:
                followup_msg = InterviewMessage(
                    session_id=session_id,
                    question_no=question_no,
                    question_type='追问',
                    role=InterviewMessage.ROLE_ASSISTANT,
                    content=followup_result['followup']
                )
                followup_msg.save()
                
                return {
                    'success': True,
                    'session_id': session_id,
                    'question_no': question_no,
                    'is_last': False,
                    'is_followup': True,
                    'question': {
                        'type': '追问',
                        'content': followup_result['followup']
                    }
                }
        
        next_question = self._generate_next_question(session, question_no, answer, conversation_history, conversation_summary, resume_info)
        
        session.update(
            current_question_no=question_no + 1,
            last_active_time=datetime.now(),
            last_question=next_question.get('content', '')
        )
        
        return {
            'success': True,
            'session_id': session_id,
            'question_no': question_no + 1,
            'is_last': False,
            'is_followup': False,
            'question': next_question
        }
    
    def _get_followup_count(self, session_id, question_no):
        """获取当前问题的追问次数"""
        count = InterviewMessage.query.filter_by(
            session_id=session_id,
            question_no=question_no,
            question_type='追问',
            role=InterviewMessage.ROLE_ASSISTANT
        ).count()
        return count
    
    def _get_current_question_type(self, session_id, question_no):
        """获取当前问题类型"""
        question = InterviewMessage.query.filter_by(
            session_id=session_id,
            question_no=question_no,
            role=InterviewMessage.ROLE_ASSISTANT
        ).first()
        if question:
            return question.question_type
        phase_info = self._get_phase_info(question_no)
        return phase_info['type']
    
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
    
    def _get_resume_info(self, session):
        """获取简历信息"""
        resume = Resume.get_by_id(session.resume_id)
        if resume:
            return self._build_resume_info(resume)
        return {}
    
    def _generate_conversation_summary(self, conversation_history, question_no):
        """生成对话摘要（每回答2题）"""
        if question_no % 2 != 0:
            return ''
        
        try:
            summary = self.interview_agent.generate_conversation_summary(conversation_history)
            return summary
        except Exception as e:
            print(f"[InterviewService] 生成对话摘要失败: {str(e)}")
            return ''
    
    def _generate_next_question(self, session, question_no, answer, conversation_history, conversation_summary, resume_info):
        """根据历史对话动态生成下一题"""
        next_no = question_no + 1
        
        try:
            question = self.interview_agent.generate_next_question(
                resume_info=resume_info,
                question_no=next_no,
                total_questions=self.TOTAL_QUESTIONS,
                conversation_history=conversation_history,
                conversation_summary=conversation_summary
            )
            
            if question:
                phase_info = self._get_phase_info(next_no)
                
                msg = InterviewMessage(
                    session_id=session.id,
                    question_no=next_no,
                    question_type=question.get('type', phase_info['type']),
                    role=InterviewMessage.ROLE_ASSISTANT,
                    content=question.get('content', '')
                )
                msg.save()
                
                return question
        except Exception as e:
            print(f"[InterviewService] 动态生成问题失败: {str(e)}")
        
        return self._generate_fallback_next_question(resume_info, next_no)
    
    def _generate_fallback_next_question(self, resume_info, question_no):
        """生成备用下一题"""
        phase_info = self._get_phase_info(question_no)
        phase = phase_info['phase']
        
        if phase == '背景了解':
            return {
                'type': '工作背景',
                'content': '请介绍您在职业生涯中遇到的最大挑战是什么？'
            }
        elif phase == '项目深挖':
            projects = resume_info.get('projects', [])
            if projects:
                project_names = [p.get('name', '') for p in projects if isinstance(p, dict)]
                if project_names:
                    return {
                        'type': '项目经历',
                        'content': f'您在项目{project_names[0]}中负责了什么？请详细描述您的技术实现方案。'
                    }
            return {
                'type': '项目经历',
                'content': '请描述一个您参与的团队协作项目，以及您在其中的贡献。'
            }
        elif phase == '技术能力':
            skills = resume_info.get('skills', [])
            if skills:
                return {
                    'type': '技术问题',
                    'content': f'您掌握{skills[0]}，请谈谈您在实际项目中的应用经验和最佳实践。'
                }
            return {
                'type': '技术问题',
                'content': '请谈谈您对技术架构设计的理解，以及如何保证系统的可扩展性。'
            }
        else:
            return {
                'type': '综合问题',
                'content': '您未来3-5年的职业规划是什么？'
            }
    
    def _generate_followup(self, session, question_no, answer, conversation_history=None, conversation_summary=None):
        """根据回答生成追问"""
        resume = Resume.get_by_id(session.resume_id)
        if not resume:
            return {'success': False}
        
        resume_info = self._build_resume_info(resume)
        
        current_question = InterviewMessage.query.filter_by(
            session_id=session.id,
            question_no=question_no,
            role=InterviewMessage.ROLE_ASSISTANT
        ).first()
        
        if not current_question or len(answer) < 10:
            return {'success': False}
        
        try:
            followup = self.interview_agent.generate_followup(
                resume_info=resume_info,
                question=current_question.content,
                answer=answer,
                question_no=question_no,
                conversation_history=conversation_history,
                conversation_summary=conversation_summary
            )
            
            if followup and len(followup) > 10:
                return {'success': True, 'followup': followup}
            
            return {'success': False}
        except Exception as e:
            print(f"[InterviewService] 生成追问失败: {str(e)}")
            return {'success': False}
    
    def get_current_question(self, session_id, candidate_id):
        """获取当前问题"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        if session.status == InterviewSession.STATUS_COMPLETED:
            return {
                'success': True,
                'session_id': session_id,
                'status': 'completed',
                'current_question_no': session.current_question_no,
                'total_questions': session.total_questions,
                'question': None
            }
        
        current_no = session.current_question_no
        question = InterviewMessage.query.filter_by(
            session_id=session_id,
            question_no=current_no,
            role=InterviewMessage.ROLE_ASSISTANT
        ).first()
        
        return {
            'success': True,
            'session_id': session_id,
            'status': session.status,
            'current_question_no': current_no,
            'total_questions': session.total_questions,
            'question': {
                'type': question.question_type,
                'content': question.content
            } if question else None
        }
    
    def end_interview(self, session_id, candidate_id):
        """结束面试"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        session.update(
            status=InterviewSession.STATUS_COMPLETED,
            finished_at=datetime.now()
        )
        
        try:
            candidate_workflow_service.update_interview_stage(candidate_id, 'completed')
            print(f"[InterviewService] Workflow更新: interview_stage=completed, candidate_id={candidate_id}")
        except Exception as e:
            print(f"[InterviewService] Workflow更新失败: {str(e)}")
        
        print(f"[InterviewService] 面试结束: session_id={session_id}")
        
        return {
            'success': True,
            'session_id': session_id,
            'message': '面试已结束'
        }
    
    def get_session_details(self, session_id, candidate_id):
        """获取会话详情"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        messages = InterviewMessage.get_by_session(session_id)
        
        chat_messages = []
        for msg in messages:
            chat_messages.append({
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'question_no': msg.question_no,
                'question_type': msg.question_type,
                'created_at': msg.created_at.isoformat() if msg.created_at else None
            })
        
        return {
            'success': True,
            'session': {
                'id': session.id,
                'status': session.status,
                'current_question_no': session.current_question_no,
                'total_questions': session.total_questions,
                'started_at': session.started_at.isoformat() if session.started_at else None,
                'finished_at': session.finished_at.isoformat() if session.finished_at else None,
                'created_at': session.created_at.isoformat() if session.created_at else None,
                'resume_id': session.resume_id
            },
            'messages': chat_messages
        }
    
    def get_candidate_interviews(self, candidate_id):
        """获取候选人所有面试记录"""
        sessions = InterviewSession.get_by_candidate(candidate_id)
        
        result = []
        for session in sessions:
            answered_count = InterviewMessage.query.filter_by(
                session_id=session.id,
                role=InterviewMessage.ROLE_USER
            ).count()
            
            resume = Resume.get_by_id(session.resume_id)
            
            result.append({
                'id': session.id,
                'status': session.status,
                'current_question_no': session.current_question_no,
                'total_questions': session.total_questions,
                'answered_count': answered_count,
                'resume_file_name': resume.file_name if resume else '',
                'started_at': session.started_at.isoformat() if session.started_at else None,
                'finished_at': session.finished_at.isoformat() if session.finished_at else None,
                'created_at': session.created_at.isoformat()
            })
        
        return {'success': True, 'interviews': result}
    
    def delete_interview(self, session_id, candidate_id):
        """删除面试记录"""
        session = InterviewSession.get_by_id(session_id)
        
        if not session:
            return {'success': False, 'error': '面试会话不存在'}
        
        if session.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问此会话'}
        
        db.session.delete(session)
        db.session.commit()
        
        print(f"[InterviewService] 面试记录删除成功: session_id={session_id}")
        
        return {
            'success': True,
            'session_id': session_id,
            'message': '面试记录已删除'
        }


interview_service = InterviewService()