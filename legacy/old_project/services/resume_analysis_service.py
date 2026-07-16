#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历分析服务模块（升级版）
提供专业的AI简历分析与评估功能
支持多岗位类型差异化分析
"""

import json
import re
from services.deepseek_service import DeepSeekService

class ResumeAnalysisService:
    """
    简历分析服务类（升级版）
    提供专业的HR级别简历评估
    """
    
    def __init__(self):
        """
        初始化简历分析服务
        """
        self.ai_service = DeepSeekService()
        
        # 岗位类型定义
        self.position_types = {
            'python': ['python', '后端', 'backend', 'server', 'api', '全栈'],
            'ai': ['ai', '机器学习', '深度学习', 'ml', 'deep learning', '算法'],
            'data': ['数据', '数据分析', 'data analyst', 'data analysis', 'bi', '商业分析']
        }
        
        # 各岗位的核心技能关键词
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
    
    def _detect_position_type(self, target_position):
        """
        检测目标岗位类型
        """
        position_lower = target_position.lower()
        
        for pos_type, keywords in self.position_types.items():
            for keyword in keywords:
                if keyword in position_lower:
                    return pos_type
        
        return 'general'
    
    def analyze_resume_full(self, resume_info, target_position):
        """
        完整的简历分析（包含候选人信息和AI评估）
        :param resume_info: 包含解析后简历信息的字典
        :param target_position: 目标岗位
        :return: 完整的分析结果
        """
        # 检测岗位类型
        position_type = self._detect_position_type(target_position)
        print(f"🔍 检测到岗位类型: {position_type}")
        
        # 构建分析用文本
        analysis_text = self._build_analysis_text(resume_info)
        
        # 使用AI分析
        ai_result = self._analyze_with_ai(analysis_text, target_position, position_type)
        
        if ai_result:
            print("✅ AI分析成功")
            # 合并候选人信息和AI分析结果
            return self._merge_results(resume_info, ai_result)
        
        # AI分析失败，使用兜底方案
        print("⚠️ AI分析失败，使用兜底方案")
        fallback_result = self._fallback_analysis(resume_info, target_position, position_type)
        return self._merge_results(resume_info, fallback_result)
    
    def _build_analysis_text(self, resume_info):
        """
        构建用于AI分析的文本
        """
        text_parts = []
        
        # 添加基本信息
        if resume_info.get('name'):
            text_parts.append(f"姓名: {resume_info['name']}")
        if resume_info.get('phone'):
            text_parts.append(f"电话: {resume_info['phone']}")
        if resume_info.get('email'):
            text_parts.append(f"邮箱: {resume_info['email']}")
        if resume_info.get('work_years'):
            text_parts.append(f"工作年限: {resume_info['work_years']}年")
        
        # 添加技能
        if resume_info.get('skills'):
            skills_text = "、".join(resume_info['skills'])
            text_parts.append(f"技能: {skills_text}")
        
        # 添加教育经历
        if resume_info.get('education'):
            text_parts.append(f"教育经历:\n{resume_info['education']}")
        
        # 添加项目经历
        if resume_info.get('projects'):
            text_parts.append("项目经历:")
            for i, project in enumerate(resume_info['projects'], 1):
                text_parts.append(f"{i}. {project}")
        
        # 添加原始简历文本
        if resume_info.get('raw_text'):
            text_parts.append(f"\n完整简历内容:\n{resume_info['raw_text']}")
        
        return "\n\n".join(text_parts)
    
    def _analyze_with_ai(self, resume_text, target_position, position_type):
        """
        使用DeepSeek AI进行专业HR级别分析
        """
        try:
            prompt = self._build_professional_prompt(resume_text, target_position, position_type)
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
    
    def _build_professional_prompt(self, resume_text, target_position, position_type):
        """
        构建专业HR评估Prompt
        """
        # 限制文本长度
        truncated_text = resume_text[:4000] if len(resume_text) > 4000 else resume_text
        
        # 根据岗位类型添加特定的评估重点
        evaluation_focus = self._get_evaluation_focus(position_type)
        
        prompt = f"""
