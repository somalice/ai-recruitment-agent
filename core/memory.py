#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上下文记忆模块
管理Agent的对话历史和任务状态
"""

import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime


class MemoryItem:
    """记忆项"""
    
    def __init__(self, key: str, value: Any, timestamp: Optional[datetime] = None):
        self.key = key
        self.value = value
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'key': self.key,
            'value': self.value,
            'timestamp': self.timestamp.isoformat()
        }


class MemoryManager:
    """上下文记忆管理器"""
    
    def __init__(self, memory_size: int = 100):
        self.memory_size = memory_size
        self.memory: Dict[str, List[MemoryItem]] = {}
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """创建会话"""
        if not session_id:
            session_id = str(uuid.uuid4())
        if session_id not in self.memory:
            self.memory[session_id] = []
        return session_id
    
    def add_memory(self, session_id: str, key: str, value: Any) -> None:
        """添加记忆项"""
        if session_id not in self.memory:
            self.create_session(session_id)
        
        self.memory[session_id].append(MemoryItem(key, value))
        
        if len(self.memory[session_id]) > self.memory_size:
            self.memory[session_id] = self.memory[session_id][-self.memory_size:]
    
    def get_memory(self, session_id: str, key: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取记忆项"""
        if session_id not in self.memory:
            return []
        
        items = self.memory[session_id]
        if key:
            items = [item for item in items if item.key == key]
        
        return [item.to_dict() for item in items]
    
    def get_recent_memory(self, session_id: str, n: int = 10) -> List[Dict[str, Any]]:
        """获取最近N条记忆"""
        if session_id not in self.memory:
            return []
        
        recent = self.memory[session_id][-n:]
        return [item.to_dict() for item in recent]
    
    def clear_session(self, session_id: str) -> None:
        """清空会话记忆"""
        if session_id in self.memory:
            del self.memory[session_id]
    
    def has_session(self, session_id: str) -> bool:
        """检查会话是否存在"""
        return session_id in self.memory
    
    def get_session_count(self) -> int:
        """获取会话数量"""
        return len(self.memory)


class TaskMemory:
    """任务状态记忆"""
    
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
    
    def set_task_state(self, task_id: str, state: str, data: Dict[str, Any] = None) -> None:
        """设置任务状态"""
        if task_id not in self.tasks:
            self.tasks[task_id] = {
                'task_id': task_id,
                'states': []
            }
        
        self.tasks[task_id]['states'].append({
            'state': state,
            'data': data or {},
            'timestamp': datetime.now().isoformat()
        })
    
    def get_task_state(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务当前状态"""
        if task_id not in self.tasks:
            return None
        
        states = self.tasks[task_id]['states']
        if not states:
            return None
        
        return states[-1]
    
    def get_task_history(self, task_id: str) -> List[Dict[str, Any]]:
        """获取任务状态历史"""
        if task_id not in self.tasks:
            return []
        
        return self.tasks[task_id]['states']
    
    def clear_task(self, task_id: str) -> None:
        """清除任务"""
        if task_id in self.tasks:
            del self.tasks[task_id]


memory_manager = MemoryManager()
task_memory = TaskMemory()