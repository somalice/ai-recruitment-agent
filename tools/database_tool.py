#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库工具
提供通用的数据库操作能力
"""

import json
from core.tool_registry import BaseTool, tool_registry


class DatabaseTool(BaseTool):
    """数据库工具 - 通用数据库操作"""
    
    name = "database"
    description = "执行数据库CRUD操作"
    
    input_schema = {
        'action': {'type': 'string', 'required': True, 'description': '操作类型(create/read/update/delete)'},
        'model': {'type': 'string', 'required': True, 'description': '模型名称(Candidate/Job/Score/Interview/AgentLog)'},
        'data': {'type': 'object', 'required': False, 'description': '操作数据'},
        'filters': {'type': 'object', 'required': False, 'description': '查询条件'},
        'id': {'type': 'integer', 'required': False, 'description': '记录ID'}
    }
    
    output_schema = {
        'result': {'type': 'object', 'description': '操作结果'},
        'status': {'type': 'string', 'description': '操作状态'}
    }
    
    def __init__(self):
        self.model_map = {
            'Candidate': self._get_candidate_model,
            'Job': self._get_job_model,
            'Score': self._get_score_model,
            'Interview': self._get_interview_model,
            'AgentLog': self._get_agent_log_model
        }
    
    def _get_candidate_model(self):
        from models.candidate import Candidate
        return Candidate
    
    def _get_job_model(self):
        from models.job import Job
        return Job
    
    def _get_score_model(self):
        from models.score import Score
        return Score
    
    def _get_interview_model(self):
        from models.interview import Interview
        return Interview
    
    def _get_agent_log_model(self):
        from models.agent_log import AgentLog
        return AgentLog
    
    def _get_model(self, model_name):
        """获取模型类"""
        getter = self.model_map.get(model_name)
        if not getter:
            raise ValueError(f"未知模型: {model_name}")
        return getter()
    
    def _create(self, model_name, data):
        """创建记录"""
        model_class = self._get_model(model_name)
        
        try:
            obj = model_class(**data)
            obj.save()
            return {'success': True, 'id': obj.id, 'status': 'created'}
        except Exception as e:
            return {'success': False, 'error': str(e), 'status': 'failed'}
    
    def _read(self, model_name, filters=None, id=None):
        """读取记录"""
        model_class = self._get_model(model_name)
        
        try:
            if id:
                obj = model_class.get_by_id(id)
                if obj:
                    return {'success': True, 'result': obj.to_dict(), 'status': 'found'}
                return {'success': True, 'result': None, 'status': 'not_found'}
            
            query = model_class.query
            
            if filters:
                for key, value in filters.items():
                    if hasattr(model_class, key):
                        query = query.filter(getattr(model_class, key) == value)
            
            results = query.all()
            return {'success': True, 'result': [obj.to_dict() for obj in results], 'status': 'found'}
        
        except Exception as e:
            return {'success': False, 'error': str(e), 'status': 'failed'}
    
    def _update(self, model_name, id, data):
        """更新记录"""
        model_class = self._get_model(model_name)
        
        try:
            obj = model_class.get_by_id(id)
            if not obj:
                return {'success': True, 'status': 'not_found'}
            
            obj.update(**data)
            return {'success': True, 'status': 'updated'}
        
        except Exception as e:
            return {'success': False, 'error': str(e), 'status': 'failed'}
    
    def _delete(self, model_name, id):
        """删除记录"""
        model_class = self._get_model(model_name)
        
        try:
            success = model_class.delete_by_id(id)
            status = 'deleted' if success else 'not_found'
            return {'success': True, 'status': status}
        
        except Exception as e:
            return {'success': False, 'error': str(e), 'status': 'failed'}
    
    def execute(self, **kwargs):
        """执行数据库操作"""
        action = kwargs.get('action', '').lower()
        model = kwargs.get('model', '')
        data = kwargs.get('data', {})
        filters = kwargs.get('filters', {})
        id = kwargs.get('id')
        
        if not action:
            return {'success': False, 'error': '缺少action参数'}
        
        if not model:
            return {'success': False, 'error': '缺少model参数'}
        
        try:
            if action == 'create':
                return self._create(model, data)
            elif action == 'read':
                return self._read(model, filters, id)
            elif action == 'update':
                if id is None:
                    return {'success': False, 'error': '更新操作需要id参数'}
                return self._update(model, id, data)
            elif action == 'delete':
                if id is None:
                    return {'success': False, 'error': '删除操作需要id参数'}
                return self._delete(model, id)
            else:
                return {'success': False, 'error': f'未知操作类型: {action}'}
        
        except Exception as e:
            return {'success': False, 'error': str(e)}


tool_registry.register(DatabaseTool)