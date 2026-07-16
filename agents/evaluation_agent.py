#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
评估Agent
负责根据面试会话摘要生成结构化评估报告
"""

from typing import Dict, List, Any
from .base_agent import BaseAgent


class EvaluationAgent(BaseAgent):
    """评估Agent"""
    
    name = "EvaluationAgent"
    description = "负责根据面试会话摘要生成结构化评估报告"
    
    def __init__(self):
        super().__init__()
    
    def plan(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """任务拆解"""
        tasks = [
            {
                'tool': 'llm',
                'params': {
                    'prompt': '',
                    'temperature': 0.5
                },
                'description': '根据面试会话生成评估报告'
            }
        ]
        
        return tasks
    
    def execute(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行工具调用"""
        tool_calls = []
        context = {}
        
        for task in tasks:
            tool_name = task['tool']
            params = task['params'].copy()
            
            if tool_name == 'llm':
                interview_info = context.get('interview_info', {})
                conversation_summary = context.get('conversation_summary', '')
                conversation_history = context.get('conversation_history', [])
                
                prompt = self._build_prompt(interview_info, conversation_summary, conversation_history)
                params['prompt'] = prompt
            
            result, tool_call = self.call_tool(tool_name, **params)
            tool_calls.append(tool_call)
            
            if result.get('success'):
                if tool_name == 'llm':
                    context['llm_result'] = result
        
        result = {
            '_tool_calls': tool_calls,
            'evaluation': {}
        }
        
        llm_response = context.get('llm_result', {}).get('response', '')
        if llm_response:
            try:
                import json
                parsed = json.loads(llm_response)
                if isinstance(parsed, dict):
                    result['evaluation'] = parsed
            except:
                result['evaluation'] = {}
        
        return result
    
    def evaluate(self, interview_info: Dict[str, Any], conversation_summary: str, conversation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行评估（简化接口，供Service调用）"""
        context = {
            'interview_info': interview_info,
            'conversation_summary': conversation_summary,
            'conversation_history': conversation_history
        }
        
        try:
            prompt = self._build_prompt(interview_info, conversation_summary, conversation_history)
            result, tool_call = self.call_tool('llm', prompt=prompt, temperature=0.5)
            
            if result.get('success'):
                llm_response = result.get('response', '')
                try:
                    import json
                    parsed = json.loads(llm_response)
                    if isinstance(parsed, dict):
                        return {
                            'success': True,
                            'evaluation': parsed,
                            '_tool_calls': [tool_call]
                        }
                except:
                    pass
            
            return {'success': False, 'error': 'LLM响应解析失败'}
        
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _build_prompt(self, interview_info: Dict[str, Any], conversation_summary: str, conversation_history: List[Dict[str, Any]]) -> str:
        """构建评估Prompt"""
        prompt_path = "prompts/evaluation.txt"
        
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()
        except:
            prompt_template = self._get_default_prompt()
        
        interview_info_text = f"""面试ID: {interview_info.get('interview_id', '')}
候选人ID: {interview_info.get('candidate_id', '')}
简历ID: {interview_info.get('resume_id', '')}
面试时间: {interview_info.get('interview_time', '')}
问题数量: {interview_info.get('question_count', 0)}
完成情况: {interview_info.get('completion_status', '')}"""
        
        history_text = ''
        if conversation_history:
            history_lines = []
            for msg in conversation_history:
                role = '面试官' if msg.get('role') == 'assistant' else '候选人'
                question_no = msg.get('question_no', '')
                question_type = msg.get('question_type', '')
                content = msg.get('content', '')[:300]
                
                if question_type:
                    history_lines.append(f"\n【{role}】({question_type}) Q{question_no}: {content}")
                else:
                    history_lines.append(f"\n【{role}】: {content}")
            
            history_text = chr(10).join(history_lines)
        
        return prompt_template.format(
            interview_info=interview_info_text,
            conversation_summary=conversation_summary,
            conversation_history=history_text
        )
    
    def _get_default_prompt(self):
        """获取默认评估Prompt"""
        return """你是一位专业的技术面试官和职业发展顾问，请根据以下面试对话摘要，对候选人的表现进行全面评估。

## 面试信息
{interview_info}

## 对话摘要
{conversation_summary}

## 面试记录
{conversation_history}

## 评估维度要求
请从以下四个维度进行评估：

### 1. 技术能力
- 技术掌握程度：候选人对所提及技术的理解深度和广度
- 技术栈熟悉程度：对主流技术栈的掌握情况
- 技术深度：能否深入解释技术原理和底层机制
- 是否理解项目原理：能否清晰阐述项目技术架构和设计思路

### 2. 项目能力
- 项目真实性判断：描述是否真实可信
- 项目复杂度：项目的技术复杂度和业务复杂度
- 负责范围：在项目中的职责和贡献
- 架构理解能力：对系统架构的理解和设计能力

### 3. 表达能力
- 回答完整度：回答是否完整覆盖问题要点
- 逻辑性：表达是否有条理、逻辑清晰
- 沟通能力：能否清晰准确地表达自己的想法

### 4. 综合评价
- 优势：候选人的核心竞争力和闪光点
- 不足：需要改进和提升的方面
- 改进建议：针对不足给出具体的改进方向和建议

## 评分标准
每个维度评分范围：0-100分
- 0-30分：基础薄弱，需要大幅提升
- 31-60分：有一定基础，需要加强
- 61-80分：表现良好，有较好的基础
- 81-100分：表现优秀，能力突出

## 输出格式
请严格按照以下JSON格式输出，不要包含任何其他内容：
{{
  "technical_score": 85,
  "project_score": 80,
  "communication_score": 75,
  "overall_score": 80,
  "strengths": "技术功底扎实，对Python和Django框架有深入理解，项目经验丰富，能够清晰表达技术方案。",
  "weaknesses": "在分布式系统和高并发处理方面经验不足，回答有时不够简洁。",
  "suggestions": "建议加强分布式系统和微服务架构的学习，多参与大型项目实践，提升系统设计能力。同时注意回答的逻辑性和条理性。",
  "evaluation_content": "综合评估报告的完整内容..."
}}

重要提示：
- 只输出JSON，不要包含markdown代码块
- 不要输出任何解释性文字
- 评分必须是0-100之间的整数
- 禁止涉及岗位匹配、录用概率、薪资建议等内容
- 只围绕候选人的面试表现进行评估
- 不要读取任何岗位JD信息"""
    
    def reflect(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """结果优化"""
        evaluation = result.get('evaluation', {})
        
        if not evaluation.get('technical_score'):
            evaluation['technical_score'] = 0
        if not evaluation.get('project_score'):
            evaluation['project_score'] = 0
        if not evaluation.get('communication_score'):
            evaluation['communication_score'] = 0
        if not evaluation.get('overall_score'):
            evaluation['overall_score'] = 0
        
        if not evaluation.get('strengths'):
            evaluation['strengths'] = '待评估'
        if not evaluation.get('weaknesses'):
            evaluation['weaknesses'] = '待评估'
        if not evaluation.get('suggestions'):
            evaluation['suggestions'] = '待评估'
        
        result['evaluation'] = evaluation
        return result