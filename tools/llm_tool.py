#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM工具
封装DeepSeek API调用
"""

import os
import time
from core.tool_registry import BaseTool, tool_registry


class LLMTool(BaseTool):
    """LLM工具 - 调用DeepSeek API"""
    
    name = "llm"
    description = "调用DeepSeek大语言模型生成文本"
    
    input_schema = {
        'prompt': {'type': 'string', 'required': True, 'description': '输入提示词'},
        'model': {'type': 'string', 'required': False, 'default': 'deepseek-chat', 'description': '模型名称'},
        'temperature': {'type': 'float', 'required': False, 'default': 0.7, 'description': '温度参数'},
        'max_tokens': {'type': 'integer', 'required': False, 'default': 4096, 'description': '最大token数'}
    }
    
    output_schema = {
        'response': {'type': 'string', 'description': '模型响应'},
        'tokens_used': {'type': 'integer', 'description': '消耗token数'},
        'latency': {'type': 'float', 'description': '耗时(毫秒)'}
    }
    
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY", "")
        self.is_configured = bool(self.api_key)
        self.client = None
        
        if self.is_configured:
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url="https://api.deepseek.com"
                )
            except ImportError:
                self.is_configured = False
    
    def execute(self, **kwargs):
        """调用LLM"""
        prompt = kwargs.get('prompt', '')
        model = kwargs.get('model', 'deepseek-chat')
        temperature = kwargs.get('temperature', 0.7)
        max_tokens = kwargs.get('max_tokens', 4096)
        
        if not prompt:
            return {'success': False, 'error': '缺少prompt参数'}
        
        start_time = time.time()
        
        if not self.is_configured:
            latency = (time.time() - start_time) * 1000
            return {
                'success': True,
                'response': self._generate_demo_response(prompt),
                'tokens_used': 0,
                'latency': latency
            }
        
        try:
            messages = [{"role": "user", "content": prompt}]
            
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            answer = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if hasattr(response, 'usage') else 0
            
            latency = (time.time() - start_time) * 1000
            
            return {
                'success': True,
                'response': answer,
                'tokens_used': tokens_used,
                'latency': latency
            }
        
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return {
                'success': False,
                'error': str(e),
                'latency': latency
            }
    
    def _generate_demo_response(self, prompt):
        """生成演示响应"""
        prompt_lower = prompt.lower()
        
        if '简历' in prompt or 'cv' in prompt_lower:
            return """{"score": 70, "skill_match": "技能匹配度较高", "project_match": "项目经验丰富", "experience_match": "工作经验匹配", "education_match": "学历符合要求", "overall_summary": "整体匹配度良好，建议进一步评估", "matched_skills": ["Python", "Flask", "MySQL", "Git"], "advantages": ["技能覆盖广泛", "项目经验丰富"], "disadvantages": ["暂无明显不足"], "risk_points": ["暂无明显风险"], "recommendation": "建议进一步评估", "interview_questions": ["请介绍你的项目经验", "你最擅长的技术是什么", "你为什么对这个岗位感兴趣"]}"""
        
        elif '评估' in prompt:
            return """{"technical_score": 85, "project_score": 80, "communication_score": 78, "overall_score": 81, "strengths": "技术功底扎实，对Python和相关技术栈有深入理解，项目经验丰富，能够清晰表达技术方案和项目细节。", "weaknesses": "在分布式系统和高并发处理方面经验相对不足，部分回答可以更加简洁直接。", "suggestions": "建议加强分布式系统和微服务架构的学习，多参与大型项目实践，提升系统设计能力。同时注意回答的逻辑性和条理性，尽量做到言简意赅。", "evaluation_content": "根据候选人的面试表现，整体评估良好。技术能力方面表现优秀，对核心技术掌握扎实；项目能力方面经验丰富，能够清晰描述项目细节；表达能力方面沟通顺畅，逻辑清晰。建议在分布式系统领域进一步提升。"}"""
        
        elif '面试' in prompt:
            return """{"interview_questions": ["请简单介绍一下你自己", "你为什么对这个岗位感兴趣", "请描述一个你遇到的最大挑战", "你最擅长的技术领域是什么"]}"""
        
        elif '招聘' in prompt:
            return "关于招聘相关问题，建议您明确具体职位要求和候选人资质。如需获取真实的AI回答，请配置DeepSeek API密钥。"
        
        else:
            return "这是一个演示回答。如需获取真实的AI回答，请配置DeepSeek API密钥。"


tool_registry.register(LLMTool)