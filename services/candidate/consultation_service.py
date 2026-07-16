#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
咨询服务
负责请求校验、会话管理、调用ConsultationAgent、保存会话记录
"""

from typing import Dict, Optional
from .conversation_manager import conversation_manager


class ConsultationService:
    """咨询服务"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._agent = None
        return cls._instance
    
    def _get_agent(self):
        """获取咨询Agent"""
        if self._agent is None:
            from agents.consultation_agent import ConsultationAgent
            self._agent = ConsultationAgent()
        return self._agent
    
    def validate_request(self, data: Dict) -> Dict:
        """校验请求参数"""
        errors = []
        
        if not data:
            errors.append('请求数据不能为空')
            return {'valid': False, 'errors': errors}
        
        question = data.get('question', '').strip()
        if not question:
            errors.append('问题不能为空')
        
        if len(question) > 500:
            errors.append('问题长度不能超过500字符')
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'question': question
        }
    
    def chat(self, question: str, session_id: Optional[str] = None, 
             candidate_id: Optional[int] = None) -> Dict:
        """处理聊天请求"""
        session_id = conversation_manager.get_session_id(session_id)
        
        agent = self._get_agent()
        result = agent.run({
            'question': question
        }, session_id=session_id)
        
        if result.get('success'):
            agent_result = result.get('result', {})
            answer = agent_result.get('answer', '')
            has_context = agent_result.get('has_context', False)
            trace_id = result.get('trace_id', '')
            
            conversation_manager.save_conversation(
                session_id=session_id,
                question=question,
                answer=answer,
                has_context=has_context,
                trace_id=trace_id,
                candidate_id=candidate_id
            )
            
            return {
                'success': True,
                'answer': answer,
                'has_context': has_context,
                'session_id': session_id,
                'trace_id': trace_id,
                'latency': result.get('latency', 0),
                'tokens_used': result.get('tokens_used', 0)
            }
        else:
            return {
                'success': False,
                'error': result.get('error', 'Agent调用失败'),
                'session_id': session_id,
                'trace_id': result.get('trace_id', '')
            }
    
    def get_session_history(self, session_id: str) -> Dict:
        """获取会话历史"""
        history = conversation_manager.get_session_history(session_id)
        return {
            'success': True,
            'session_id': session_id,
            'history': history,
            'count': len(history)
        }
    
    def create_new_session(self) -> Dict:
        """创建新会话"""
        session_id = conversation_manager.generate_session_id()
        return {
            'success': True,
            'session_id': session_id,
            'message': '新会话已创建'
        }


consultation_service = ConsultationService()