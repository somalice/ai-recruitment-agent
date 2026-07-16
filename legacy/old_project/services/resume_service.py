#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历分析服务模块
提供简历评分和AI分析功能，支持多岗位类型差异化分析
"""

import json
import re
from services.deepseek_service import DeepSeekService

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
        
        # 岗位类型定义
        self.position_types = {
            'python': ['python', '后端', 'backend', 'server', 'api'],
            'ai': ['ai', '机器学习', '深度学习', 'ml', 'deep learning'],
            'data': ['数据', '数据分析', 'data analyst', 'data analysis', 'bi']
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
        
        # 各岗位的评分权重
        self.position_weights = {
            'python': {
                'skills': 40,    # 技能匹配权重
                'experience': 30, # 项目经验权重
                'education': 15,  # 学历背景权重
                'other': 15       # 其他因素权重
            },
            'ai': {
                'skills': 35,     # 技能匹配权重
                'experience': 25, # 项目经验权重
                'education': 20,  # 学历背景权重（AI岗位更看重学历）
                'research': 20    # 科研经验权重
            },
            'data': {
                'skills': 35,     # 技能匹配权重
                'experience': 30, # 项目经验权重
                'education': 15,  # 学历背景权重
                'business': 20    # 业务理解权重
            }
        }
    
    def _detect_position_type(self, target_position):
        """
        检测目标岗位类型
        :param target_position: 目标岗位名称
        :return: 岗位类型（'python', 'ai', 'data', 'general'）
        """
        position_lower = target_position.lower()
        
        # 按优先级检测：AI > 数据分析 > Python开发
        for pos_type, keywords in self.position_types.items():
            for keyword in keywords:
                if keyword in position_lower:
                    return pos_type
        
        return 'general'  # 默认通用类型
    
    def analyze_resume(self, resume_content, target_position):
        """
        分析简历内容（核心方法）
        :param resume_content: 简历文本内容
        :param target_position: 目标岗位名称
        :return: 分析结果字典（固定格式）
        """
        # 检测岗位类型
        position_type = self._detect_position_type(target_position)
        print(f"🔍 检测到岗位类型: {position_type}")
        
        # 使用AI分析
        ai_result = self._analyze_with_ai(resume_content, target_position, position_type)
        
        if ai_result:
            print("✅ 使用AI分析结果")
            return ai_result
        
        # AI分析失败，使用兜底方案
        print("⚠️ AI分析失败，使用兜底方案")
        return self._fallback_analysis(resume_content, target_position, position_type)
    
    def _analyze_with_ai(self, resume_content, target_position, position_type):
        """
        使用DeepSeek AI分析简历（带岗位类型）
        """
        try:
            # 根据岗位类型构建差异化Prompt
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
        """
        根据岗位类型构建差异化的Prompt
        """
        truncated_resume = resume_content[:3000] if len(resume_content) > 3000 else resume_content
        
        # 获取岗位特定的分析重点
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
        """
        获取各岗位的分析重点描述
        """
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
                'title': '通用技术',
                'type_desc': '通用技术岗位',
                'points': """
1. 专业技能匹配度
2. 工作经验和项目经历
3. 学历背景和学习能力
4. 综合素质和潜力
""".strip(),
                'extra_criteria': '其他因素：20分'
            }
        }
        return focus_map.get(position_type, focus_map['general'])
    
    def _get_key_skills(self, position_type):
        """
        获取各岗位的核心技能关键词列表
        """
        skills_map = {
            'python': """
- 编程语言：Python
- Web框架：Flask、Django、FastAPI、Starlette
- 数据库：MySQL、PostgreSQL、Redis、MongoDB
- 开发工具：Git、Docker、Linux、Nginx、CI/CD
- 测试框架：pytest、unittest
""".strip(),
            'ai': """
- 编程语言：Python
- ML框架：PyTorch、TensorFlow、Keras、scikit-learn
- 核心概念：机器学习、深度学习、神经网络、CNN、RNN、Transformer
- 数据处理：Pandas、NumPy、Matplotlib
- 科研能力：论文阅读、实验设计、模型调优
""".strip(),
            'data': """
- 编程语言：Python、SQL
- 分析工具：Pandas、NumPy、Excel、SPSS
- 可视化：Matplotlib、Seaborn、Tableau、PowerBI
- 统计方法：回归分析、假设检验、A/B测试
- 大数据工具：Hive、Spark、Hadoop
""".strip(),
            'general': """
