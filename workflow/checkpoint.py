#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
断点恢复模块
"""

import json
import os
import time
from typing import Dict, Any, Optional
from .states import WorkflowState


class CheckpointManager:
    """断点恢复管理器"""
    
    def __init__(self, checkpoint_dir: str = "checkpoints"):
        self.checkpoint_dir = checkpoint_dir
        self._ensure_dir()
    
    def _ensure_dir(self):
        """确保检查点目录存在"""
        if not os.path.exists(self.checkpoint_dir):
            os.makedirs(self.checkpoint_dir)
    
    def save_checkpoint(self, task_id: str, state: WorkflowState, data: Dict[str, Any]) -> bool:
        """保存检查点"""
        try:
            checkpoint = {
                'task_id': task_id,
                'state': state.value,
                'data': data,
                'timestamp': time.time()
            }
            
            filename = f"{task_id}.json"
            filepath = os.path.join(self.checkpoint_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(checkpoint, f, ensure_ascii=False, indent=2)
            
            return True
        
        except Exception as e:
            return False
    
    def load_checkpoint(self, task_id: str) -> Optional[Dict[str, Any]]:
        """加载检查点"""
        try:
            filename = f"{task_id}.json"
            filepath = os.path.join(self.checkpoint_dir, filename)
            
            if not os.path.exists(filepath):
                return None
            
            with open(filepath, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
            
            checkpoint['state'] = WorkflowState(checkpoint['state'])
            
            return checkpoint
        
        except Exception as e:
            return None
    
    def delete_checkpoint(self, task_id: str) -> bool:
        """删除检查点"""
        try:
            filename = f"{task_id}.json"
            filepath = os.path.join(self.checkpoint_dir, filename)
            
            if os.path.exists(filepath):
                os.remove(filepath)
            
            return True
        
        except Exception as e:
            return False
    
    def list_checkpoints(self) -> Dict[str, Dict[str, Any]]:
        """列出所有检查点"""
        checkpoints = {}
        
        try:
            for filename in os.listdir(self.checkpoint_dir):
                if filename.endswith('.json'):
                    task_id = filename.replace('.json', '')
                    checkpoint = self.load_checkpoint(task_id)
                    if checkpoint:
                        checkpoints[task_id] = checkpoint
            
            return checkpoints
        
        except Exception as e:
            return {}


checkpoint_manager = CheckpointManager()