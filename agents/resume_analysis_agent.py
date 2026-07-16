#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历分析Agent
负责简历上传后的完整分析流程
"""

from typing import Dict, List, Any
from .base_agent import BaseAgent
from core.reflect import ScoreReflector


class ResumeAnalysisAgent(BaseAgent):
    """简历分析Agent"""
    
    name = "ResumeAnalysisAgent"
    description = "负责简历上传后的完整分析流程：OCR→解析→评分"
    
    def __init__(self):
        super().__init__()
        self.reflector = ScoreReflector()
    
    def plan(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """任务拆解"""
        tasks = []
        
        if input_data.get('file_bytes'):
            tasks.append({
                'tool': 'ocr',
                'params': {
                    'file_bytes': input_data['file_bytes'],
                    'file_type': input_data.get('file_type', 'pdf')
                },
                'description': 'OCR解析简历文件'
            })
        
        tasks.append({
            'tool': 'resume_parser',
            'params': {
                'raw_text': input_data.get('raw_text', '')
            },
            'description': '解析简历文本提取关键信息'
        })
        
        tasks.append({
            'tool': 'scoring',
            'params': {
                'resume_info': {},
                'target_position': input_data.get('target_position', '')
            },
            'description': 'AI简历评分'
        })
        
        return tasks
    
    def execute(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行工具调用"""
        tool_calls = []
        context = {}
        
        for task in tasks:
            tool_name = task['tool']
            params = task['params'].copy()
            
            if tool_name == 'resume_parser' and context.get('ocr_result'):
                params['raw_text'] = context['ocr_result'].get('text_content', params.get('raw_text', ''))
            
            if tool_name == 'scoring' and context.get('parser_result'):
                params['resume_info'] = context['parser_result']
            
            result, tool_call = self.call_tool(tool_name, **params)
            tool_calls.append(tool_call)
            
            if result.get('success'):
                if tool_name == 'ocr':
                    context['ocr_result'] = result
                    context['raw_text'] = result.get('text_content', '')
                elif tool_name == 'resume_parser':
                    context['parser_result'] = result
                elif tool_name == 'scoring':
                    context['scoring_result'] = result
        
        result = {
            '_tool_calls': tool_calls,
            'candidate': context.get('parser_result', {}),
            'analysis': context.get('scoring_result', {})
        }
        
        return result
    
    def reflect(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """结果优化"""
        analysis = result.get('analysis', {})
        
        if analysis.get('success'):
            analysis.pop('success', None)
        
        if self.reflector.evaluate(analysis):
            improved = self.reflector.improve(analysis)
            result['analysis'] = improved
        
        return result