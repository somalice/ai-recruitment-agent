#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
评分工具
基于LLM的简历评分
"""

import os
import json
import re
from core.tool_registry import BaseTool, tool_registry


class ScoringTool(BaseTool):
    """评分工具 - AI简历评分"""
    
    name = "scoring"
    description = "根据简历信息和岗位要求进行AI评分"
    
    input_schema = {
        'resume_info': {'type': 'object', 'required': True, 'description': '简历解析信息'},
        'target_position': {'type': 'string', 'required': True, 'description': '目标岗位'},
        'position_type': {'type': 'string', 'required': False, 'default': 'general', 'description': '岗位类型'}
    }
    
    output_schema = {
        'score': {'type': 'integer', 'description': '总分(0-100)'},
        'skill_match': {'type': 'string', 'description': '技能匹配度描述'},
        'project_match': {'type': 'string', 'description': '项目匹配度描述'},
        'experience_match': {'type': 'string', 'description': '经验匹配度描述'},
        'education_match': {'type': 'string', 'description': '教育匹配度描述'},
        'overall_summary': {'type': 'string', 'description': '综合评价'},
        'matched_skills': {'type': 'array', 'description': '匹配技能'},
        'advantages': {'type': 'array', 'description': '优势'},
        'disadvantages': {'type': 'array', 'description': '不足'},
        'risk_points': {'type': 'array', 'description': '风险点'},
        'recommendation': {'type': 'string', 'description': '推荐建议'},
        'interview_questions': {'type': 'array', 'description': '面试问题'}
    }
    
    def __init__(self):
        self.llm_tool = None
        self.position_types = {
            'python': ['python', '后端', 'backend', 'server', 'api'],
            'ai': ['ai', '机器学习', '深度学习', 'ml', 'deep learning', '算法'],
            'data': ['数据', '数据分析', 'data analyst', 'data analysis', 'bi']
        }
    
    def _get_llm_tool(self):
        """获取LLM工具"""
        if self.llm_tool is None:
            from tools.llm_tool import LLMTool
            self.llm_tool = LLMTool()
        return self.llm_tool
    
    def _detect_position_type(self, target_position):
        """检测岗位类型"""
        position_lower = target_position.lower()
        
        for pos_type, keywords in self.position_types.items():
            for keyword in keywords:
                if keyword in position_lower:
                    return pos_type
        
        return 'general'
    
    def _build_analysis_text(self, resume_info):
        """构建分析文本"""
        text_parts = []
        
        if resume_info.get('name'):
            text_parts.append(f"姓名: {resume_info['name']}")
        if resume_info.get('phone'):
            text_parts.append(f"电话: {resume_info['phone']}")
        if resume_info.get('email'):
            text_parts.append(f"邮箱: {resume_info['email']}")
        if resume_info.get('work_years'):
            text_parts.append(f"工作年限: {resume_info['work_years']}年")
        
        if resume_info.get('skills'):
            skills_text = "、".join(resume_info['skills'])
            text_parts.append(f"技能: {skills_text}")
        
        if resume_info.get('education'):
            text_parts.append(f"教育经历:\n{resume_info['education']}")
        
        if resume_info.get('projects'):
            text_parts.append("项目经历:")
            for i, project in enumerate(resume_info['projects'], 1):
                text_parts.append(f"{i}. {project}")
        
        if resume_info.get('raw_text'):
            text_parts.append(f"\n完整简历内容:\n{resume_info['raw_text']}")
        
        return "\n\n".join(text_parts)
    
    def _get_prompt(self, resume_text, target_position, position_type):
        """获取评分Prompt"""
        prompt_path = "prompts/resume_scoring.txt"
        
        if os.path.exists(prompt_path):
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()
        else:
            prompt_template = """你是一位资深HR招聘专家，负责评估候选人与岗位的匹配度。请仔细分析以下简历，给出专业的评估结果。

## 目标岗位
{target_position}

## 简历内容
{resume_text}

## 评估重点
{evaluation_focus}