你是一位资深HR招聘专家，负责评估候选人与岗位的匹配度。请仔细分析以下简历，给出专业的评估结果。

## 目标岗位
{target_position}

## 简历内容
{truncated_text}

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
- 薪资期望可能不合理（如果有相关信息）

## 面试问题生成
根据简历内容，生成3-5个针对性的面试问题，用于深入了解候选人的真实能力。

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
""".strip()
        
        return prompt
    
    def _get_evaluation_focus(self, position_type):
        """
        获取各岗位类型的评估重点
        """
        focus_map = {
            'python': """
【Python开发工程师评估重点】
1. Python编程能力：语法掌握、代码风格、最佳实践
2. Web框架经验：Flask、Django、FastAPI等框架的实际使用经验
3. 数据库能力：关系型和非关系型数据库的设计与优化
4. API设计能力：RESTful API设计、接口规范
5. 工程化能力：Git使用、代码管理、团队协作
6. DevOps能力：Docker部署、CI/CD、Linux环境
""",
            'ai': """
【AI/机器学习工程师评估重点】
1. ML框架掌握：PyTorch、TensorFlow等框架的熟练度
2. 算法能力：传统机器学习算法和深度学习算法的理解
3. 数学基础：线性代数、概率统计、优化的掌握程度
4. 项目经验：是否有实际的AI项目落地经验
5. 科研能力：论文阅读、实验设计、模型优化经验
6. 数据处理能力：数据清洗、特征工程、数据预处理
""",
            'data': """
【数据分析师评估重点】
1. SQL能力：复杂查询、数据提取、数据处理
2. Python分析能力：Pandas、NumPy等工具的使用
3. 可视化技能：图表制作、数据展示、报告撰写
4. 统计学知识：假设检验、回归分析、统计推断
5. 业务理解：对业务的理解深度和分析视角
6. 工具使用：Excel、BI工具、数据库的使用经验
""",
            'general': """
