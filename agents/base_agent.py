#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agent基类
定义Agent的核心接口：Planner、Executor、Memory、Reflector
"""

import time
import uuid
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod

from core.tool_registry import tool_registry
from core.memory import memory_manager
from core.reflect import get_reflector
from core.logger import agent_logger


class BaseAgent(ABC):
    """Agent基类"""
    
    name: str = "BaseAgent"
    description: str = "基础Agent"
    
    def __init__(self):
        self.tool_registry = tool_registry
        self.memory = memory_manager
        self.session_id = None
        self.trace_id = None
    
    def set_session(self, session_id: Optional[str] = None):
        """设置会话ID"""
        self.session_id = session_id or str(uuid.uuid4())
        self.memory.create_session(self.session_id)
    
    @abstractmethod
    def plan(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """任务拆解：将用户请求分解为可执行的子任务序列"""
        pass
    
    @abstractmethod
    def execute(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """工具调用：根据子任务调用对应Tool，处理返回结果"""
        pass
    
    @abstractmethod
    def reflect(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """结果优化：评估执行结果，必要时重新规划或修正"""
        pass
    
    def run(self, input_data: Dict[str, Any], session_id: Optional[str] = None) -> Dict[str, Any]:
        """执行Agent主流程"""
        start_time = time.time()
        self.trace_id = str(uuid.uuid4())
        self.set_session(session_id)
        
        tool_calls = []
        error = ""
        status = "success"
        
        try:
            tasks = self.plan(input_data)
            self.memory.add_memory(self.session_id, 'plan', tasks)
            
            result = self.execute(tasks)
            tool_calls = result.pop('_tool_calls', [])
            
            improved_result = self.reflect(result)
            
            latency = (time.time() - start_time) * 1000
            tokens_used = sum(tc.get('tokens_used', 0) for tc in tool_calls)
            
            agent_logger.log_agent_call(
                agent_name=self.name,
                input_data=input_data,
                output_data=improved_result,
                tool_calls=tool_calls,
                latency=latency,
                tokens_used=tokens_used,
                error=error,
                status=status,
                trace_id=self.trace_id
            )
            
            return {
                'success': True,
                'result': improved_result,
                'trace_id': self.trace_id,
                'latency': latency,
                'tokens_used': tokens_used
            }
        
        except Exception as e:
            error = str(e)
            status = "failed"
            latency = (time.time() - start_time) * 1000
            
            agent_logger.log_agent_call(
                agent_name=self.name,
                input_data=input_data,
                output_data={},
                tool_calls=tool_calls,
                latency=latency,
                tokens_used=0,
                error=error,
                status=status,
                trace_id=self.trace_id
            )
            
            return {
                'success': False,
                'error': error,
                'trace_id': self.trace_id,
                'latency': latency
            }
    
    def call_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """调用工具"""
        result = self.tool_registry.call_tool(tool_name, **kwargs)
        
        tool_call_record = {
            'tool_name': tool_name,
            'input': kwargs,
            'output': result,
            'success': result.get('success', False)
        }
        
        if 'latency' in result:
            tool_call_record['latency'] = result['latency']
        if 'tokens_used' in result:
            tool_call_record['tokens_used'] = result['tokens_used']
        
        return result, tool_call_record