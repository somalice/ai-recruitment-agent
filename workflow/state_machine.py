#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
状态机核心逻辑
"""

import time
import uuid
from typing import Dict, Any, Optional, Callable
from .states import WorkflowState, WorkflowDefinition


class StateMachine:
    """状态机"""
    
    def __init__(self, workflow_def: Optional[WorkflowDefinition] = None):
        self.workflow_def = workflow_def or WorkflowDefinition()
        self.task_states: Dict[str, Dict[str, Any]] = {}
    
    def create_task(self, initial_state: WorkflowState = WorkflowState.UPLOAD) -> str:
        """创建任务"""
        task_id = str(uuid.uuid4())
        self.task_states[task_id] = {
            'task_id': task_id,
            'current_state': initial_state,
            'history': [],
            'data': {},
            'created_at': time.time(),
            'updated_at': time.time()
        }
        return task_id
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        return self.task_states.get(task_id)
    
    def get_current_state(self, task_id: str) -> Optional[WorkflowState]:
        """获取当前状态"""
        task = self.get_task(task_id)
        return task['current_state'] if task else None
    
    def transition(self, task_id: str, to_state: WorkflowState, data: Dict[str, Any] = None) -> bool:
        """执行状态转换"""
        task = self.get_task(task_id)
        if not task:
            return False
        
        from_state = task['current_state']
        
        if not self.workflow_def.can_transition(from_state, to_state):
            return False
        
        task['history'].append({
            'state': from_state.value,
            'timestamp': time.time(),
            'data': task.get('data', {}).copy()
        })
        
        task['current_state'] = to_state
        if data:
            task['data'].update(data)
        task['updated_at'] = time.time()
        
        return True
    
    def execute_state(self, task_id: str, executor: Callable) -> Dict[str, Any]:
        """执行当前状态的处理函数"""
        task = self.get_task(task_id)
        if not task:
            return {'success': False, 'error': '任务不存在'}
        
        current_state = task['current_state']
        
        try:
            result = executor(task_id, current_state, task.get('data', {}))
            return result
        except Exception as e:
            self.transition(task_id, WorkflowState.FAILED, {'error': str(e)})
            return {'success': False, 'error': str(e)}