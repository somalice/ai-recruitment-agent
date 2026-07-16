#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
状态定义
定义招聘流程的所有状态
"""

from enum import Enum


class WorkflowState(Enum):
    """工作流状态枚举"""
    
    UPLOAD = "upload"
    OCR = "ocr"
    PARSE = "parse"
    EMBED = "embed"
    RETRIEVE = "retrieve"
    SCORE = "score"
    INTERVIEW = "interview"
    EVALUATION = "evaluation"
    FAILED = "failed"
    COMPLETED = "completed"


class StateTransition:
    """状态转换定义"""
    
    def __init__(self, from_state: WorkflowState, to_state: WorkflowState, condition: str = ""):
        self.from_state = from_state
        self.to_state = to_state
        self.condition = condition
    
    def __repr__(self):
        return f"Transition({self.from_state.name} -> {self.to_state.name}, condition={self.condition})"


class WorkflowDefinition:
    """工作流定义"""
    
    def __init__(self):
        self.states = list(WorkflowState)
        self.transitions = self._define_transitions()
    
    def _define_transitions(self):
        """定义状态转换规则"""
        transitions = [
            StateTransition(WorkflowState.UPLOAD, WorkflowState.OCR, "文件上传成功"),
            StateTransition(WorkflowState.UPLOAD, WorkflowState.FAILED, "文件格式错误"),
            
            StateTransition(WorkflowState.OCR, WorkflowState.PARSE, "OCR识别成功"),
            StateTransition(WorkflowState.OCR, WorkflowState.FAILED, "OCR识别失败"),
            
            StateTransition(WorkflowState.PARSE, WorkflowState.EMBED, "简历解析成功"),
            StateTransition(WorkflowState.PARSE, WorkflowState.FAILED, "简历内容为空"),
            
            StateTransition(WorkflowState.EMBED, WorkflowState.RETRIEVE, "嵌入成功"),
            StateTransition(WorkflowState.EMBED, WorkflowState.FAILED, "嵌入失败"),
            
            StateTransition(WorkflowState.RETRIEVE, WorkflowState.SCORE, "检索完成"),
            
            StateTransition(WorkflowState.SCORE, WorkflowState.INTERVIEW, "推荐面试"),
            StateTransition(WorkflowState.SCORE, WorkflowState.EVALUATION, "不推荐面试"),
            
            StateTransition(WorkflowState.INTERVIEW, WorkflowState.EVALUATION, "面试完成"),
            
            StateTransition(WorkflowState.EVALUATION, WorkflowState.COMPLETED, "评估完成"),
            
            StateTransition(WorkflowState.FAILED, WorkflowState.UPLOAD, "重试"),
        ]
        
        return transitions
    
    def get_transitions_from(self, state: WorkflowState):
        """获取从指定状态出发的所有转换"""
        return [t for t in self.transitions if t.from_state == state]
    
    def can_transition(self, from_state: WorkflowState, to_state: WorkflowState):
        """检查是否可以从一个状态转换到另一个状态"""
        transitions = self.get_transitions_from(from_state)
        return any(t.to_state == to_state for t in transitions)