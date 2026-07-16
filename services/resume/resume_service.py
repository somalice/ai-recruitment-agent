#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历分析服务模块
提供简历评分和AI分析功能，支持多岗位类型差异化分析
"""

import json
import re
from services.common.deepseek_service import DeepSeekService

class ResumeService:
    """
    简历分析服务类
    支持多种岗位类型的差异化分析：
    - Python开发
    - AI开发
    - 数据分析
    """
    
    def __init__(self):
        """
        初始化简历服务
        """
        self.ai_service = DeepSeekService()
        
        self.position_types = {
            'python': ['python', '后端', 'backend', 'server', 'api'],
            'ai': ['ai', '机器学习', '深度学习', 'ml', 'deep learning'],
            'data': ['数据', '数据分析', 'data analyst', 'data analysis', 'bi']
        }
        
        self.position_skills = {
            'python': {
                'core': ['Python', 'python', 'Py'],
                'frameworks': ['Flask', 'Django', 'FastAPI', 'Starlette', 'Tornado'],
                'databases': ['SQL', 'MySQL', 'PostgreSQL', 'Redis', 'MongoDB'],
                'devops': ['Git', 'Docker', 'CI/CD', 'Linux', 'Nginx'],
                'testing': ['pytest', 'unittest', 'TDD']
            },
            'ai': {
                'core': ['Python', 'python'],
                'frameworks': ['PyTorch', 'TensorFlow', 'Keras', 'scikit-learn', 'MXNet'],
                'ml_concepts': ['机器学习', '深度学习', '神经网络', 'CNN', 'RNN', 'Transformer'],
                'data_processing': ['Pandas', 'NumPy', 'Matplotlib', 'Seaborn'],
                'research': ['论文', 'arxiv', 'CVPR', 'NeurIPS', 'ICML']
            },
            'data': {
                'core': ['Python', 'python', 'SQL', 'sql'],
                'analysis': ['Pandas', 'NumPy', '数据分析', '数据挖掘'],
                'visualization': ['Matplotlib', 'Seaborn', 'Tableau', 'PowerBI', 'ECharts'],
                'statistics': ['统计学', '回归分析', '假设检验', 'A/B测试'],
                'tools': ['Excel', 'SPSS', 'SAS', 'Hive', 'Spark']
            }
        }
        
        self.position_weights = {
            'python': {
                'skills': 40,
                'experience': 30,
                'education': 15,
                'other': 15
            },
            'ai': {
                'skills': 35,
                'experience': 25,
                'education': 20,
                'research': 20
            },
            'data': {
                'skills': 35,
                'experience': 30,
                'education': 15,
                'business': 20
            }
        }
    
    def _detect_position_type(self, target_position):
        position_lower = target_position.lower()
        
        for pos_type, keywords in self.position_types.items():
            for keyword in keywords:
                if keyword in position_lower:
                    return pos_type
        
        return 'general'
    
    def analyze_resume(self, resume_content, target_position):
        position_type = self._detect_position_type(target_position)
        print(f"🔍 检测到岗位类型: {position_type}")
        
        ai_result = self._analyze_with_ai(resume_content, target_position, position_type)
        
        if ai_result:
            print("✅ 使用AI分析结果")
            return ai_result
        
        print("⚠️ AI分析失败，使用兜底方案")
        return self._fallback_analysis(resume_content, target_position, position_type)
    
    def _analyze_with_ai(self, resume_content, target_position, position_type):
        try:
            prompt = self._build_position_prompt(resume_content, target_position, position_type)
            
            response = self.ai_service.get_answer(prompt)
            clean_response = self._clean_response(response)
            result = self._parse_and_validate_json(clean_response)
            
            if result:
                return result
            
            extracted_result = self._extract_json_from_response(response)
            if extracted_result:
                return extracted_result
            
            return None
            
        except Exception as e:
            print(f"❌ AI分析异常: {str(e)}")
            return None
    
    def _build_position_prompt(self, resume_content, target_position, position_type):
        truncated_resume = resume_content[:3000] if len(resume_content) > 3000 else resume_content
        
        analysis_focus = self._get_analysis_focus(position_type)
        key_skills = self._get_key_skills(position_type)
        
        prompt = f"""
你是一个专业的{analysis_focus['title']}岗位招聘专家，只输出JSON格式结果，不输出任何其他文字。

分析任务：
目标岗位：{target_position}
岗位类型：{analysis_focus['type_desc']}

简历内容：
{truncated_resume}

分析重点（按重要性排序）：
{analysis_focus['points']}

核心技能关键词（重点关注）：
{key_skills}

评分标准：
- 技能匹配度：{self.position_weights[position_type]['skills']}分
- 项目经验：{self.position_weights[position_type]['experience']}分
- 学历背景：{self.position_weights[position_type].get('education', 15)}分
- {analysis_focus['extra_criteria']}

请输出JSON格式的分析结果，包含以下字段：
{{
  "score": 整数（0-100）,
  "matched_skills": ["匹配的技能1", "匹配的技能2", ...],
  "advantages": ["优势1", "优势2", ...],
  "disadvantages": ["不足1", "不足2", ...],
  "recommendation": "推荐面试"或"不推荐面试"或"建议进一步评估"
}}

注意：
- 必须严格按照上述JSON格式输出，不要包含任何其他文字
- 不要包含markdown格式
- matched_skills、advantages、disadvantages必须是数组格式
- score必须是0-100之间的整数
- recommendation只能是三个选项之一
""".strip()
        
        return prompt
    
    def _get_analysis_focus(self, position_type):
        focus_map = {
            'python': {
                'title': 'Python后端开发',
                'type_desc': '后端开发工程师',
                'points': """
1. Python编程能力和代码质量
2. Web框架经验（Flask/Django/FastAPI等）
3. 数据库设计和优化能力
4. 系统架构和API设计经验
5. 版本控制和DevOps实践
""".strip(),
                'extra_criteria': '其他因素：15分'
            },
            'ai': {
                'title': 'AI/机器学习',
                'type_desc': 'AI开发工程师/算法工程师',
                'points': """
1. 机器学习/深度学习框架熟练度
2. 模型设计和调优能力
3. 数学基础和算法理解
4. 论文阅读和科研能力
5. 数据处理和特征工程经验
""".strip(),
                'extra_criteria': '科研/论文经验：20分'
            },
            'data': {
                'title': '数据分析',
                'type_desc': '数据分析师/商业分析师',
                'points': """
1. SQL查询和数据提取能力
2. Python数据分析能力（Pandas/NumPy）
3. 数据可视化技能
4. 统计学知识和分析方法
5. 业务理解和洞察能力
""".strip(),
                'extra_criteria': '业务理解：20分'
            },
            'general': {
