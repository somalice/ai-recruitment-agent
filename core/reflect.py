#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
结果优化模块
评估Agent执行结果，优化回答质量
"""

from typing import Dict, Any, Optional
from abc import ABC, abstractmethod


class BaseReflector(ABC):
    """结果优化器基类"""
    
    @abstractmethod
    def evaluate(self, result: Dict[str, Any]) -> bool:
        """评估结果质量"""
        pass
    
    @abstractmethod
    def improve(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """优化结果"""
        pass


class ScoreReflector(BaseReflector):
    """评分结果优化器"""
    
    def evaluate(self, result: Dict[str, Any]) -> bool:
        """评估评分结果是否合理"""
        score = result.get('score', 0)
        
        if not isinstance(score, (int, float)):
            return False
        
        if score < 0 or score > 100:
            return False
        
        required_fields = ['matched_skills', 'advantages', 'disadvantages', 'recommendation']
        for field in required_fields:
            if field not in result:
                return False
        
        valid_recommendations = ["推荐面试", "不推荐面试", "建议进一步评估"]
        if result.get('recommendation') not in valid_recommendations:
            return False
        
        return True
    
    def improve(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """优化评分结果"""
        if 'score' in result:
            score = result['score']
            if isinstance(score, (int, float)):
                result['score'] = max(0, min(100, int(score)))
        
        list_fields = ['matched_skills', 'advantages', 'disadvantages']
        for field in list_fields:
            if field in result and not isinstance(result[field], list):
                result[field] = []
        
        valid_recommendations = ["推荐面试", "不推荐面试", "建议进一步评估"]
        if result.get('recommendation') not in valid_recommendations:
            result['recommendation'] = "建议进一步评估"
        
        if not result.get('advantages'):
            result['advantages'] = ["简历基本符合要求"]
        
        if not result.get('disadvantages'):
            result['disadvantages'] = ["暂无明显不足"]
        
        return result


class ConsultationReflector(BaseReflector):
    """咨询结果优化器"""
    
    def evaluate(self, result: Dict[str, Any]) -> bool:
        """评估回答是否有效"""
        answer = result.get('answer', '')
        
        if not isinstance(answer, str) or len(answer.strip()) < 10:
            return False
        
        return True
    
    def improve(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """优化回答内容"""
        answer = result.get('answer', '')
        
        if not answer or len(answer.strip()) < 10:
            result['answer'] = "抱歉，我无法回答这个问题。请尝试重新表述您的问题。"
        
        result['has_context'] = result.get('has_context', False)
        
        return result


class InterviewReflector(BaseReflector):
    """面试问题优化器"""
    
    def evaluate(self, result: Dict[str, Any]) -> bool:
        """评估面试问题质量"""
        questions = result.get('interview_questions', [])
        
        if not isinstance(questions, list) or len(questions) < 3:
            return False
        
        for question in questions:
            if not isinstance(question, str) or len(question.strip()) < 10:
                return False
        
        return True
    
    def improve(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """优化面试问题"""
        questions = result.get('interview_questions', [])
        
        if not isinstance(questions, list):
            questions = []
        
        valid_questions = [q for q in questions if isinstance(q, str) and len(q.strip()) >= 10]
        
        if len(valid_questions) < 3:
            default_questions = [
                "请简单介绍一下你自己以及你的工作经历",
                "你为什么对这个岗位感兴趣？",
                "请描述一个你遇到的最大挑战以及如何解决的",
                "你最擅长的技术领域是什么？",
                "你对未来的职业发展有什么规划？"
            ]
            valid_questions = default_questions[:3]
        
        result['interview_questions'] = valid_questions[:5]
        
        return result


def get_reflector(reflector_type: str) -> BaseReflector:
    """获取指定类型的优化器"""
    reflectors = {
        'score': ScoreReflector(),
        'consultation': ConsultationReflector(),
        'interview': InterviewReflector()
    }
    return reflectors.get(reflector_type, ScoreReflector())