## 分析要求
请从以下维度进行专业评估：
1. **技能匹配度**：评估候选人的技术技能与岗位要求的匹配程度
2. **项目经验匹配度**：评估项目经历与岗位的相关性和深度
3. **工作经验匹配度**：评估工作年限和职责与岗位的匹配
4. **教育背景**：评估学历和专业背景
5. **综合匹配度**：给出总体评价

## 风险评估
请识别以下潜在风险点：
- 技能与岗位不符之处
- 工作经历断档或空白
- 项目经验不足的领域
- 技术栈缺失

## 面试问题生成
根据简历内容，生成3-5个针对性的面试问题。

## 输出要求
请严格按照以下JSON格式输出，不要输出任何其他内容：
{{
  "score": 整数（0-100）,
  "skill_match": "技能匹配度描述",
  "project_match": "项目经验匹配度描述",
  "experience_match": "工作经验匹配度描述",
  "education_match": "教育背景描述",
  "overall_summary": "综合评价",
  "matched_skills": ["匹配的技能1", "匹配的技能2", ...],
  "advantages": ["优势1", "优势2", ...],
  "disadvantages": ["不足1", "不足2", ...],
  "risk_points": ["风险点1", "风险点2", ...],
  "recommendation": "推荐面试"或"不推荐面试"或"建议进一步评估",
  "interview_questions": ["面试问题1", "面试问题2", "面试问题3", ...]
}}

重要提示：
- 只输出JSON，不要包含markdown代码块
- 不要输出任何解释性文字
- 所有数组字段不能为null，必须是有效的数组
- interview_questions至少3个，最多5个
"""
        
        evaluation_focus_map = {
            'python': """【Python开发工程师评估重点】
1. Python编程能力：语法掌握、代码风格、最佳实践
2. Web框架经验：Flask、Django、FastAPI等框架的实际使用经验
3. 数据库能力：关系型和非关系型数据库的设计与优化
4. API设计能力：RESTful API设计、接口规范
5. 工程化能力：Git使用、代码管理、团队协作
6. DevOps能力：Docker部署、CI/CD、Linux环境""",
            'ai': """【AI/机器学习工程师评估重点】
1. ML框架掌握：PyTorch、TensorFlow等框架的熟练度
2. 算法能力：传统机器学习算法和深度学习算法的理解
3. 数学基础：线性代数、概率统计、优化的掌握程度
4. 项目经验：是否有实际的AI项目落地经验
5. 科研能力：论文阅读、实验设计、模型优化经验
6. 数据处理能力：数据清洗、特征工程、数据预处理""",
            'data': """【数据分析师评估重点】
1. SQL能力：复杂查询、数据提取、数据处理
2. Python分析能力：Pandas、NumPy等工具的使用
3. 可视化技能：图表制作、数据展示、报告撰写
4. 统计学知识：假设检验、回归分析、统计推断
5. 业务理解：对业务的理解深度和分析视角
6. 工具使用：Excel、BI工具、数据库的使用经验""",
            'general': """【通用技术岗位评估重点】
