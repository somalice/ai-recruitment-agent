#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试问题生成Agent
负责根据简历内容生成针对性的面试问题
"""

from typing import Dict, List, Any
from .base_agent import BaseAgent
from core.reflect import InterviewReflector


class InterviewAgent(BaseAgent):
    """面试问题生成Agent"""
    
    name = "InterviewAgent"
    description = "负责根据简历内容生成针对性的面试问题"
    
    QUESTION_PHASES = [
        {'phase': '背景了解', 'types': ['工作背景', '职业规划'], 'count': 2, 'description': '考察候选人的工作经历和职业发展轨迹'},
        {'phase': '项目深挖', 'types': ['项目经历', '技术实现'], 'count': 4, 'description': '考察候选人的项目经验和实际能力，深入了解项目细节'},
        {'phase': '技术能力', 'types': ['技术问题', '技术选型'], 'count': 3, 'description': '考察候选人的技术深度和专业能力'},
        {'phase': '综合能力', 'types': ['综合问题'], 'count': 1, 'description': '考察候选人的综合素质和潜力'}
    ]
    
    def __init__(self):
        super().__init__()
        self.reflector = InterviewReflector()
    
    def plan(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """任务拆解"""
        tasks = [
            {
                'tool': 'llm',
                'params': {
                    'prompt': '',
                    'temperature': 0.7
                },
                'description': '生成6道面试问题'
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
                if 'resume_info' not in context:
                    context['resume_info'] = {}
                
                prompt = self._build_prompt(context['resume_info'])
                params['prompt'] = prompt
            
            result, tool_call = self.call_tool(tool_name, **params)
            tool_calls.append(tool_call)
            
            if result.get('success'):
                if tool_name == 'llm':
                    context['llm_result'] = result
        
        result = {
            '_tool_calls': tool_calls,
            'interview_questions': [],
            'resume_info': context.get('resume_info', {})
        }
        
        llm_response = context.get('llm_result', {}).get('response', '')
        if llm_response:
            try:
                import json
                parsed = json.loads(llm_response)
                if isinstance(parsed, dict) and 'questions' in parsed:
                    result['interview_questions'] = parsed['questions']
                elif isinstance(parsed, list):
                    result['interview_questions'] = parsed
            except:
                result['interview_questions'] = []
        
        return result
    
    def execute_interview(self, resume_info: Dict[str, Any], question_count: int = 10) -> Dict[str, Any]:
        """执行面试问题生成（简化接口，供Service调用）"""
        context = {'resume_info': resume_info}
        
        try:
            prompt = self._build_prompt(resume_info, question_count)
            result, tool_call = self.call_tool('llm', prompt=prompt, temperature=0.7)
            
            if result.get('success'):
                llm_response = result.get('response', '')
                try:
                    import json
                    parsed = json.loads(llm_response)
                    if isinstance(parsed, dict) and 'questions' in parsed:
                        return {
                            'success': True,
                            'questions': parsed['questions'],
                            '_tool_calls': [tool_call]
                        }
                    elif isinstance(parsed, list):
                        return {
                            'success': True,
                            'questions': parsed,
                            '_tool_calls': [tool_call]
                        }
                except:
                    pass
            
            return {'success': False, 'error': 'LLM响应解析失败'}
        
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def generate_followup(self, resume_info: Dict[str, Any], question: str, answer: str, question_no: int, conversation_history=None, conversation_summary=None) -> str:
        """根据回答生成追问"""
        skills = resume_info.get('skills', [])
        projects = resume_info.get('projects', [])
        work_exp = resume_info.get('work_experience', [])
        
        projects_text = []
        for p in projects[:3]:
            if isinstance(p, dict):
                projects_text.append(f"- {p.get('name', '')}: {p.get('description', '')[:100]}")
            else:
                projects_text.append(f"- {str(p)[:100]}")
        
        work_exp_text = []
        for exp in work_exp[:2]:
            if isinstance(exp, dict):
                work_exp_text.append(f"- {exp.get('company', '')}: {exp.get('position', '')}")
            else:
                work_exp_text.append(f"- {str(exp)[:60]}")
        
        history_text = ''
        if conversation_history:
            recent_history = conversation_history[-6:]
            history_lines = []
            for msg in recent_history:
                role = '面试官' if msg['role'] == 'assistant' else '候选人'
                content = msg['content'][:150]
                history_lines.append(f"{role}: {content}")
            history_text = f"\n## 最近对话历史\n{chr(10).join(history_lines)}"
        
        summary_text = ''
        if conversation_summary:
            summary_text = f"\n## 对话摘要\n{conversation_summary}"
        
        resume_text = f"""技能: {', '.join(skills) if skills else '暂无'}

工作经历:
{chr(10).join(work_exp_text) if work_exp_text else '暂无'}

