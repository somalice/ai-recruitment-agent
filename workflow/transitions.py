#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
状态转换实现
实现每个状态节点的具体逻辑
"""

import time
from typing import Dict, Any
from .states import WorkflowState
from .state_machine import StateMachine
from .checkpoint import checkpoint_manager
from core.tool_registry import tool_registry


class ResumeWorkflow:
    """简历处理工作流"""
    
    def __init__(self):
        self.state_machine = StateMachine()
    
    def start_workflow(self, initial_data: Dict[str, Any]) -> str:
        """启动工作流"""
        task_id = self.state_machine.create_task(WorkflowState.UPLOAD)
        self.state_machine.task_states[task_id]['data'] = initial_data
        checkpoint_manager.save_checkpoint(task_id, WorkflowState.UPLOAD, initial_data)
        return task_id
    
    def run_workflow(self, task_id: str) -> Dict[str, Any]:
        """运行工作流直到完成或失败"""
        current_state = self.state_machine.get_current_state(task_id)
        
        while current_state not in [WorkflowState.COMPLETED, WorkflowState.FAILED]:
            result = self._execute_state(task_id, current_state)
            
            if not result.get('success'):
                return {
                    'success': False,
                    'task_id': task_id,
                    'state': current_state.value,
                    'error': result.get('error', '执行失败')
                }
            
            next_state = result.get('next_state')
            if next_state:
                self.state_machine.transition(task_id, next_state, result.get('data', {}))
                checkpoint_manager.save_checkpoint(task_id, next_state, self.state_machine.task_states[task_id]['data'])
            
            current_state = self.state_machine.get_current_state(task_id)
        
        task_data = self.state_machine.task_states.get(task_id, {}).get('data', {})
        
        return {
            'success': True,
            'task_id': task_id,
            'state': current_state.value,
            'data': task_data
        }
    
    def _execute_state(self, task_id: str, state: WorkflowState) -> Dict[str, Any]:
        """执行指定状态"""
        handlers = {
            WorkflowState.UPLOAD: self._handle_upload,
            WorkflowState.OCR: self._handle_ocr,
            WorkflowState.PARSE: self._handle_parse,
            WorkflowState.EMBED: self._handle_embed,
            WorkflowState.RETRIEVE: self._handle_retrieve,
            WorkflowState.SCORE: self._handle_score,
            WorkflowState.INTERVIEW: self._handle_interview,
            WorkflowState.EVALUATION: self._handle_evaluation,
        }
        
        handler = handlers.get(state)
        if not handler:
            return {'success': False, 'error': f'未实现状态处理器: {state.value}'}
        
        return handler(task_id)
    
    def _handle_upload(self, task_id: str) -> Dict[str, Any]:
        """处理上传状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        
        file_bytes = task_data.get('file_bytes')
        file_type = task_data.get('file_type', 'pdf')
        resume_text = task_data.get('raw_text', '')
        
        if file_bytes:
            return {'success': True, 'next_state': WorkflowState.OCR}
        elif resume_text:
            return {'success': True, 'next_state': WorkflowState.PARSE}
        else:
            return {'success': False, 'error': '缺少简历数据'}
    
    def _handle_ocr(self, task_id: str) -> Dict[str, Any]:
        """处理OCR状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        
        file_bytes = task_data.get('file_bytes')
        file_type = task_data.get('file_type', 'pdf')
        
        if not file_bytes:
            return {'success': False, 'error': '缺少文件数据'}
        
        result = tool_registry.call_tool('ocr', file_bytes=file_bytes, file_type=file_type)
        
        if not result.get('success'):
            return {'success': False, 'next_state': WorkflowState.FAILED, 'error': result.get('error')}
        
        return {
            'success': True,
            'next_state': WorkflowState.PARSE,
            'data': {
                'raw_text': result.get('text_content', ''),
                'ocr_confidence': result.get('confidence', 0.0)
            }
        }
    
    def _handle_parse(self, task_id: str) -> Dict[str, Any]:
        """处理解析状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        raw_text = task_data.get('raw_text', '')
        
        if not raw_text or len(raw_text.strip()) < 10:
            return {'success': False, 'next_state': WorkflowState.FAILED, 'error': '简历内容过短'}
        
        result = tool_registry.call_tool('resume_parser', raw_text=raw_text)
        
        if not result.get('success'):
            return {'success': False, 'next_state': WorkflowState.FAILED, 'error': result.get('error')}
        
        return {
            'success': True,
            'next_state': WorkflowState.EMBED,
            'data': {
                'resume_info': result
            }
        }
    
    def _handle_embed(self, task_id: str) -> Dict[str, Any]:
        """处理嵌入状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        resume_info = task_data.get('resume_info', {})
        
        return {
            'success': True,
            'next_state': WorkflowState.RETRIEVE,
            'data': {
                'embedded': True
            }
        }
    
    def _handle_retrieve(self, task_id: str) -> Dict[str, Any]:
        """处理检索状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        target_position = task_data.get('target_position', '')
        
        if not target_position:
            return {'success': True, 'next_state': WorkflowState.SCORE}
        
        result = tool_registry.call_tool('vector_search', query=target_position, top_k=3)
        
        return {
            'success': True,
            'next_state': WorkflowState.SCORE,
            'data': {
                'retrieved_documents': result.get('documents', []),
                'retrieved_scores': result.get('scores', [])
            }
        }
    
    def _handle_score(self, task_id: str) -> Dict[str, Any]:
        """处理评分状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        resume_info = task_data.get('resume_info', {})
        target_position = task_data.get('target_position', '')
        
        if not target_position:
            return {'success': False, 'next_state': WorkflowState.FAILED, 'error': '缺少目标岗位'}
        
        result = tool_registry.call_tool('scoring', resume_info=resume_info, target_position=target_position)
        
        if not result.get('success'):
            return {'success': False, 'next_state': WorkflowState.FAILED, 'error': result.get('error')}
        
        recommendation = result.get('recommendation', '建议进一步评估')
        
        if recommendation == '推荐面试':
            next_state = WorkflowState.INTERVIEW
        else:
            next_state = WorkflowState.EVALUATION
        
        return {
            'success': True,
            'next_state': next_state,
            'data': {
                'score_result': result
            }
        }
    
    def _handle_interview(self, task_id: str) -> Dict[str, Any]:
        """处理面试状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        resume_info = task_data.get('resume_info', {})
        target_position = task_data.get('target_position', '')
        score_result = task_data.get('score_result', {})
        
        interview_questions = score_result.get('interview_questions', [])
        
        return {
            'success': True,
            'next_state': WorkflowState.EVALUATION,
            'data': {
                'interview_questions': interview_questions
            }
        }
    
    def _handle_evaluation(self, task_id: str) -> Dict[str, Any]:
        """处理评估状态"""
        task_data = self.state_machine.task_states[task_id]['data']
        
        return {
            'success': True,
            'next_state': WorkflowState.COMPLETED,
            'data': {
                'evaluated': True
            }
        }
    
    def resume_workflow(self, task_id: str) -> Dict[str, Any]:
        """从检查点恢复工作流"""
        checkpoint = checkpoint_manager.load_checkpoint(task_id)
        
        if not checkpoint:
            return {'success': False, 'error': '未找到检查点'}
        
        self.state_machine.create_task(checkpoint['state'])
        self.state_machine.task_states[task_id] = {
            'task_id': task_id,
            'current_state': checkpoint['state'],
            'history': [],
            'data': checkpoint.get('data', {}),
            'created_at': checkpoint.get('timestamp', time.time()),
            'updated_at': time.time()
        }
        
        return self.run_workflow(task_id)


resume_workflow = ResumeWorkflow()