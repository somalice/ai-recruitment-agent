#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
招聘咨询Agent
负责回答用户的招聘相关问题，支持RAG知识库检索
"""

from typing import Dict, List, Any
from .base_agent import BaseAgent
from core.reflect import ConsultationReflector


class ConsultationAgent(BaseAgent):
    """招聘咨询Agent"""
    
    name = "ConsultationAgent"
    description = "负责回答用户的招聘相关问题，支持RAG知识库检索"
    
    def __init__(self):
        super().__init__()
        self.reflector = ConsultationReflector()
    
    def plan(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """任务拆解"""
        question = input_data.get('question', '')
        
        tasks = [
            {
                'tool': 'vector_search',
                'params': {
                    'query': question,
                    'top_k': 3
                },
                'description': '检索知识库获取相关信息'
            },
            {
                'tool': 'llm',
                'params': {
                    'prompt': '',
                    'temperature': 0.7
                },
                'description': '基于知识库生成回答'
            }
        ]
        
        return tasks
    
    def execute(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行工具调用"""
        tool_calls = []
        context = {}
        question = ""
        
        if self.session_id:
            recent_memory = self.memory.get_recent_memory(self.session_id, n=5)
            context['history'] = recent_memory
        
        for task in tasks:
            tool_name = task['tool']
            params = task['params'].copy()
            
            if tool_name == 'vector_search':
                params['query'] = params.get('query', '')
                question = params['query']
            
            if tool_name == 'llm':
                search_result = context.get('search_result', {})
                documents = search_result.get('documents', [])
                
                context_text = "\n\n".join(documents) if documents else ""
                has_context = bool(context_text)
                
                prompt = self._build_prompt(question, context_text)
                params['prompt'] = prompt
                context['has_context'] = has_context
            
            result, tool_call = self.call_tool(tool_name, **params)
            tool_calls.append(tool_call)
            
            if result.get('success'):
                if tool_name == 'vector_search':
                    context['search_result'] = result
                elif tool_name == 'llm':
                    context['llm_result'] = result
        
        self.memory.add_memory(self.session_id, 'question', question)
        self.memory.add_memory(self.session_id, 'answer', context.get('llm_result', {}).get('response', ''))
        
        result = {
            '_tool_calls': tool_calls,
            'answer': context.get('llm_result', {}).get('response', ''),
            'has_context': context.get('has_context', False)
        }
        
        return result
    
    def _build_prompt(self, question: str, context: str) -> str:
        """构建Prompt"""
        prompt_path = "prompts/consultation.txt"
        
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()
        except:
            prompt_template = """你是一个专业的AI招聘顾问，擅长回答关于招聘流程、面试技巧、简历撰写等方面的问题。请使用中文友好、专业地回答用户的问题。

{context}

问题：{question}

请基于以上参考信息回答问题。如果没有参考信息，则基于你的知识回答。"""
        
        return prompt_template.format(
            context=f"参考信息：\n{context}" if context else "",
            question=question
        )
    
    def reflect(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """结果优化"""
        if self.reflector.evaluate(result):
            improved = self.reflector.improve(result)
            return improved
        
        return result