项目经历:
{chr(10).join(projects_text) if projects_text else '暂无'}"""
        
        followup_prompt = f"""你是一位专业的技术面试官，请根据以下信息生成一个追问问题。

## 候选人简历关键信息
{resume_text}

## 当前问题
{question}

## 候选人回答
{answer}

{history_text}

{summary_text}

## 追问要求
1. 根据候选人的回答进行深度追问，必须保持连贯性
2. 追问必须紧密结合简历内容和回答内容
3. 如果回答中提到了具体技术或项目，必须针对这些内容继续深挖
4. 如果回答内容笼统或避重就轻，请要求候选人提供具体案例或细节
5. 追问要能够进一步考察候选人的真实能力和经验
6. 追问字数控制在30-100字
7. 不要重复之前问过的问题

## 输出格式
只输出追问问题，不要包含任何解释性文字。"""
        
        result, _ = self.call_tool('llm', prompt=followup_prompt, temperature=0.6)
        
        if result.get('success'):
            return result.get('response', '').strip()
        
        return ''
    
    def generate_conversation_summary(self, conversation_history: List[Dict[str, Any]]) -> str:
        """生成对话摘要"""
        history_text = ''
        for msg in conversation_history:
            role = '面试官' if msg['role'] == 'assistant' else '候选人'
            content = msg['content'][:200]
            history_text += f"{role}: {content}\n"
        
        summary_prompt = f"""请总结以下面试对话内容，提取关键信息：

## 对话内容
{history_text}

## 总结要求
1. 提取候选人的核心技能和经验
2. 提取候选人提到的关键项目和技术栈
3. 总结候选人的回答风格和特点
4. 字数控制在100-150字
5. 输出格式简洁清晰

## 输出格式
直接输出总结内容，不要包含任何标题或解释性文字。"""
        
        result, _ = self.call_tool('llm', prompt=summary_prompt, temperature=0.3)
        
        if result.get('success'):
            return result.get('response', '').strip()
        
        return ''
    
    def generate_next_question(self, resume_info: Dict[str, Any], question_no: int, total_questions: int, conversation_history=None, conversation_summary=None) -> Dict[str, Any]:
        """根据对话历史动态生成下一题"""
        skills = resume_info.get('skills', [])
        projects = resume_info.get('projects', [])
        work_exp = resume_info.get('work_experience', [])
        education = resume_info.get('education', '')
        work_years = resume_info.get('work_years', 0)
        
        projects_text = []
        for p in projects[:3]:
            if isinstance(p, dict):
                projects_text.append(f"- {p.get('name', '')}: {p.get('description', '')[:150]}")
            else:
                projects_text.append(f"- {str(p)[:150]}")
        
        work_exp_text = []
        for exp in work_exp[:3]:
            if isinstance(exp, dict):
                work_exp_text.append(f"- {exp.get('company', '')}: {exp.get('position', '')}")
            else:
                work_exp_text.append(f"- {str(exp)[:80]}")
        
        history_text = ''
        if conversation_history:
            recent_history = conversation_history[-8:]
            history_lines = []
            for msg in recent_history:
                role = '面试官' if msg['role'] == 'assistant' else '候选人'
                content = msg['content'][:200]
                history_lines.append(f"{role}: {content}")
            history_text = f"\n## 对话历史\n{chr(10).join(history_lines)}"
        
        summary_text = ''
        if conversation_summary:
            summary_text = f"\n## 对话摘要\n{conversation_summary}"
        
        resume_text = f"""姓名: {resume_info.get('name', '')}
工作年限: {work_years}年
教育背景: {education}
技能: {', '.join(skills) if skills else '暂无'}

工作经历:
{chr(10).join(work_exp_text) if work_exp_text else '暂无'}

项目经历:
{chr(10).join(projects_text) if projects_text else '暂无'}"""
        
        phase_info = self._get_phase_info(question_no, total_questions)
        
        next_question_prompt = f"""你是一位专业的技术面试官，请根据以下信息为候选人生成第{question_no}题。

## 候选人简历信息
{resume_text}

## 当前进度
第 {question_no}/{total_questions} 题
当前阶段：{phase_info['phase']}

{history_text}

{summary_text}

## 问题生成要求
1. 问题必须紧密结合候选人的实际简历内容，禁止使用通用题库
2. 如果候选人简历中提到了具体项目（如AI招聘系统、LangChain、Python等），问题必须围绕这些内容展开
3. 问题要与之前的对话保持连贯性，基于候选人的回答继续深挖
4. 如果候选人之前提到了某个技术或项目，可以继续追问相关问题
5. 问题要有针对性，能够考察候选人的真实能力
6. 问题难度适中，既不能太简单也不能过于刁钻
7. 每道题字数控制在50-120字
8. 不要重复之前问过的问题