1. 专业技能：与岗位相关的技术能力
2. 项目经验：实际项目中的角色和贡献
3. 学习能力：新技术学习速度和方法
4. 沟通协作：团队协作和沟通表达能力
5. 发展潜力：成长空间和职业规划"""
        }
        
        evaluation_focus = evaluation_focus_map.get(position_type, evaluation_focus_map['general'])
        
        return prompt_template.format(
            target_position=target_position,
            resume_text=resume_text[:4000],
            evaluation_focus=evaluation_focus
        )
    
    def _parse_response(self, response):
        """解析LLM响应"""
        if not response:
            return None
        
        cleaned = response.strip()
        cleaned = cleaned.replace("```json", "").replace("```", "")
        cleaned = cleaned.strip('"')
        
        try:
            result = json.loads(cleaned)
            
            required_fields = [
                'score', 'matched_skills', 'advantages', 'disadvantages',
                'risk_points', 'recommendation', 'interview_questions'
            ]
            
            for field in required_fields:
                if field not in result:
                    return None
            
            if isinstance(result['score'], (int, float)):
                result['score'] = max(0, min(100, int(result['score'])))
            
            list_fields = ['matched_skills', 'advantages', 'disadvantages', 'risk_points', 'interview_questions']
            for field in list_fields:
                if not isinstance(result[field], list):
                    result[field] = []
                result[field] = [str(item) for item in result[field] if str(item).strip()]
            
            valid_recommendations = ["推荐面试", "不推荐面试", "建议进一步评估"]
            if result.get('recommendation') not in valid_recommendations:
                result['recommendation'] = "建议进一步评估"
            
            if len(result['interview_questions']) < 3:
                result['interview_questions'] = [
                    "请简单介绍一下你自己",
                    "你为什么对这个岗位感兴趣？",
                    "你最近的项目经历是什么？"
                ]
            
            if not result['advantages']:
                result['advantages'] = ["简历基本符合要求"]
            if not result['disadvantages']:
                result['disadvantages'] = ["暂无明显不足"]
            if not result['risk_points']:
                result['risk_points'] = ["暂无明显风险"]
            
            return result
            
        except json.JSONDecodeError:
            return None
    
    def _fallback_analysis(self, resume_info, target_position, position_type):
        """兜底分析"""
        result = {
            'score': 50,
            'skill_match': '技能评估：基于简历关键词匹配',
            'project_match': '项目评估：基于项目描述分析',
            'experience_match': '经验评估：基于工作年限评估',
            'education_match': '教育评估：基于学历信息评估',
            'overall_summary': '基于简历内容自动评估',
            'matched_skills': resume_info.get('skills', [])[:5],
            'advantages': [],
            'disadvantages': [],
            'risk_points': [],
            'recommendation': '建议进一步评估',
            'interview_questions': [
                '请介绍一下你最成功的项目经历',
                '你在团队中通常扮演什么角色？',
                '你对目标岗位有什么理解？'
            ]
        }
        
        skills = resume_info.get('skills', [])
        if len(skills) >= 5:
            result['score'] += 20
            result['advantages'].append("技能覆盖广泛")
        elif len(skills) >= 3:
            result['score'] += 10
            result['advantages'].append("具备关键技能")
        else:
            result['score'] -= 10
            result['disadvantages'].append("技能描述较少")
        
        work_years = resume_info.get('work_years', 0)
        if work_years >= 3:
            result['score'] += 15
            result['advantages'].append("工作经验丰富")
        elif work_years >= 1:
            result['score'] += 5
        else:
            result['disadvantages'].append("工作经验较少")
        
        projects = resume_info.get('projects', [])
        if len(projects) >= 3:
            result['score'] += 10
            result['advantages'].append("项目经验丰富")
        
        result['score'] = max(0, min(100, result['score']))
        
        if result['score'] >= 75:
            result['recommendation'] = "推荐面试"
        elif result['score'] >= 60:
            result['recommendation'] = "建议进一步评估"
        else:
            result['recommendation'] = "不推荐面试"
        
        if not result['advantages']:
            result['advantages'] = ["简历基本符合要求"]
        if not result['disadvantages']:
            result['disadvantages'] = ["暂无明显不足"]
        
        return result
    
    def execute(self, **kwargs):
        """执行评分"""
        resume_info = kwargs.get('resume_info')
        target_position = kwargs.get('target_position', '')
        
        if not resume_info:
            return {'success': False, 'error': '缺少resume_info参数'}
        
        if not target_position:
            return {'success': False, 'error': '缺少target_position参数'}
        
        try:
            position_type = self._detect_position_type(target_position)
            analysis_text = self._build_analysis_text(resume_info)
            prompt = self._get_prompt(analysis_text, target_position, position_type)
            
            llm_tool = self._get_llm_tool()
            llm_result = llm_tool.execute(prompt=prompt, temperature=0.7)
            
            if llm_result.get('success') and llm_result.get('response'):
                parsed_result = self._parse_response(llm_result['response'])
                if parsed_result:
                    return {'success': True, **parsed_result}
            
            fallback_result = self._fallback_analysis(resume_info, target_position, position_type)
            return {'success': True, **fallback_result}
        
        except Exception as e:
            fallback_result = self._fallback_analysis(resume_info, target_position, 'general')
            fallback_result['success'] = True
            return fallback_result


tool_registry.register(ScoringTool)