- 相关专业技能
- 项目经验
- 学习能力
- 团队协作
""".strip()
        }
        return skills_map.get(position_type, skills_map['general'])
    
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
            
            required_fields = ['score', 'matched_skills', 'advantages', 'disadvantages', 'recommendation']
            for field in required_fields:
                if field not in result:
                    print(f"❌ 缺少必要字段: {field}")
                    return None
            
            if isinstance(result['score'], (int, float)):
                result['score'] = max(0, min(100, int(result['score'])))
            else:
                print("❌ score格式错误")
                return None
            
            if not isinstance(result['matched_skills'], list):
                result['matched_skills'] = []
            if not isinstance(result['advantages'], list):
                result['advantages'] = []
            if not isinstance(result['disadvantages'], list):
                result['disadvantages'] = []
            
            valid_recommendations = ["推荐面试", "不推荐面试", "建议进一步评估"]
            if result['recommendation'] not in valid_recommendations:
                result['recommendation'] = "建议进一步评估"
            
            result['matched_skills'] = [s for s in result['matched_skills'] if str(s).strip()]
            result['advantages'] = [s for s in result['advantages'] if str(s).strip()]
            result['disadvantages'] = [s for s in result['disadvantages'] if str(s).strip()]
            
            if not result['advantages']:
                result['advantages'] = ["简历基本符合要求"]
            if not result['disadvantages']:
                result['disadvantages'] = ["暂无明显不足"]
            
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
            
            if matches:
                for match in matches:
                    result = self._parse_and_validate_json(match)
                    if result:
                        print("✅ 成功从响应中提取JSON")
                        return result
            
            score_match = re.search(r'score[\s\:\"]+(\d+)', response)
            if score_match:
                score = int(score_match.group(1))
                return {
                    'score': max(0, min(100, score)),
                    'matched_skills': [],
                    'advantages': ["AI分析部分成功"],
                    'disadvantages': ["AI返回格式异常"],
                    'recommendation': "建议进一步评估"
                }
            
            return None
            
        except Exception as e:
            print(f"❌ 提取JSON异常: {str(e)}")
            return None
    
    def _fallback_analysis(self, resume_content, target_position, position_type):
        """
        兜底分析方案（根据岗位类型差异化评分）
        """
        weights = self.position_weights[position_type]
        result = {
            'score': 0,
            'matched_skills': [],
            'advantages': [],
            'disadvantages': [],
            'recommendation': "建议进一步评估"
        }
        
        # 获取该岗位的技能关键词
        skills = self.position_skills.get(position_type, self.position_skills['python'])
        
        # 1. 技能匹配评分
        matched_count = 0
        all_keywords = []
        for skill_category, keywords in skills.items():
            for keyword in keywords:
                all_keywords.append(keyword)
                if keyword.lower() in resume_content.lower():
                    matched_count += 1
                    result['matched_skills'].append(keyword)
        
        # 根据匹配数量计算技能得分（权重：skills%）
        max_skill_score = weights['skills']
        skill_score = min(int((matched_count / len(all_keywords)) * max_skill_score * 2), max_skill_score)
        result['score'] += skill_score
        
        if matched_count >= 5:
            result['advantages'].append("核心技能匹配度高")
        elif matched_count >= 3:
            result['advantages'].append("具备关键技能")
        else:
            result['disadvantages'].append("核心技能匹配不足")
        
        # 2. 项目经验评分（权重：experience%）
        exp_keywords = ['项目经验', '工作经验', '负责', '参与', '开发', '设计', '主导', '实现']
        exp_count = sum(1 for kw in exp_keywords if kw in resume_content)
        max_exp_score = weights['experience']
        
        if exp_count >= 3:
            result['score'] += max_exp_score
            result['advantages'].append("项目经验丰富")
        elif exp_count >= 1:
            result['score'] += int(max_exp_score * 0.6)
            result['advantages'].append("有一定项目经验")
        else:
            result['disadvantages'].append("项目经验描述不足")
        
        # 3. 学历背景评分（权重：education%）
        edu_keywords = ['本科', '硕士', '学士', '研究生', '985', '211', '双一流']
        edu_count = sum(1 for kw in edu_keywords if kw in resume_content)
        max_edu_score = weights.get('education', 15)
        
        if edu_count >= 2:
            result['score'] += max_edu_score
            result['advantages'].append("学历背景优秀")
        elif edu_count >= 1:
            result['score'] += int(max_edu_score * 0.7)
        
        # 4. 岗位特定加分项
        extra_score = weights.get('research', 0) + weights.get('business', 0) + weights.get('other', 0)
        
        if position_type == 'ai':
            # AI岗位：科研经验加分
            research_keywords = ['论文', '专利', '竞赛', 'Kaggle', 'CVPR', 'NeurIPS', 'ICML', 'arxiv']
            research_count = sum(1 for kw in research_keywords if kw in resume_content)
            if research_count >= 1:
                result['score'] += int(extra_score * 0.8)
                result['advantages'].append("有科研或竞赛经验")
            else:
                result['score'] += int(extra_score * 0.3)
        
        elif position_type == 'data':
            # 数据分析岗位：业务理解加分
            business_keywords = ['分析', '报告', '指标', '洞察', '决策', '业务']
            business_count = sum(1 for kw in business_keywords if kw in resume_content)
            if business_count >= 2:
                result['score'] += int(extra_score * 0.8)
                result['advantages'].append("业务理解能力强")
            else:
                result['score'] += int(extra_score * 0.3)
        
        else:
            # Python开发或通用岗位：其他因素加分
            other_keywords = ['团队', '协作', '沟通', '责任心', '学习能力']
            other_count = sum(1 for kw in other_keywords if kw in resume_content)
            result['score'] += min(other_count * 3, extra_score)
        
        # 5. 简历长度检查
        content_length = len(resume_content)
        if content_length >= 500:
            result['advantages'].append("简历内容详细")
        elif content_length < 150:
            result['disadvantages'].append("简历内容过于简短")
        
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
        
        # 去重匹配技能
        result['matched_skills'] = list(set(result['matched_skills']))
        
        return result