## 输出格式
请严格按照以下JSON格式输出，不要包含任何其他内容：
{{
  "type": "{phase_info['types'][0]}",
  "content": "问题内容"
}}

重要提示：
- 只输出JSON，不要包含markdown代码块
- 不要输出任何解释性文字"""
        
        result, _ = self.call_tool('llm', prompt=next_question_prompt, temperature=0.6)
        
        if result.get('success'):
            llm_response = result.get('response', '')
            try:
                import json
                parsed = json.loads(llm_response)
                if isinstance(parsed, dict) and 'content' in parsed:
                    return parsed
            except:
                pass
        
        return None
    
    def _get_phase_info(self, question_no: int, total_questions: int):
        """根据问题序号获取阶段信息"""
        phase_config = [
            {'phase': '背景了解', 'types': ['工作背景'], 'count_ratio': 0.25},
            {'phase': '项目深挖', 'types': ['项目经历'], 'count_ratio': 0.375},
            {'phase': '技术能力', 'types': ['技术问题'], 'count_ratio': 0.25},
            {'phase': '综合能力', 'types': ['综合问题'], 'count_ratio': 0.125}
        ]
        
        current = 0
        for phase in phase_config:
            count = int(total_questions * phase['count_ratio'])
            current += count
            if question_no <= current:
                return phase
        return phase_config[-1]
    
    def _build_prompt(self, resume_info: Dict[str, Any], question_count: int = 10) -> str:
        """构建Prompt"""
        prompt_path = "prompts/interview_generator.txt"
        
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()
        except:
            prompt_template = self._get_default_prompt()
        
        skills = resume_info.get('skills', [])
        projects = resume_info.get('projects', [])
        work_exp = resume_info.get('work_experience', [])
        
        projects_text = []
        for p in projects[:5]:
            if isinstance(p, dict):
                projects_text.append(f"- {p.get('name', '')}: {p.get('description', '')[:150]}")
            else:
                projects_text.append(f"- {str(p)[:150]}")
        
        work_exp_text = []
        for exp in work_exp[:3]:
            if isinstance(exp, dict):
                work_exp_text.append(f"- {exp.get('company', '')}: {exp.get('position', '')} ({exp.get('start_date', '')} - {exp.get('end_date', '')})")
            else:
                work_exp_text.append(f"- {str(exp)[:80]}")
        
        resume_text = f"""姓名: {resume_info.get('name', '')}
工作年限: {resume_info.get('work_years', 0)}年
技能: {', '.join(skills) if skills else '暂无'}
教育背景: {resume_info.get('education', '暂无')}

工作经历:
{chr(10).join(work_exp_text) if work_exp_text else '暂无'}

项目经历:
{chr(10).join(projects_text) if projects_text else '暂无'}"""
        
        phases_text = []
        for i, phase in enumerate(self.QUESTION_PHASES):
            types_str = '/'.join(phase['types'])
            phases_text.append(f"{i+1}. {phase['phase']}（{phase['count']}题，类型：{types_str}）- {phase['description']}")
        
        return prompt_template.format(
            resume_info=resume_text,
            question_count=question_count,
            phases=chr(10).join(phases_text)
        )
    
    def _get_default_prompt(self):
        """获取默认Prompt"""
        return """你是一位专业的技术面试官，请根据以下简历信息为候选人生成6道针对性的面试问题。

## 简历信息
{resume_info}

## 问题类型要求
请严格按照以下6种类型各生成1道问题：

{question_types}

## 问题生成要求
1. 问题必须结合候选人的实际简历内容，禁止使用通用题库
2. 如果候选人简历中提到了具体项目（如AI招聘系统、LangChain、Python等），问题必须围绕这些内容展开
3. 问题要有针对性，能够考察候选人的真实能力
4. 问题难度适中，既不能太简单也不能过于刁钻
5. 每道题字数控制在50-100字

## 输出格式
请严格按照以下JSON格式输出，不要包含任何其他内容：
{{
  "questions": [
    {{
      "type": "自我介绍",
      "content": "问题内容"
    }},
    {{
      "type": "工作经历",
      "content": "问题内容"
    }},
    {{
      "type": "项目经历",
      "content": "问题内容"
    }},
    {{
      "type": "技术问题",
      "content": "问题内容"
    }},
    {{
      "type": "场景问题",
      "content": "问题内容"
    }},
    {{
      "type": "候选人提问",
      "content": "问题内容"
    }}
  ]
}}

重要提示：
- 只输出JSON，不要包含markdown代码块
- 不要输出任何解释性文字
- 必须生成恰好6道题
- 每道题的type必须与上述类型完全一致"""
    
    def reflect(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """结果优化"""
        if self.reflector.evaluate(result):
            improved = self.reflector.improve(result)
            return improved
        
        return result