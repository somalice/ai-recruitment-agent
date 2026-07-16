#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
岗位匹配专用DeepSeek服务
独立于Candidate端的DeepSeek配置

配置项:
  - MATCHING_DEEPSEEK_API_KEY
  - MATCHING_MODEL
  - MATCHING_BASE_URL

完全独立，不影响：
  - 咨询Agent
  - 简历分析
  - 模拟面试
  - 评估中心
"""

import os
from openai import OpenAI

class MatchingDeepSeekService:
    """
    岗位匹配专用DeepSeek AI服务类
    使用独立配置，不影响其他模块
    """

    def __init__(self):
        self.api_key = os.getenv("MATCHING_DEEPSEEK_API_KEY", "")
        self.model = os.getenv("MATCHING_MODEL", "deepseek-chat")
        self.base_url = os.getenv("MATCHING_BASE_URL", "https://api.deepseek.com")

        if self.api_key:
            self.is_configured = True
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            print("✅ 岗位匹配DeepSeek服务已配置")
        else:
            self.is_configured = False
            print("⚠️ 未配置岗位匹配DeepSeek API密钥，将使用规则评分")

    def analyze_matching(self, job_data: dict, candidate_data: dict, rule_scores: dict) -> dict:
        """
        调用DeepSeek进行岗位匹配分析

        Args:
            job_data: 岗位数据
            candidate_data: 候选人数据
            rule_scores: 规则评分结果

        Returns:
            {
                'success': bool,
                'total_score': float,
                'skill_score': float,
                'experience_score': float,
                'project_score': float,
                'education_score': float,
                'reasons': list,
                'weaknesses': list
            }
        """
        if not self.is_configured:
            return self._generate_rule_based_result(candidate_data, rule_scores)

        try:
            prompt = self._build_matching_prompt(job_data, candidate_data, rule_scores)
            
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "user", "content": prompt}
            ]

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=2000
            )

            answer = response.choices[0].message.content
            return self._parse_ai_response(answer, rule_scores)

        except Exception as e:
            print(f"❌ 岗位匹配DeepSeek调用失败: {str(e)}")
            return self._generate_rule_based_result(candidate_data, rule_scores)

    def _get_system_prompt(self) -> str:
        """获取系统提示词"""
        return """你是一个专业的AI招聘岗位匹配专家。请根据岗位JD和候选人简历信息，进行智能匹配分析。

分析要求：
1. 综合评估候选人与岗位的匹配程度
2. 输出各项评分（0-100分）
3. 提供具体的推荐理由（3-5条）
4. 指出不足之处（2-3条）
5. 评分必须合理、可解释
6. 输出格式必须是JSON格式

输出格式：
{
    "total_score": 92,
    "skill_score": 95,
    "experience_score": 88,
    "project_score": 90,
    "education_score": 90,
    "reasons": [
        "理由1",
        "理由2",
        "理由3"
    ],
    "weaknesses": [
        "不足1",
        "不足2"
    ]
}"""

    def _build_matching_prompt(self, job_data: dict, candidate_data: dict, rule_scores: dict) -> str:
        """构建匹配分析提示词"""
        job_skills = job_data.get('required_skills', [])
        candidate_skills = candidate_data.get('skills', [])
        
        return f"""请对以下岗位和候选人进行智能匹配分析：

【岗位信息】
岗位名称：{job_data.get('title', '')}
部门：{job_data.get('department', '')}
技能要求：{', '.join(job_skills) if job_skills else '无'}
经验要求：{job_data.get('experience', '')}
学历要求：{job_data.get('education', '')}
岗位描述：{job_data.get('description', '')[:500]}

【候选人信息】
姓名：{candidate_data.get('name', '')}
技能：{', '.join(candidate_skills) if candidate_skills else '无'}
工作年限：{candidate_data.get('work_years', 0)}年
学历：{candidate_data.get('education', '')}
项目经历：{len(candidate_data.get('projects', []))}个

【规则预评分】
技能匹配：{rule_scores.get('skill_score', 0)}
项目匹配：{rule_scores.get('project_score', 0)}
经验匹配：{rule_scores.get('experience_score', 0)}
学历匹配：{rule_scores.get('education_score', 0)}
综合评分：{rule_scores.get('total_score', 0)}

请基于以上信息，输出最终的匹配分析结果（JSON格式）。"""

    def _parse_ai_response(self, answer: str, rule_scores: dict) -> dict:
        """解析AI响应"""
        try:
            import json
            
            start_idx = answer.find('{')
            end_idx = answer.rfind('}') + 1
            
            if start_idx != -1 and end_idx != 0:
                json_str = answer[start_idx:end_idx]
                result = json.loads(json_str)
                
                return {
                    'success': True,
                    'total_score': float(result.get('total_score', rule_scores.get('total_score', 0))),
                    'skill_score': float(result.get('skill_score', rule_scores.get('skill_score', 0))),
                    'experience_score': float(result.get('experience_score', rule_scores.get('experience_score', 0))),
                    'project_score': float(result.get('project_score', rule_scores.get('project_score', 0))),
                    'education_score': float(result.get('education_score', rule_scores.get('education_score', 0))),
                    'reasons': result.get('reasons', []),
                    'weaknesses': result.get('weaknesses', [])
                }
        except Exception as e:
            print(f"❌ 解析AI响应失败: {str(e)}")
        
        return self._generate_rule_based_result({}, rule_scores)

    def _generate_rule_based_result(self, candidate_data: dict, rule_scores: dict) -> dict:
        """基于规则生成匹配结果（兜底方案）"""
        reasons = []
        weaknesses = []

        if rule_scores.get('skill_score', 0) >= 70:
            reasons.append("技能匹配度较高")
        else:
            weaknesses.append("技能匹配度不足")

        if rule_scores.get('experience_score', 0) >= 70:
            reasons.append("工作经验符合要求")
        else:
            weaknesses.append("工作经验与要求有差距")

        if rule_scores.get('project_score', 0) >= 60:
            reasons.append("项目经验丰富")
        else:
            weaknesses.append("项目经验较少")

        if rule_scores.get('education_score', 0) >= 70:
            reasons.append("学历符合要求")
        else:
            weaknesses.append("学历低于岗位要求")

        if not reasons:
            reasons.append("简历基本信息完整")

        if not weaknesses:
            weaknesses.append("暂无明显不足")

        return {
            'success': True,
            'total_score': rule_scores.get('total_score', 0),
            'skill_score': rule_scores.get('skill_score', 0),
            'experience_score': rule_scores.get('experience_score', 0),
            'project_score': rule_scores.get('project_score', 0),
            'education_score': rule_scores.get('education_score', 0),
            'reasons': reasons,
            'weaknesses': weaknesses
        }


matching_deepseek_service = MatchingDeepSeekService()