【通用技术岗位评估重点】
1. 专业技能：与岗位相关的技术能力
2. 项目经验：实际项目中的角色和贡献
3. 学习能力：新技术学习速度和方法
4. 沟通协作：团队协作和沟通表达能力
5. 发展潜力：成长空间和职业规划
"""
        }
        return focus_map.get(position_type, focus_map['general'])
    
    def _clean_response(self, response):
        """清理响应内容"""
        if not response:
            return ""
        cleaned = response.strip()
        cleaned = cleaned.replace("```json", "").replace("```", "")
        cleaned = cleaned.strip('"')
        return cleaned
    
    def _parse_and_validate_json(self, response):
        """解析并验证JSON格式"""
        try:
            result = json.loads(response)
            
            # 验证必要字段
            required_fields = [
                'score', 'matched_skills', 'advantages', 'disadvantages',
                'risk_points', 'recommendation', 'interview_questions'
            ]
            
            for field in required_fields:
                if field not in result:
                    print(f"❌ 缺少必要字段: {field}")
                    return None
            
            # 验证数据类型
            if isinstance(result['score'], (int, float)):
                result['score'] = max(0, min(100, int(result['score'])))
            else:
                result['score'] = 50
            
            # 确保所有数组字段是有效的
            list_fields = ['matched_skills', 'advantages', 'disadvantages', 'risk_points', 'interview_questions']
            for field in list_fields:
                if not isinstance(result[field], list):
                    result[field] = []
                # 过滤空字符串
                result[field] = [str(item) for item in result[field] if str(item).strip()]
            
            # 验证recommendation
            valid_recommendations = ["推荐面试", "不推荐面试", "建议进一步评估"]
            if result['recommendation'] not in valid_recommendations:
                result['recommendation'] = "建议进一步评估"
            
            # 确保interview_questions至少3个
            if len(result['interview_questions']) < 3:
                result['interview_questions'] = [
                    "请简单介绍一下你自己",
                    "你为什么对这个岗位感兴趣？",
                    "你最近的项目经历是什么？"
                ]
            
            # 设置默认值
            if not result['advantages']:
                result['advantages'] = ["简历基本符合要求"]
            if not result['disadvantages']:
                result['disadvantages'] = ["暂无明显不足"]
            if not result['risk_points']:
                result['risk_points'] = ["暂无明显风险"]
            
            return result
            
        except json.JSONDecodeError:
            print("❌ JSON解析失败")
            return None
        except Exception as e:
            print(f"❌ 验证JSON异常: {str(e)}")
            return None
    
    def _extract_json_from_response(self, response):
        """从混乱响应中提取JSON"""
        try:
            json_pattern = r'\{[\s\S]*\}'
            matches = re.findall(json_pattern, response, re.DOTALL)
            
            for match in matches:
                result = self._parse_and_validate_json(match)
                if result:
                    print("✅ 成功从响应中提取JSON")
                    return result
            
            # 尝试提取score
            score_match = re.search(r'score[\s\:\"]+(\d+)', response)
            if score_match:
                score = int(score_match.group(1))
                return {
                    'score': max(0, min(100, score)),
                    'matched_skills': [],
                    'advantages': ["AI分析部分成功"],
                    'disadvantages': ["AI返回格式异常"],
                    'risk_points': ["格式解析异常"],
                    'recommendation': "建议进一步评估",
                    'interview_questions': ["请详细介绍你的项目经验"]
                }
            
            return None
            
        except Exception as e:
            print(f"❌ 提取JSON异常: {str(e)}")
            return None
    
    def _merge_results(self, resume_info, ai_result):
        """
        合并候选人信息和AI分析结果
        """
        return {
            # 候选人基本信息
            'candidate': {
                'name': resume_info.get('name', '未识别'),
                'phone': resume_info.get('phone', ''),
                'email': resume_info.get('email', ''),
                'work_years': resume_info.get('work_years', 0),
                'skills': resume_info.get('skills', []),
                'education': resume_info.get('education', ''),
                'projects': resume_info.get('projects', [])
            },
            # AI分析结果
            'analysis': {
                'score': ai_result.get('score', 50),
                'skill_match': ai_result.get('skill_match', ''),
                'project_match': ai_result.get('project_match', ''),
                'experience_match': ai_result.get('experience_match', ''),
                'education_match': ai_result.get('education_match', ''),
                'overall_summary': ai_result.get('overall_summary', ''),
                'matched_skills': ai_result.get('matched_skills', []),
                'advantages': ai_result.get('advantages', []),
                'disadvantages': ai_result.get('disadvantages', []),
                'risk_points': ai_result.get('risk_points', []),
                'recommendation': ai_result.get('recommendation', '建议进一步评估'),
                'interview_questions': ai_result.get('interview_questions', [])
            }
        }
    
    def _fallback_analysis(self, resume_info, target_position, position_type):
        """
        兜底分析方案（规则匹配）
        """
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
        
        # 基于技能匹配评分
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
        
        # 基于工作年限评分
        work_years = resume_info.get('work_years', 0)
        if work_years >= 3:
            result['score'] += 15
            result['advantages'].append("工作经验丰富")
        elif work_years >= 1:
            result['score'] += 5
        else:
            result['disadvantages'].append("工作经验较少")
        
        # 基于项目数量评分
        projects = resume_info.get('projects', [])
        if len(projects) >= 3:
            result['score'] += 10
            result['advantages'].append("项目经验丰富")
        
        # 确保分数在0-100之间
        result['score'] = max(0, min(100, result['score']))
        
        # 生成推荐建议
        if result['score'] >= 75:
            result['recommendation'] = "推荐面试"
        elif result['score'] >= 60:
            result['recommendation'] = "建议进一步评估"
        else:
            result['recommendation'] = "不推荐面试"
        
        # 设置默认值
        if not result['advantages']:
            result['advantages'] = ["简历基本符合要求"]
        if not result['disadvantages']:
            result['disadvantages'] = ["暂无明显不足"]
        
        return result
